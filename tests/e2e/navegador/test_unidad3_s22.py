"""Unidad III · S22 (ADR-023): usabilidad e idioma en el navegador, en los tres motores.

Pruebas de docs/unidad3/sesion_22/pruebas_automaticas.md y filas de 03_localizacion.csv aplicadas a la app real
(con datos de la base y no los fijos del prototipo). Las IDs S22-xx están en docs/unidad3/trazabilidad_implementacion.csv.
Diferencia con el prototipo: aquí el cambio de idioma recarga la página (POST /idioma), así que un error visible
se vuelve a mostrar traducido al enviar otra vez.
"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from tests.e2e.navegador.conftest import iniciar_sesion, publicar, responder
from tests.e2e.navegador.test_accesibilidad import REGLAS_CONTRASTE_Y_ETIQUETAS
from tests.e2e.navegador.test_unidad3_escenarios import CONTRASTE_JS

LIMA = ZoneInfo("America/Lima")
VENCE_ES = re.compile(r"^\d{1,2} [a-z]{3,4}\.? \d{4}, (\d{1,2}):(\d{2}) ([ap])\. ?m\.$")
VENCE_EN = re.compile(r"^[A-Z][a-z]{2} \d{1,2}, \d{4}, (\d{1,2}):(\d{2}) ([AP])M$")
ERRORES = {
    "es-PE": ("Selecciona un tipo de publicación.", "El campo «Título» debe tener entre 1 y 80 caracteres.",
              "El campo «Descripción» debe tener entre 1 y 500 caracteres."),
    "en-US": ("Choose a post type.", "The “Title” field must be 1 to 80 characters long.",
              "The “Description” field must be 1 to 500 characters long."),
}


def _texto(pagina, selector):  # Intl separa la hora de «a. m.»/«AM» con espacios duros: se normalizan
    return re.sub(r"[  ]", " ", pagina.locator(selector).inner_text()).strip()


def _contexto(navegador, servidor, correo=None, ancho=1280, alto=900):
    contexto = navegador.new_context(base_url=servidor, locale="es-PE", timezone_id="America/Lima",
                                     viewport={"width": ancho, "height": alto})
    contexto.set_default_timeout(10_000)
    if correo:
        iniciar_sesion(contexto, correo)
    return contexto


def _cerrar_todas(contexto):
    for p in contexto.request.get("/api/publicaciones/mias").json()["items"]:
        contexto.request.post(f"/api/publicaciones/{p['id']}/cerrar")


def _cambiar_idioma(pagina, idioma):
    with pagina.expect_navigation():
        pagina.select_option("#idioma", idioma)
    pagina.wait_for_load_state()
    assert pagina.evaluate("document.documentElement.lang") == idioma


def _hora_en_lima(iso: str) -> tuple[int, str, str]:
    """(hora de 1 a 12, minutos, a/p) del vencimiento en America/Lima, calculados aparte con zoneinfo."""
    local = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(LIMA)
    return (local.hour % 12 or 12), f"{local.minute:02d}", "a" if local.hour < 12 else "p"


def test_s22_t2_t3_idioma_formatos_y_lang(navegador, servidor, usuarios):
    """S22-01/02/03 (H-01, H-02, H-04): lang sincronizado, «hace…», tiempo restante, vencimiento en Lima y la
    preferencia guardada en la cookie. El contenido escrito por la persona no se traduce."""
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe")
    errores = []
    try:
        _cerrar_todas(beto)
        id_ = publicar(beto, "Préstamo de calculadora", "OFREZCO", imagenes=1)
        expira = beto.request.get(f"/api/publicaciones/{id_}").json()["fecha_expiracion"]
        hora, minutos, ampm = _hora_en_lima(expira)
        p = beto.new_page()
        p.on("pageerror", lambda e: errores.append(str(e)))
        p.goto(f"/publicaciones/{id_}")
        p.locator("#detalle:not(.d-none)").wait_for()

        # es-PE
        assert p.evaluate("document.documentElement.lang") == "es-PE"
        assert re.fullmatch(r"23 h 5\d min", _texto(p, "#restante"))
        assert re.fullmatch(r"ahora|hace \d+ minutos?", _texto(p, "#publicado"))
        m = VENCE_ES.match(_texto(p, "#vence"))
        assert m and (int(m.group(1)), m.group(2), m.group(3)) == (hora, minutos, ampm), _texto(p, "#vence")
        assert p.locator("#vence").get_attribute("datetime") == expira
        assert "24 h desde su creación" in p.locator(".datos-vigencia").inner_text()

        # en-US con el selector de la cabecera; el foco vuelve al selector
        _cambiar_idioma(p, "en-US")
        p.locator("#detalle:not(.d-none)").wait_for()
        assert p.evaluate("document.activeElement && document.activeElement.id") == "idioma"
        assert re.fullmatch(r"23 hr 5\d min", _texto(p, "#restante"))
        assert re.fullmatch(r"now|\d+ minutes? ago", _texto(p, "#publicado"))
        m = VENCE_EN.match(_texto(p, "#vence"))
        assert m and (int(m.group(1)), m.group(2), m.group(3).lower()) == (hora, minutos, ampm), _texto(p, "#vence")
        assert "24 h from creation" in p.locator(".datos-vigencia").inner_text()
        assert p.locator("#tipo").inner_text().strip() == "I offer"
        assert p.locator("#titulo").inner_text() == "Préstamo de calculadora"  # contenido del usuario: sin traducir

        # La preferencia sigue en otra página (cookie) y la tarjeta usa el plural en inglés (H-10)
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        assert p.evaluate("document.documentElement.lang") == "en-US"
        assert "1 image" in p.locator(".tarjeta-publicacion").first.inner_text()
        assert p.locator("#titulo-ahora").inner_text().strip() == "Now"

        _cambiar_idioma(p, "es-PE")
        p.locator(".tarjeta-publicacion").first.wait_for()
        assert "1 imagen" in p.locator(".tarjeta-publicacion").first.inner_text()
        assert not errores, errores
    finally:
        _cerrar_todas(beto)
        beto.close()


@pytest.mark.parametrize("idioma", ["es-PE", "en-US"])
def test_s22_t1_errores_asociados_y_traducidos(navegador, servidor, usuarios, idioma):
    """S22-04/05 (H-05, H-06): enviar vacío muestra 3 errores que nombran su campo, foco en el primero,
    aria-invalid y aria-describedby con la ayuda y el error; etiquetas asociadas y fieldset con legend."""
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe")
    try:
        p = beto.new_page()
        p.goto("/publicaciones/nueva")
        if idioma != "es-PE":
            p.click("#boton-publicar")  # error visible en es-PE antes de cambiar el idioma
            p.locator("[data-error-de='tipo']").wait_for()
            _cambiar_idioma(p, idioma)
        assert p.evaluate("[...document.querySelectorAll('label[for]')].every(l => document.getElementById(l.htmlFor))")
        assert p.locator("fieldset > legend").count() >= 1
        assert p.locator(".marca-obligatorio").count() == 3
        ayuda = "1 a 80" if idioma == "es-PE" else "1 to 80"
        assert ayuda in p.locator("#ayuda-titulo").inner_text()

        p.click("#boton-publicar")
        p.locator("[data-error-de='descripcion']").wait_for()
        textos = tuple(p.locator(f"[data-error-de='{c}']").inner_text().strip() for c in ("tipo", "titulo", "descripcion"))
        assert textos == ERRORES[idioma]
        assert p.evaluate("document.activeElement.name") == "tipo"
        assert p.get_attribute("#titulo", "aria-invalid") == "true"
        assert set(p.get_attribute("#titulo", "aria-describedby").split()) == {"ayuda-titulo", "error-titulo"}

        # El mismo error devuelto por la API llega en el idioma de la cookie
        r = beto.request.post("/api/publicaciones", data={"tipo": "OFREZCO", "titulo": " ", "descripcion": "x"})
        assert r.status == 422 and r.json()["detail"] == ERRORES[idioma][1]
    finally:
        beto.close()


def test_s22_t1_publicar_ver_publicacion_cupo_y_mis_publicaciones(navegador, servidor, usuarios):
    """S22-06 (H-03, H-08, H-11): el cupo se calcula (2 de 3 tras publicar), «Ver publicación» abre el aviso
    creado y Mis publicaciones lista los propios con su vencimiento."""
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe")
    errores = []
    try:
        _cerrar_todas(beto)
        publicar(beto, "Busco grupo de estudio", "NECESITO")
        p = beto.new_page()
        p.on("pageerror", lambda e: errores.append(str(e)))
        p.goto("/publicaciones/nueva")
        p.locator("#cupo:has-text('1 de 3')").wait_for()
        p.check("#tipo-ACTIVIDAD")
        p.fill("#titulo", "Repaso de física")
        p.fill("#descripcion", "Aula 204, a las 4 p. m.")
        p.click("#boton-publicar")
        p.locator("#confirmacion:not([hidden])").wait_for()
        p.locator("#cupo:has-text('2 de 3')").wait_for()
        p.click("#ver-publicacion")
        p.wait_for_url(re.compile(r"/publicaciones/[0-9a-f]{24}$"))
        p.locator("#detalle:not(.d-none)").wait_for()
        assert p.locator("#titulo").inner_text() == "Repaso de física"

        p.goto("/publicaciones/mias")
        p.locator("#lista li").nth(1).wait_for()
        filas = p.locator("#lista li")
        assert filas.count() == 2
        for i in range(2):
            vence = re.sub(r"[  ]", " ", filas.nth(i).locator("time").inner_text())
            assert VENCE_ES.match(vence.removeprefix("Vence ")), vence
        assert not errores, errores
    finally:
        _cerrar_todas(beto)
        beto.close()


def test_s22_insignia_de_chats_con_plural_y_que_se_limpia(navegador, servidor, usuarios):
    """S22-07 (H-09, H-10): la insignia de Mis chats usa PluralRules («1 nuevo» / «1 new») y se quita al leer."""
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe")
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        chat_id = responder(ana, publicar(caro, "Vendo cuaderno", "OFREZCO"))
        p = caro.new_page()
        p.goto("/feed")
        p.locator("#nav-no-leidos[data-cargado='1']").wait_for(state="attached")
        assert p.locator("#nav-no-leidos").inner_text().strip() == "1 nuevo"
        _cambiar_idioma(p, "en-US")
        p.locator("#nav-no-leidos[data-cargado='1']").wait_for(state="attached")
        assert p.locator("#nav-no-leidos").inner_text().strip() == "1 new"
        p.goto(f"/chats/{chat_id}")
        p.locator("#historial .burbuja").first.wait_for()
        p.goto("/feed")
        p.locator("#nav-no-leidos[data-cargado='1']").wait_for(state="attached")
        assert p.locator("#nav-no-leidos").is_hidden()
    finally:
        _cerrar_todas(caro)
        caro.close()
        ana.close()


@pytest.mark.parametrize("ancho", [320, 375])
def test_s22_selector_sin_desborde_en_movil(navegador, servidor, usuarios, ancho):
    """S22-08: con el selector en la cabecera no hay desplazamiento horizontal a 320 y 375 px, en los dos idiomas."""
    anonimo = _contexto(navegador, servidor, ancho=ancho, alto=740)
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe", ancho=ancho, alto=740)
    try:
        for contexto, rutas in ((anonimo, ["/", "/login"]), (beto, ["/feed", "/publicaciones/nueva"])):
            p = contexto.new_page()
            for idioma in ("es-PE", "en-US"):
                p.goto(rutas[0])
                if p.evaluate("document.documentElement.lang") != idioma:
                    _cambiar_idioma(p, idioma)
                for ruta in rutas:
                    p.goto(ruta)
                    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (ruta, idioma)
                    caja = p.locator("#idioma").bounding_box()
                    assert caja and caja["height"] >= 24 and caja["x"] + caja["width"] <= ancho, (ruta, idioma, caja)
    finally:
        anonimo.close()
        beto.close()


def test_s22_contraste_en_tema_oscuro_y_en_us(navegador, servidor, usuarios):
    """S22-09 (H-12): en tema oscuro y en-US, el enlace de salto, el selector y los textos secundarios tienen
    contraste ≥ 4.5:1 y axe no encuentra violaciones serias de contraste ni de etiquetas."""
    from axe_playwright_python.sync_playwright import Axe

    beto = _contexto(navegador, servidor, "beto@unas.edu.pe")
    try:
        _cerrar_todas(beto)
        publicar(beto, "Chip de contraste", "ACTIVIDAD")
        p = beto.new_page()
        p.emulate_media(reduced_motion="reduce")  # sin transición de colores: se mide el color final
        p.goto("/feed")
        _cambiar_idioma(p, "en-US")
        if p.evaluate("document.documentElement.dataset.bsTheme") != "dark":
            p.click("#boton-tema")
        p.locator(".tarjeta-publicacion").first.wait_for()
        p.keyboard.press("Tab")  # el enlace de salto se muestra con el foco
        for selector in (".salto-contenido", "#idioma", ".subtitulo-ahora", ".chip-expira", "#detalle .small"):
            ratios = p.evaluate(CONTRASTE_JS, selector)
            assert ratios and min(ratios) >= 4.5, (selector, ratios)
        hallazgos = [(v["id"], [n["target"] for n in v["nodes"]][:3]) for v in Axe().run(p).response["violations"]
                     if v["id"] in REGLAS_CONTRASTE_Y_ETIQUETAS and v["impact"] in ("serious", "critical")]
        assert not hallazgos, hallazgos
    finally:
        _cerrar_todas(beto)
        beto.close()
