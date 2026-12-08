"""Moderación (Fase 5 y v2.4, ADR-024): administradores, listas de palabras, normas y clasificación del texto.

- ADMIN_EMAILS (en .env): correos institucionales de los administradores, separados por comas.
- config/palabras_ofensivas.json (editable; otra ruta con PALABRAS_OFENSIVAS_ARCHIVO):
  · «bloquear»: insultos graves y odio; «amenazas»: frases de amenaza. El texto NO se guarda (capa 1).
  · «revisar»: términos ambiguos. La publicación queda EN_REVISION y se crea un reporte automático (capa 2).
  · «enlaces_bloqueados»: dominios de enlaces maliciosos (registradores de IP, phishing). También se bloquean
    los enlaces a una IP, con «xn--» (dominios que imitan a otros), con usuario («https://a@b») o javascript:/data:.
  Un archivo antiguo con solo «palabras» se trata como «revisar».
- CANAL_APELACION (en .env; si falta, CANAL_ARCO): dónde apelar una sanción.
Las listas se leen una vez por proceso (reiniciar la app después de editarlas).
"""
import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.shared.config.provider import variable

RAIZ = Path(__file__).resolve().parents[3]
PALABRAS_POR_OMISION = RAIZ / "config" / "palabras_ofensivas.json"

LIMPIO, REVISAR, BLOQUEAR = "LIMPIO", "REVISAR", "BLOQUEAR"

# Normas de la Comunidad (/normas). Las sanciones citan el código.
NORMAS = {
    "N-01": "Respeto: sin insultos, acoso ni discriminación",
    "N-02": "Sin amenazas ni violencia",
    "N-03": "Contenido apropiado: sin material sexual u obsceno",
    "N-04": "Sin spam, estafas ni enlaces maliciosos",
    "N-05": "Honestidad: sin fraude ni suplantación",
    "N-06": "Privacidad: no publiques datos personales tuyos ni de otros",
    "N-07": "Avisos reales, temporales y de la vida universitaria",
    "N-08": "Videollamada con respeto: no grabes ni difundas a nadie",
}
NORMA_INSULTOS, NORMA_AMENAZAS, NORMA_ENLACES = "N-01", "N-02", "N-04"
# Motivo del reporte → norma que se cita si el administrador no elige otra
NORMA_POR_MOTIVO = {"INAPPROPRIATE": "N-03", "HARASSMENT": "N-01", "SPAM": "N-04", "FRAUD": "N-05", "OTHER": "N-07",
                    "OBSCENO": "N-03", "INSULTOS": "N-01", "OTRO": "N-08"}


def correos_admin() -> set[str]:
    return {c.strip().lower() for c in (variable("ADMIN_EMAILS") or "").split(",") if c.strip()}


def es_admin(correo: str) -> bool:
    return bool(correo) and correo.strip().lower() in correos_admin()


def canal_apelacion() -> str:
    return (variable("CANAL_APELACION") or variable("CANAL_ARCO") or "").strip()


def norma(codigo: str | None) -> str:
    """«N-01 Respeto: …» (texto para avisos y sanciones)."""
    codigo = codigo if codigo in NORMAS else "N-07"
    return f"{codigo} {NORMAS[codigo]}"


# Números y símbolos que se usan en lugar de letras para esquivar el filtro («1d10t4», «c@gon», «$onso»)
_EN_LUGAR_DE_LETRAS = str.maketrans({"4": "a", "@": "a", "3": "e", "1": "i", "0": "o", "5": "s", "$": "s", "7": "t"})
# Signos metidos dentro de una palabra («p.u.t.a», «c*judo», «idi-ota»): se quitan
_SIGNOS_DENTRO = re.compile(r"(?<=[a-z])[.\-*'´`~^+|]+(?=[a-z])")


def _normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, con los números y símbolos que imitan letras cambiados por la letra y sin signos
    dentro de una palabra: «IDIÓTA», «1d10t4» y «i.d.i.o.t.a» coinciden con «idiota». Los signos entre palabras
    («¡idiota!») siguen separando palabras."""
    sin_tildes = unicodedata.normalize("NFKD", texto.lower())
    letras = "".join(c for c in sin_tildes if not unicodedata.combining(c)).translate(_EN_LUGAR_DE_LETRAS)
    return _SIGNOS_DENTRO.sub("", letras)


def _lista(datos: dict, clave: str, ruta: Path) -> list[str]:
    lista = datos.get(clave, [])
    if not isinstance(lista, list) or not all(isinstance(p, str) for p in lista):
        raise RuntimeError(f"{ruta}: «{clave}» debe ser una lista de textos")
    return lista


def _compilar(lista: list[str]) -> tuple[tuple[str, re.Pattern], ...]:
    palabras = dict.fromkeys(_normalizar(" ".join(p.split())) for p in lista if p.strip())
    # \b: palabra completa («tonto» marca «tonto» pero no «tontería»)
    return tuple((p, re.compile(rf"\b{re.escape(p)}\b")) for p in palabras)


@lru_cache(maxsize=1)
def _patrones() -> dict:
    ruta = Path(variable("PALABRAS_OFENSIVAS_ARCHIVO") or PALABRAS_POR_OMISION)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RuntimeError(f"No se pudo leer la lista de palabras ofensivas ({ruta}): {error}") from None
    if not isinstance(datos, dict):
        raise RuntimeError(f"{ruta}: debe ser un objeto JSON")
    revisar = _lista(datos, "revisar", ruta) + _lista(datos, "palabras", ruta)
    if not revisar and not datos.get("bloquear"):
        raise RuntimeError(f"{ruta}: faltan las listas «bloquear» y «revisar»")
    return {BLOQUEAR: _compilar(_lista(datos, "bloquear", ruta)), REVISAR: _compilar(revisar),
            "amenazas": _compilar(_lista(datos, "amenazas", ruta)),
            "dominios": tuple(d.strip().lower() for d in _lista(datos, "enlaces_bloqueados", ruta) if d.strip())}


def _coincidencias(nivel: str, texto: str) -> list[str]:
    return [palabra for palabra, patron in _patrones()[nivel] if patron.search(texto)]


def palabras_ofensivas(texto: str | None) -> list[str]:
    """Palabras de las dos listas que aparecen en el texto (vacía si no hay ninguna)."""
    if not texto:
        return []
    normal = _normalizar(texto)
    return _coincidencias("amenazas", normal) + _coincidencias(BLOQUEAR, normal) + _coincidencias(REVISAR, normal)


_ENLACE = re.compile(r"(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)[^\s<>\"']+|\b(?:javascript|data|vbscript):\S*", re.I)
_DOMINIO_SUELTO = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s]*)?", re.I)
_IP = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def _host(enlace: str) -> str:
    sin_esquema = re.sub(r"^[a-z][a-z0-9+.-]*://", "", enlace, flags=re.I)
    autoridad = re.split(r"[/?#]", sin_esquema, maxsplit=1)[0]
    return autoridad.rsplit(":", 1)[0].lower() if not autoridad.startswith("[") else autoridad.lower()


def enlaces_maliciosos(texto: str | None) -> list[str]:
    """Enlaces del texto que se bloquean (ver el docstring del módulo)."""
    if not texto:
        return []
    dominios = _patrones()["dominios"]
    malos = []
    for enlace in _ENLACE.findall(texto) + _DOMINIO_SUELTO.findall(_ENLACE.sub(" ", texto)):
        minuscula = enlace.lower()
        autoridad = re.split(r"[/?#]", re.sub(r"^[a-z][a-z0-9+.-]*://", "", minuscula), maxsplit=1)[0]
        host = _host(minuscula)
        if (minuscula.startswith(("javascript:", "data:", "vbscript:")) or "@" in autoridad or _IP.match(host)
                or host.startswith("[") or "xn--" in host
                or any(host == d or host.endswith("." + d) for d in dominios)):
            malos.append(enlace)
    return list(dict.fromkeys(malos))


_TELEFONO = re.compile(r"(?<!\d)(?:\+?51[\s-]?)?9\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)")
_DNI = re.compile(r"(?<!\d)\d{8}(?!\d)|\bdni\b", re.I)


def datos_sensibles(*textos: str | None) -> list[str]:
    """Datos personales que conviene no publicar (N-06): «teléfono» y «DNI». Solo avisa; no bloquea."""
    texto = " ".join(t for t in textos if t)
    if not texto:
        return []
    encontrados = []
    if _TELEFONO.search(texto):
        encontrados.append("teléfono")
    if _DNI.search(_TELEFONO.sub(" ", texto)):
        encontrados.append("DNI")
    return encontrados


@dataclass
class Veredicto:
    nivel: str = LIMPIO                 # LIMPIO | REVISAR | BLOQUEAR
    motivos: list[str] = field(default_factory=list)
    norma: str | None = None            # código de la norma infringida (N-01…)

    @property
    def limpio(self) -> bool:
        return self.nivel == LIMPIO


def clasificar(*textos: str | None) -> Veredicto:
    """Capa 1 y 2 de la moderación: BLOQUEAR (no se guarda), REVISAR (cuarentena) o LIMPIO (se publica)."""
    texto = "\n".join(t for t in textos if t)
    if not texto:
        return Veredicto()
    enlaces = enlaces_maliciosos(texto)
    if enlaces:
        return Veredicto(BLOQUEAR, enlaces, NORMA_ENLACES)
    normal = _normalizar(texto)
    amenazas = _coincidencias("amenazas", normal)
    if amenazas:
        return Veredicto(BLOQUEAR, amenazas, NORMA_AMENAZAS)
    graves = _coincidencias(BLOQUEAR, normal)
    if graves:
        return Veredicto(BLOQUEAR, graves, NORMA_INSULTOS)
    dudosas = _coincidencias(REVISAR, normal)
    if dudosas:
        return Veredicto(REVISAR, dudosas, NORMA_INSULTOS)
    return Veredicto()


def mensaje_bloqueo(veredicto: Veredicto) -> str:
    return f"No se publicó: el texto no cumple la norma {norma(veredicto.norma)}. Revisa las Normas de la Comunidad."


def validar_texto_publico(valor: str, nombre_campo: str) -> str:
    """Para nickname y perfil (lo ve todo el mundo y no hay cuarentena): cualquier término de las listas o
    enlace malicioso se rechaza. Lanza ValueError (los DTO Pydantic lo convierten en un 422)."""
    texto = valor.replace("_", " ")
    veredicto = clasificar(texto)
    if not veredicto.limpio:
        raise ValueError(f"El campo «{nombre_campo}» no cumple la norma {norma(veredicto.norma)}")
    return valor


MSG_ARCHIVO_RETIRADO = "Ese archivo fue retirado por incumplir las Normas de la Comunidad y no se puede volver a subir"


async def rechazar_archivos_retirados(medios, contenidos: list[bytes | None], campo: str) -> None:
    """Capa 1 para archivos: huella SHA-256 de lo retirado por un administrador (blocked_media_hashes)."""
    from app.shared.domain.errors import ErrorValidacion

    if medios is not None and await medios.bloqueado(contenidos):
        raise ErrorValidacion(MSG_ARCHIVO_RETIRADO, codigo="archivo_bloqueado", campo=campo)
