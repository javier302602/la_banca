"""Tokens de diseño: tokens.css es la fuente; tokens.json (Tokens Studio para Figma) está sincronizado y app.css
solo usa tokens. Media queries mobile-first en 520, 768 y 1024 px (ADR-020)."""
import importlib.util
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

RAIZ = Path(__file__).resolve().parents[2]
TOKENS_CSS = (RAIZ / "web/static/css/tokens.css").read_text(encoding="utf-8")
APP_CSS = (RAIZ / "web/static/css/app.css").read_text(encoding="utf-8")
TOKENS_JSON = json.loads((RAIZ / "docs/investigacion/tokens.json").read_text(encoding="utf-8"))
TIPOS_TOKENS_STUDIO = {"color", "fontFamilies", "fontSizes", "fontWeights", "lineHeights", "spacing", "borderRadius",
                       "sizing", "boxShadow", "other"}

_spec = importlib.util.spec_from_file_location("exportar_tokens", RAIZ / "scripts" / "exportar_tokens.py")
exportar_tokens = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(exportar_tokens)


def _sin_comentarios(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_tokens_json_sincronizado_con_tokens_css():
    assert exportar_tokens.exportar(TOKENS_CSS) == TOKENS_JSON, "ejecuta python scripts/exportar_tokens.py"


def test_formato_tokens_studio():
    assert TOKENS_JSON["$metadata"] == {"tokenSetOrder": ["global", "claro", "oscuro"]}
    assert [(tema["name"], tema["selectedTokenSets"]) for tema in TOKENS_JSON["$themes"]] == [
        ("Claro", {"global": "enabled", "claro": "enabled"}), ("Oscuro", {"global": "enabled", "oscuro": "enabled"})]
    hojas = [(conjunto, grupo, nombre, token) for conjunto in ("global", "claro", "oscuro")
             for grupo, tokens in TOKENS_JSON[conjunto].items() for nombre, token in tokens.items()]
    assert len(hojas) >= 80
    for conjunto, grupo, nombre, token in hojas:
        assert set(token) <= {"value", "type", "description"}, (conjunto, nombre)
        assert token["type"] in TIPOS_TOKENS_STUDIO and token["type"] == grupo, (conjunto, grupo, nombre)
        if token["type"] == "color":
            assert re.fullmatch(r"#[0-9a-f]{6}", token["value"]), (nombre, token["value"])
        if token["type"] == "boxShadow":
            capas = token["value"] if isinstance(token["value"], list) else [token["value"]]
            assert all(set(c) == {"x", "y", "blur", "spread", "color", "type"} for c in capas), nombre
        if token["type"] in ("fontSizes", "spacing", "borderRadius", "sizing"):
            assert re.fullmatch(r"\d+(\.\d+)?(rem|px)", token["value"]), (nombre, token["value"])
    assert TOKENS_JSON["global"]["sizing"]["tableta"]["value"] == "768px"
    assert TOKENS_JSON["global"]["sizing"]["escritorio"]["value"] == "1024px"


def test_modo_oscuro_define_los_mismos_colores_y_sombras():
    for grupo in ("color", "boxShadow"):
        assert set(TOKENS_JSON["claro"][grupo]) == set(TOKENS_JSON["oscuro"][grupo]), grupo
    assert not ({"color", "boxShadow"} & set(TOKENS_JSON["global"]))
    assert TOKENS_JSON["claro"]["color"]["fondo"]["value"] != TOKENS_JSON["oscuro"]["color"]["fondo"]["value"]


def test_app_css_sin_colores_literales_y_solo_tokens_existentes():
    css = _sin_comentarios(APP_CSS)
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", css)
    usados = set(re.findall(r"var\(--lb-([a-z0-9-]+)", css))
    definidos = {nombre for nombre, _, _ in exportar_tokens.leer_css(TOKENS_CSS)}
    assert usados and not (usados - definidos), usados - definidos
    assert {"color-primario", "espacio-4", "fuente-tamano-xl", "radio-md", "radio-sm"} <= usados


def test_mobile_first_con_los_puntos_de_quiebre_del_diseno():
    css = _sin_comentarios(APP_CSS)
    consultas = re.findall(r"@media\s*\(([^)]*)\)", css)
    anchos = [c for c in consultas if "width" in c]
    assert anchos and all(c.replace(" ", "") in ("min-width:520px", "min-width:768px", "min-width:1024px") for c in anchos), anchos
    assert "max-width:" not in "".join(c.replace(" ", "") for c in anchos)  # nada «desktop-first»


def test_base_carga_tokens_antes_que_app_css():
    from app.shared.security.session import get_sesion_opcional

    app.dependency_overrides[get_sesion_opcional] = lambda: None
    try:
        html = TestClient(app).get("/terminos").text
    finally:
        app.dependency_overrides.clear()
    assert html.index("/static/css/tokens.css") < html.index("/static/css/app.css")
    assert TestClient(app).get("/static/css/tokens.css").status_code == 200


def test_plantillas_sin_rejilla_de_bootstrap_ni_anchos_en_linea():
    """Los anchos se rigen por los contenedores propios (360/768/1024), no por los breakpoints de Bootstrap."""
    for plantilla in (RAIZ / "web/templates").rglob("*.html"):
        html = plantilla.read_text(encoding="utf-8")
        assert not re.search(r"\bcol-(sm|md|lg|xl)-\d+|style=\"max-width", html), plantilla.name
    assert "col-md" not in (RAIZ / "web/static/js/feed.js").read_text(encoding="utf-8")


def _luminancia(color: str) -> float:
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lineal = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
    return 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]


def _contraste(a: str, b: str) -> float:
    claro, oscuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


# (texto o elemento, fondo, mínimo): 4,5:1 para texto (WCAG 1.4.3) y 3:1 para foco y bordes de campo (WCAG 1.4.11)
PARES_CONTRASTE = [
    ("texto", "fondo", 4.5), ("texto", "superficie", 4.5), ("texto-secundario", "fondo", 4.5),
    ("texto-secundario", "superficie", 4.5), ("primario", "fondo", 4.5), ("primario", "superficie", 4.5),
    ("sobre-primario", "primario", 4.5), ("sobre-primario", "primario-fuerte", 4.5), ("peligro", "superficie", 4.5),
    ("secundario", "superficie", 4.5), ("texto", "primario-suave", 4.5), ("texto-hora", "fondo-chat", 4.5),
    ("necesito-texto", "necesito-fondo", 4.5), ("ofrezco-texto", "ofrezco-fondo", 4.5),
    ("actividad-texto", "actividad-fondo", 4.5),
    ("foco", "fondo", 3), ("foco", "superficie", 3), ("borde-campo", "fondo", 3), ("borde-campo", "superficie", 3),
]


def test_contraste_aa_de_los_tokens_en_ambos_modos():
    """Unidad III (S21): con los colores de tokens.csv, texto, botones, chips de tipo y foco cumplen AA."""
    for modo in ("claro", "oscuro"):
        colores = {nombre: token["value"] for nombre, token in TOKENS_JSON[modo]["color"].items()}
        bajos = [(a, b, round(_contraste(colores[a], colores[b]), 2)) for a, b, minimo in PARES_CONTRASTE
                 if _contraste(colores[a], colores[b]) < minimo]
        assert not bajos, (modo, bajos)


def test_colores_y_radios_de_tokens_csv_s21():
    """ADR-021: colores, radios (8 y 12 px) e Inter de docs/unidad3/sesion_21/documentacion/tokens.csv; el modo
    oscuro mantiene el fondo #0b0b0f y el botón principal es sólido (sin degradado)."""
    claro = {nombre: token["value"] for nombre, token in TOKENS_JSON["claro"]["color"].items()}
    assert {k: claro[k] for k in ("primario", "primario-fuerte", "fondo", "superficie", "borde", "texto",
                                  "texto-secundario", "foco")} == {
        "primario": "#4f3cc9", "primario-fuerte": "#3b28a8", "fondo": "#f4f2fa", "superficie": "#ffffff",
        "borde": "#d8d2ea", "texto": "#1a1730", "texto-secundario": "#524d6b", "foco": "#c07816"}
    radios = TOKENS_JSON["global"]["borderRadius"]
    assert radios["sm"]["value"] == "0.5rem" and radios["md"]["value"] == "0.75rem"
    assert TOKENS_JSON["global"]["fontFamilies"]["base"]["value"].startswith("Inter, system-ui")
    assert TOKENS_JSON["oscuro"]["color"]["fondo"]["value"] == "#0b0b0f"
    reglas_primario = re.findall(r"\.btn-primary[^{]*\{[^}]*\}",_sin_comentarios(APP_CSS))
    assert reglas_primario and not any("gradient" in regla for regla in reglas_primario)
