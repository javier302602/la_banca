"""Internacionalización de la interfaz: catálogo de textos por idioma (web/i18n/<idioma>.json).

Idiomas: es-PE (por omisión, RNF-USA-05) y en-US (S22, ADR-023). Fechas y horas siempre en America/Lima (RN-34).
La preferencia se guarda en la cookie `banca_idioma`; el middleware de main.py la lee en cada solicitud y la deja
en una ContextVar, así `t()` responde en el idioma de quien hizo la solicitud sin pasarlo a mano.
Agregar un idioma es agregar web/i18n/<idioma>.json con las mismas claves y sumarlo a IDIOMAS_DISPONIBLES
(tests/web/test_i18n.py comprueba que las claves coincidan).

- `t("clave.anidada", nombre=valor)` devuelve el texto con la interpolación {nombre} resuelta.
- Las claves bajo `js.` se envían al navegador (`catalogo_js`), donde las usa `Banca.t`.
- `_api` (solo en los idiomas distintos de es-PE) traduce los mensajes de error de la API, que se escriben en
  español porque son el texto literal del SRS. Un mensaje sin traducción se devuelve tal cual.
  v2.4: una clave de `_api` con {marcas} es una plantilla para mensajes con partes variables (la norma, el
  campo, la fecha); cada parte se traduce a su vez si está en `_api` (p. ej. «N-01 Respeto: …»).
- El contenido escrito por los usuarios nunca pasa por aquí: no se traduce.
"""
import json
import re
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

DIRECTORIO = Path(__file__).resolve().parents[3] / "web" / "i18n"
IDIOMA_ACTIVO = "es-PE"  # idioma por omisión
IDIOMAS_DISPONIBLES = ("es-PE", "en-US")
NOMBRES_IDIOMA = {"es-PE": "Español (PE)", "en-US": "English (US)"}  # cada uno en su propio idioma
ZONA_HORARIA = "America/Lima"
COOKIE_IDIOMA = "banca_idioma"

_idioma: ContextVar[str] = ContextVar("idioma", default=IDIOMA_ACTIVO)


def validar_idioma(valor: str | None) -> str:
    return valor if valor in IDIOMAS_DISPONIBLES else IDIOMA_ACTIVO


def idioma_actual() -> str:
    return _idioma.get()


def fijar_idioma(valor: str | None) -> str:
    idioma = validar_idioma(valor)
    _idioma.set(idioma)
    return idioma


def _aplanar(nodo: dict, prefijo: str = "") -> dict[str, str]:
    plano: dict[str, str] = {}
    for clave, valor in nodo.items():
        if clave.startswith("_"):
            continue
        ruta = f"{prefijo}{clave}"
        if isinstance(valor, dict):
            plano.update(_aplanar(valor, ruta + "."))
        else:
            plano[ruta] = str(valor)
    return plano


@lru_cache(maxsize=8)
def _archivo(idioma: str) -> dict:
    if idioma not in IDIOMAS_DISPONIBLES:
        raise ValueError(f"Idioma no disponible: {idioma}")
    return json.loads((DIRECTORIO / f"{idioma}.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=8)
def catalogo(idioma: str = IDIOMA_ACTIVO) -> dict[str, str]:
    return _aplanar(_archivo(idioma))


def t(clave: str, idioma: str | None = None, **parametros) -> str:
    """Texto de la clave en el idioma de la solicitud. Una clave inexistente es un error de programación: KeyError."""
    texto = catalogo(idioma or idioma_actual())[clave]
    for nombre, valor in parametros.items():
        texto = texto.replace("{" + nombre + "}", str(valor))
    return texto


@lru_cache(maxsize=8)
def catalogo_js(idioma: str = IDIOMA_ACTIVO) -> dict[str, str]:
    """Subcatálogo que se envía al navegador: claves `js.*` sin el prefijo."""
    return {clave[3:]: texto for clave, texto in catalogo(idioma).items() if clave.startswith("js.")}


def traducir_api(mensaje: str, idioma: str | None = None) -> str:
    """Mensaje de error de la API en el idioma de la solicitud (los originales están en español)."""
    idioma = idioma or idioma_actual()
    if idioma == IDIOMA_ACTIVO:
        return mensaje
    api = _archivo(idioma).get("_api", {})
    if mensaje in api:
        return api[mensaje]
    for patron, destino in _plantillas(idioma):
        encontrado = patron.fullmatch(mensaje)
        if encontrado:
            partes = {k: traducir_api(v, idioma) for k, v in encontrado.groupdict().items()}
            return destino.format(**partes)
    return mensaje


@lru_cache(maxsize=8)
def _plantillas(idioma: str) -> list[tuple[re.Pattern, str]]:
    """Claves de `_api` con {marcas}: «… la norma {norma}.» → expresión con un grupo por marca."""
    salida = []
    for origen, destino in _archivo(idioma).get("_api", {}).items():
        if "{" not in origen:
            continue
        expresion = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>.+?)", re.escape(origen))
        salida.append((re.compile(expresion, re.S), destino))
    return salida


def contexto_plantillas(_request) -> dict:
    """Variables de idioma para todas las plantillas (context processor de Jinja2Templates)."""
    idioma = idioma_actual()
    return {"idioma": idioma, "catalogo_js": catalogo_js(idioma),
            "idiomas": [(codigo, NOMBRES_IDIOMA[codigo]) for codigo in IDIOMAS_DISPONIBLES]}
