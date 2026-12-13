"""Revisa un .env de producción ANTES de levantar La Banca (despliegue/PRODUCCION.md, paso «Verificar el .env»).

Comprueba que esté todo lo necesario y que no queden valores de ejemplo o de desarrollo. Nunca muestra claves:
de las variables secretas solo dice si están bien o qué les falta.

Uso (en el servidor, desde la carpeta del repositorio; solo usa la biblioteca estándar de Python):
    python3 scripts/verificar_produccion.py .env.produccion
Termina con código 0 si no hay errores (los avisos no bloquean) y 1 si hay alguno.
"""
import re
import subprocess
import sys
from pathlib import Path

SECRETOS = {"STORAGE_ACCESS_KEY", "STORAGE_SECRET_KEY", "SMTP_PASSWORD", "CRON_SECRET", "WEBRTC_TURN_CLAVE",
            "CLOUDFLARE_TUNNEL_TOKEN", "MONGO_URI"}
VALORES_DE_EJEMPLO = {"banca", "CambiaEstaClave123", "CambiaEsteSecretoLargo", "minioadmin"}
CORREO = re.compile(r"^[^@\s,]+@([^@\s,]+)$")


def leer_env(ruta: Path) -> dict[str, str]:
    """Lee KEY=VALOR (ignora comentarios y líneas vacías; quita comillas que rodean el valor)."""
    valores = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        nombre, valor = linea.split("=", 1)
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        valores[nombre.strip()] = valor
    return valores


def revisar(env: dict[str, str]) -> tuple[list[str], list[str]]:
    """Devuelve (errores, avisos). Los textos nunca incluyen el valor de una variable secreta."""
    errores, avisos = [], []
    v = lambda nombre: (env.get(nombre) or "").strip()  # noqa: E731

    def exigir(nombre, condicion, mensaje):
        if not condicion:
            errores.append(f"{nombre}: {mensaje}")

    # Entorno y perfiles
    exigir("ENTORNO", v("ENTORNO") == "produccion", "debe ser «produccion»")
    perfiles = {p.strip() for p in v("COMPOSE_PROFILES").split(",") if p.strip()}
    exigir("COMPOSE_PROFILES", "prod" in perfiles and "dev" not in perfiles, "debe incluir «prod» y no «dev»")

    # Forma de publicar (despliegue/PRODUCCION.md): A = dominio propio con Caddy; B = túnel de Cloudflare
    sitio = v("SITIO")
    tunel = "tunel" in perfiles
    tunel_con_token = tunel and "run" in v("CLOUDFLARED_COMANDO").split()
    exigir("COOKIE_SECURE", v("COOKIE_SECURE").lower() == "true", "debe ser true")
    if tunel and not tunel_con_token:      # B: Quick Tunnel, sin dominio ni puertos abiertos
        url = v("APP_BASE_URL")
        if not re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", url):
            avisos.append("APP_BASE_URL: con el Quick Tunnel pon la dirección https://….trycloudflare.com que sale en "
                          "«dc logs cloudflared» y reinicia la app (los enlaces de los correos la usan)")
        avisos.append("Quick Tunnel: la dirección cambia si se reinicia cloudflared; para algo estable usa la forma A")
    else:                                  # A (o túnel con token y dominio en Cloudflare)
        exigir("SITIO", bool(re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", sitio)) and not re.fullmatch(r"[\d.]+", sitio),
               "debe ser el dominio real (p. ej. banca.unas.edu.pe), no localhost ni una IP")
        exigir("APP_BASE_URL", v("APP_BASE_URL") == f"https://{sitio}", f"debe ser exactamente https://{sitio or '<SITIO>'}")
        if not tunel:
            exigir("PUERTO_HTTP", v("PUERTO_HTTP") == "80", "debe ser 80 (Let's Encrypt lo necesita)")
            exigir("PUERTO_HTTPS", v("PUERTO_HTTPS") == "443", "debe ser 443")
            exigir("ACME_EMAIL", bool(CORREO.match(v("ACME_EMAIL"))), "pon un correo para los avisos de Let's Encrypt")

    # Correo real
    exigir("EMAIL_SENDER", v("EMAIL_SENDER") == "smtp", "debe ser smtp")
    exigir("SMTP_HOST", bool(v("SMTP_HOST")) and v("SMTP_HOST") not in ("mailpit", "localhost"),
           "debe ser el servidor SMTP real (no mailpit)")
    exigir("SMTP_PORT", v("SMTP_PORT") in ("465", "587", "2525"), "usa 587 (starttls) o 465 (ssl)")
    exigir("SMTP_TLS", v("SMTP_TLS") in ("starttls", "ssl"), "debe ser starttls o ssl")
    exigir("SMTP_USER", bool(v("SMTP_USER")), "falta el usuario del buzón")
    exigir("SMTP_PASSWORD", bool(v("SMTP_PASSWORD")), "falta la contraseña del buzón")
    exigir("SMTP_FROM", "@" in v("SMTP_FROM") and "localhost" not in v("SMTP_FROM"), "pon el remitente real")
    if v("SMTP_HOST") == "smtp.gmail.com":
        avisos.append("Gmail: usa una contraseña de aplicación y recuerda el límite de unos 500 correos al día")

    # Claves (sin mostrarlas)
    for nombre in ("STORAGE_ACCESS_KEY", "STORAGE_SECRET_KEY", "CRON_SECRET"):
        exigir(nombre, v(nombre) not in VALORES_DE_EJEMPLO and bool(v(nombre)), "falta o sigue con el valor de ejemplo")
    exigir("STORAGE_ACCESS_KEY", bool(re.fullmatch(r"[A-Za-z0-9]{3,}", v("STORAGE_ACCESS_KEY"))),
           "solo letras y dígitos (va dentro de una URL)")
    exigir("STORAGE_SECRET_KEY", bool(re.fullmatch(r"[A-Za-z0-9]{16,}", v("STORAGE_SECRET_KEY"))),
           "16 o más caracteres, solo letras y dígitos")
    exigir("CRON_SECRET", len(v("CRON_SECRET")) >= 32, "32 o más caracteres")

    # Términos y privacidad (la app no arranca sin ellos en producción)
    exigir("TERMINOS_VERSION", bool(v("TERMINOS_VERSION")) and "borrador" not in v("TERMINOS_VERSION"),
           "pon la versión publicada (sin «borrador»)")
    exigir("TERMINOS_FECHA", bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v("TERMINOS_FECHA"))), "fecha AAAA-MM-DD")
    exigir("CANAL_ARCO", bool(v("CANAL_ARCO")), "falta el canal para los derechos ARCO (correo o URL)")

    # Administradores
    dominio = v("DOMINIO_INSTITUCIONAL") or "unas.edu.pe"
    admins = [c.strip() for c in v("ADMIN_EMAILS").split(",") if c.strip()]
    exigir("ADMIN_EMAILS", 1 <= len(admins) <= 5, "pon de 1 a 5 correos separados por comas")
    for correo in admins:
        m = CORREO.match(correo)
        exigir("ADMIN_EMAILS", bool(m) and m.group(1).lower() == dominio, f"«{correo}» no es un correo @{dominio}")

    # Videollamada: TURN propio (perfil turn) o externo
    if "turn" in perfiles:
        destino_turn = v("WEBRTC_TURN_IP_EXTERNA") if tunel and not tunel_con_token else sitio
        exigir("WEBRTC_TURN_URL", bool(destino_turn) and v("WEBRTC_TURN_URL").startswith(f"turn:{destino_turn}"),
               f"con el perfil turn: turn:{destino_turn or '<SITIO o IP pública>'}:3478")
        exigir("WEBRTC_TURN_USUARIO", bool(re.fullmatch(r"[A-Za-z0-9_.-]{3,}", v("WEBRTC_TURN_USUARIO"))),
               "falta (letras, dígitos, punto, guion)")
        exigir("WEBRTC_TURN_CLAVE", bool(re.fullmatch(r"[A-Za-z0-9]{16,}", v("WEBRTC_TURN_CLAVE"))),
               "16 o más caracteres, solo letras y dígitos")
        if not v("WEBRTC_TURN_IP_EXTERNA"):
            avisos.append("WEBRTC_TURN_IP_EXTERNA vacía: ponla si el servidor está detrás de NAT (casi siempre en la nube)")
    elif not v("WEBRTC_TURN_URL"):
        avisos.append("Sin TURN: la videollamada puede fallar entre redes móviles o institucionales (perfil «turn»)")

    if tunel_con_token:
        exigir("CLOUDFLARE_TUNNEL_TOKEN", bool(v("CLOUDFLARE_TUNNEL_TOKEN")), "falta con CLOUDFLARED_COMANDO=… run")
    if v("WEB_WORKERS") and not v("WEB_WORKERS").isdigit():
        errores.append("WEB_WORKERS: debe ser un número")
    if v("NIVEL_LOG").lower() == "debug":
        errores.append("NIVEL_LOG: debug no está permitido en producción (usa info o warning)")
    return errores, avisos


def no_esta_en_git(ruta: Path) -> bool:
    """True si git ignora el archivo (o si no hay git): el .env de producción nunca se sube."""
    try:
        r = subprocess.run(["git", "check-ignore", "-q", str(ruta)], capture_output=True, cwd=ruta.parent)
    except OSError:
        return True
    return r.returncode != 1


def main(argumentos: list[str]) -> int:
    ruta = Path(argumentos[0] if argumentos else ".env.produccion")
    if not ruta.is_file():
        print(f"No existe {ruta}. Créalo con: cp .env.example {ruta}", file=sys.stderr)
        return 1
    errores, avisos = revisar(leer_env(ruta))
    if not no_esta_en_git(ruta):
        errores.append(f"{ruta.name}: git no lo ignora; agrégalo a .gitignore para no subir las claves")
    print(f"Revisión de {ruta} (las claves no se muestran)")
    for aviso in avisos:
        print(f"  AVISO  {aviso}")
    for error in errores:
        print(f"  ERROR  {error}")
    if errores:
        print(f"{len(errores)} error(es): corrígelos antes de levantar la app.")
        return 1
    print("Todo listo para producción.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
