"""scripts/verificar_produccion.py: revisa el .env de producción sin mostrar las claves."""
from pathlib import Path

from scripts import verificar_produccion as v

RAIZ = Path(__file__).resolve().parents[2]

BUENO = {
    "ENTORNO": "produccion", "COMPOSE_PROFILES": "prod,turn", "SITIO": "banca.ejemplo.pe",
    "APP_BASE_URL": "https://banca.ejemplo.pe", "COOKIE_SECURE": "true", "PUERTO_HTTP": "80", "PUERTO_HTTPS": "443",
    "ACME_EMAIL": "ti@unas.edu.pe", "EMAIL_SENDER": "smtp", "SMTP_HOST": "smtp.ejemplo.pe", "SMTP_PORT": "587",
    "SMTP_TLS": "starttls", "SMTP_USER": "no-responder", "SMTP_PASSWORD": "ClaveSmtpSecreta9",
    "SMTP_FROM": "La Banca <no-responder@unas.edu.pe>", "STORAGE_ACCESS_KEY": "bancaprod",
    "STORAGE_SECRET_KEY": "ClaveMinioMuyLarga123", "CRON_SECRET": "x" * 40, "TERMINOS_VERSION": "2.0",
    "TERMINOS_FECHA": "2026-12-01", "CANAL_ARCO": "datos@unas.edu.pe", "DOMINIO_INSTITUCIONAL": "unas.edu.pe",
    "ADMIN_EMAILS": "ana@unas.edu.pe,luis@unas.edu.pe", "WEBRTC_TURN_URL": "turn:banca.ejemplo.pe:3478",
    "WEBRTC_TURN_USUARIO": "banca", "WEBRTC_TURN_CLAVE": "ClaveTurnMuyLarga42", "WEBRTC_TURN_IP_EXTERNA": "203.0.113.7",
}


def test_un_env_completo_pasa():
    assert v.revisar(BUENO) == ([], [])


def test_el_ejemplo_del_repositorio_no_pasa():
    errores, _ = v.revisar(v.leer_env(RAIZ / ".env.example"))
    nombres = {e.split(":")[0] for e in errores}
    assert {"ENTORNO", "COMPOSE_PROFILES", "SITIO", "SMTP_HOST", "STORAGE_SECRET_KEY", "CRON_SECRET", "CANAL_ARCO",
            "ADMIN_EMAILS"} <= nombres


def test_detecta_valores_de_desarrollo_y_admins_de_otro_dominio():
    malo = BUENO | {"COOKIE_SECURE": "false", "SMTP_TLS": "ninguno", "SITIO": "localhost",
                    "ADMIN_EMAILS": "ana@gmail.com", "STORAGE_SECRET_KEY": "CambiaEstaClave123"}
    errores, _ = v.revisar(malo)
    texto = "\n".join(errores)
    for nombre in ("COOKIE_SECURE", "SMTP_TLS", "SITIO", "ADMIN_EMAILS", "STORAGE_SECRET_KEY"):
        assert nombre in texto


def test_nunca_muestra_las_claves(tmp_path, capsys):
    malo = BUENO | {"STORAGE_SECRET_KEY": "corta", "CRON_SECRET": "otraClaveCorta", "WEBRTC_TURN_CLAVE": "turn-corta",
                    "SMTP_PORT": "25"}
    archivo = tmp_path / ".env.produccion"
    archivo.write_text("\n".join(f"{k}={val}" for k, val in malo.items()), encoding="utf-8")
    assert v.main([str(archivo)]) == 1
    salida = capsys.readouterr().out
    for clave in ("corta", "otraClaveCorta", "turn-corta", "ClaveSmtpSecreta9", "bancaprod"):
        assert clave not in salida


def test_sin_turn_avisa_pero_no_bloquea():
    sin_turn = {k: val for k, val in BUENO.items() if not k.startswith("WEBRTC_")} | {"COMPOSE_PROFILES": "prod"}
    errores, avisos = v.revisar(sin_turn)
    assert errores == [] and any("TURN" in a for a in avisos)


def test_lee_comillas_y_comentarios(tmp_path):
    archivo = tmp_path / "x.env"
    archivo.write_text('# comentario\nSMTP_FROM="La Banca <a@b.pe>"\n\nVACIA=\n', encoding="utf-8")
    assert v.leer_env(archivo) == {"SMTP_FROM": "La Banca <a@b.pe>", "VACIA": ""}


def test_forma_b_quick_tunnel_sin_dominio_ni_puertos():
    """Forma B: perfil tunel sin token; no exige dominio, 80/443 ni ACME; avisa de la dirección trycloudflare."""
    env = {**BUENO, "COMPOSE_PROFILES": "prod,tunel", "SITIO": "localhost", "PUERTO_HTTP": "8080",
           "PUERTO_HTTPS": "8443", "ACME_EMAIL": "", "APP_BASE_URL": "https://tres-palabras-x.trycloudflare.com"}
    del env["WEBRTC_TURN_URL"]
    errores, avisos = v.revisar(env)
    assert errores == [] and any("Quick Tunnel" in a for a in avisos)


def test_forma_b_con_token_exige_token_y_dominio():
    env = {**BUENO, "COMPOSE_PROFILES": "prod,tunel", "CLOUDFLARED_COMANDO": "tunnel --no-autoupdate run",
           "PUERTO_HTTP": "8080", "PUERTO_HTTPS": "8443"}
    errores, _ = v.revisar(env)
    assert [e.split(":")[0] for e in errores] == ["CLOUDFLARE_TUNNEL_TOKEN"]


def test_gmail_avisa_del_limite_diario():
    _, avisos = v.revisar({**BUENO, "SMTP_HOST": "smtp.gmail.com"})
    assert any("500 correos" in a for a in avisos)
