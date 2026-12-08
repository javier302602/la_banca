"""S22 (ADR-023): selector es-PE / en-US, lang sincronizado, cookie de preferencia y formatos con Intl.

Las filas de docs/unidad3/sesion_22/03_localizacion.csv se comprueban aquí con el mismo dato canónico
(Node con ICU completo) y en el navegador en tests/e2e/navegador/test_unidad3_s22.py.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.shared.security.session import SesionActual, get_sesion_opcional
from app.shared.web import i18n
from app.shared.web.idioma import destino_seguro

RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def cliente():
    app.dependency_overrides[get_sesion_opcional] = lambda: SesionActual("s1", "u1", "ana_07")
    yield TestClient(app)
    app.dependency_overrides.clear()


def _catalogo_incrustado(html: str) -> dict:
    return json.loads(re.search(r'<script id="i18n" type="application/json">(.*?)</script>', html, re.S).group(1))


# --- selector y cookie -------------------------------------------------------------------------------------
def test_sin_cookie_la_pagina_esta_en_es_pe_con_el_selector(cliente):
    html = cliente.get("/feed").text
    assert '<html lang="es-PE"' in html
    assert re.search(r'<select[^>]*id="idioma"[^>]*name="idioma"', html)
    assert '<option value="es-PE" lang="es-PE" selected>Español (PE)</option>' in html
    assert '<option value="en-US" lang="en-US">English (US)</option>' in html
    assert '<input type="hidden" name="volver" value="/feed">' in html


def test_post_idioma_guarda_la_cookie_y_vuelve_a_la_misma_pagina(cliente):
    r = cliente.post("/idioma", data={"idioma": "en-US", "volver": "/feed?tipo=OFREZCO"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/feed?tipo=OFREZCO"
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("banca_idioma=en-US;") and "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    assert "Max-Age=31536000" in cookie


def test_con_cookie_en_us_cambian_lang_textos_y_catalogo(cliente):
    cliente.cookies.set("banca_idioma", "en-US")
    html = cliente.get("/publicaciones/nueva").text
    assert '<html lang="en-US"' in html and 'data-zona-horaria="America/Lima"' in html
    assert "<title>Create post · La Banca</title>" in html
    assert "Fields marked * are required." in html and "Required. 1 to 80 characters." in html
    assert '<option value="en-US" lang="en-US" selected>English (US)</option>' in html
    assert _catalogo_incrustado(html) == i18n.catalogo_js("en-US")


def test_idioma_desconocido_vuelve_a_es_pe(cliente):
    r = cliente.post("/idioma", data={"idioma": "fr-FR", "volver": "/feed"}, follow_redirects=False)
    assert r.headers["set-cookie"].startswith("banca_idioma=es-PE;")
    cliente.cookies.set("banca_idioma", "xx")
    assert '<html lang="es-PE"' in cliente.get("/feed").text


@pytest.mark.parametrize("volver,destino", [("/chats", "/chats"), ("https://otro.sitio/", "/"), ("//otro.sitio", "/"),
                                            ("/\\otro.sitio", "/"), ("", "/")])
def test_volver_solo_a_rutas_del_mismo_sitio(volver, destino):
    assert destino_seguro(volver) == destino


def test_errores_de_la_api_en_el_idioma_de_la_cookie():
    cliente = TestClient(app)
    assert cliente.get("/api/no-existe").json()["detail"] == i18n.t("error.404.mensaje", idioma="es-PE")
    cliente.cookies.set("banca_idioma", "en-US")
    assert cliente.get("/api/no-existe").json()["detail"] == "The address you are looking for does not exist or is no longer available."


def test_traduccion_de_mensajes_de_la_api():
    titulo = "El campo «Título» debe tener entre 1 y 80 caracteres."
    assert i18n.traducir_api(titulo, "es-PE") == titulo
    assert i18n.traducir_api(titulo, "en-US") == "The “Title” field must be 1 to 80 characters long."
    assert i18n.traducir_api("Mensaje sin traducción", "en-US") == "Mensaje sin traducción"  # se devuelve tal cual


def test_mensajes_de_largo_con_el_formato_de_la_s22_y_la_rn_08():
    from app.features.m02_publicaciones.cu05_crear_publicacion.request import MSG_DESCRIPCION, MSG_TITULO

    assert MSG_TITULO == "El campo «Título» debe tener entre 1 y 80 caracteres." == i18n.t("js.publicaciones.titulo_invalido")
    assert MSG_DESCRIPCION == "El campo «Descripción» debe tener entre 1 y 500 caracteres."
    assert i18n.t("js.publicaciones.descripcion_invalida") == MSG_DESCRIPCION


# --- Intl con el dato canónico (03_localizacion.csv) ----------------------------------------------------------
INTL_JS = r"""
const vm = require("vm"), fs = require("fs");
// «ahora» fijo (el reloj del servidor): Date.now() siempre devuelve el mismo instante
const AHORA = Date.parse("2026-11-30T15:00:00Z");
class Fija extends Date { static now() { return AHORA; } }
const ctx = { console, setInterval: () => 0, Date: Fija, Intl, URLSearchParams, location: { search: "" },
  document: { documentElement: { lang: process.env.LANG_PAGINA }, addEventListener() {},
              getElementById: (id) => (id === "i18n" ? { textContent: process.env.CATALOGO_I18N } : null) } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8") + ";globalThis.Banca = Banca;", ctx);
const B = ctx.Banca;
const espacios = (s) => s.replace(/[  ]/g, " ");
console.log(JSON.stringify({
  idioma: B.IDIOMA,
  vence: espacios(B.vencimiento("2026-12-01T14:59:00Z")),          // LB-018, en America/Lima
  restante: espacios(B.restante("2026-12-01T14:59:00Z")),          // 1439 minutos
  hace: espacios(B.hace("2026-11-30T03:05:00Z")),                  // LB-016: 715 minutos transcurridos
  recien: B.hace("2026-11-30T15:00:00Z"),
  resultado1: B.plural("galeria.imagenes", 1), resultado4: B.plural("galeria.imagenes", 4),
  nuevos1: B.plural("no_leidos", 1), nuevos3: B.plural("no_leidos", 3),
  pendiente1: B.plural("admin.pendientes", 1), pendientes2: B.plural("admin.pendientes", 2),
  tipos: [B.TIPOS.NECESITO, B.TIPOS.OFREZCO, B.TIPOS.ACTIVIDAD],
  cupo: B.t("feed.cupo_valor", { activas: 1, maximo: 3 }),
  hora: B.formatoHora("2026-10-03T03:30:00Z"),
}));
"""

ESPERADO = {
    "es-PE": {"vence": "1 dic. 2026, 9:59 a. m.", "restante": "23 h 59 min", "hace": "hace 12 horas", "recien": "ahora",
              "resultado1": "1 imagen", "resultado4": "4 imágenes", "nuevos1": "1 nuevo", "nuevos3": "3 nuevos",
              "pendiente1": "1 reporte pendiente", "pendientes2": "2 reportes pendientes",
              "tipos": ["Necesito", "Ofrezco", "Actividad"], "cupo": "1 de 3", "hora": "22:30"},
    "en-US": {"vence": "Dec 1, 2026, 9:59 AM", "restante": "23 hr 59 min", "hace": "12 hours ago", "recien": "now",
              "resultado1": "1 image", "resultado4": "4 images", "nuevos1": "1 new", "nuevos3": "3 new",
              "pendiente1": "1 pending report", "pendientes2": "2 pending reports",
              "tipos": ["I need", "I offer", "Activity"], "cupo": "1 of 3", "hora": "10:30 PM"},
}


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
@pytest.mark.parametrize("idioma", ["es-PE", "en-US"])
@pytest.mark.parametrize("zona_del_sistema", ["Asia/Tokyo", "America/Lima"])
def test_localizacion_desde_el_dato_canonico(idioma, zona_del_sistema):
    entorno = {**os.environ, "TZ": zona_del_sistema, "LANG_PAGINA": idioma,
               "CATALOGO_I18N": json.dumps(i18n.catalogo_js(idioma))}
    salida = subprocess.run(["node", "-e", INTL_JS, str(RAIZ / "web/static/js/app.js")], capture_output=True,
                            text=True, encoding="utf-8", check=True, timeout=30, env=entorno)
    datos = json.loads(salida.stdout)
    assert datos.pop("idioma") == idioma
    datos["hora"] = datos["hora"].replace(" ", " ").replace(" ", " ")
    assert datos == ESPERADO[idioma]
