"""Unidad III · Sesión 20 (ADR-020, ampliado por ADR-023): responsividad mobile-first en el navegador.

Cortes del ADR-020: 520 px (resumen de 1 a 3 columnas), 768 px (botón «Menú» por debajo) y 1024 px (bandeja y
detalle en paralelo; por debajo, la tarjeta abre /publicaciones/{id}). Objetivos de 44 px, pie de 36 px,
salto al contenido y foco visible. El desplazamiento horizontal (320 a 1280 px) está en test_responsivo.py.
"""
import pytest

from tests.e2e.navegador.conftest import iniciar_sesion, publicar


@pytest.fixture(scope="module")
def escenario(navegador, servidor, usuarios):
    autor = navegador.new_context(base_url=servidor)
    try:
        iniciar_sesion(autor, "beto@unas.edu.pe")
        return {"ids": [publicar(autor, "Busco grupo de física", "NECESITO"),
                        publicar(autor, "Presto calculadora", "OFREZCO")]}
    finally:
        autor.close()


def _pagina(navegador, servidor, ancho, correo="ana@unas.edu.pe", alto=800):
    contexto = navegador.new_context(base_url=servidor, locale="es-PE", viewport={"width": ancho, "height": alto})
    if correo:
        iniciar_sesion(contexto, correo)
    return contexto, contexto.new_page()


def _caja(pagina, selector):
    return pagina.locator(selector).first.bounding_box()


@pytest.mark.parametrize("ancho,columnas", [(360, 1), (519, 1), (520, 3), (1280, 3)])
def test_resumen_de_1_a_3_columnas_en_520(navegador, servidor, escenario, ancho, columnas):
    contexto, p = _pagina(navegador, servidor, ancho)
    try:
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        xs = {round(c["x"]) for c in (n.bounding_box() for n in p.locator(".dato-resumen").all())}
        assert len(xs) == columnas, xs
        assert p.locator("#dato-visibles").inner_text() == "2"
        p.locator("#dato-cupo:has-text('0 de 3')").wait_for()  # ana no tiene publicaciones activas
        assert "24 h aviso · 24 h chat" in p.locator(".resumen-ahora").inner_text()
    finally:
        contexto.close()


@pytest.mark.parametrize("ancho", [320, 390])
def test_movil_publicar_arriba_y_al_100_por_ciento(navegador, servidor, escenario, ancho):
    contexto, p = _pagina(navegador, servidor, ancho)
    try:
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        boton, titulo = _caja(p, "#publicar-aviso"), _caja(p, "#titulo-ahora")
        contenido = p.locator(".cabecera-ahora").bounding_box()
        assert p.locator("#publicar-aviso").inner_text().strip() == "+ Publicar un aviso"
        assert abs(boton["width"] - contenido["width"]) < 1 and boton["y"] < titulo["y"]  # 100 % y arriba
        assert boton["height"] >= 44
    finally:
        contexto.close()


def test_desde_768_publicar_a_la_derecha_del_titulo(navegador, servidor, escenario):
    contexto, p = _pagina(navegador, servidor, 768)
    try:
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        boton, titulo = _caja(p, "#publicar-aviso"), _caja(p, "#titulo-ahora")
        assert boton["x"] > titulo["x"] + titulo["width"] and boton["width"] < 400
    finally:
        contexto.close()


@pytest.mark.parametrize("ancho", [360, 390, 767])  # S20-TP-02 a 390 px
def test_boton_menu_44_con_aria_y_escape_devuelve_el_foco(navegador, servidor, usuarios, ancho):
    contexto, p = _pagina(navegador, servidor, ancho)
    try:
        p.goto("/feed")
        menu = p.locator("#boton-menu")
        caja = menu.bounding_box()
        assert caja["width"] >= 44 and caja["height"] >= 44
        assert menu.inner_text().strip() == "Menú"
        assert menu.get_attribute("aria-controls") == "nav-principal"
        assert menu.get_attribute("aria-expanded") == "false"
        menu.focus()
        p.keyboard.press("Enter")
        p.locator("#nav-principal.show").wait_for()
        assert menu.get_attribute("aria-expanded") == "true"
        p.locator("#nav-principal a[href='/chats']").focus()
        p.keyboard.press("Escape")
        p.locator("#nav-principal:not(.show):not(.collapsing)").wait_for(state="attached")
        assert menu.get_attribute("aria-expanded") == "false"
        assert p.evaluate("document.activeElement.id") == "boton-menu"
    finally:
        contexto.close()


def test_desde_768_sin_boton_menu(navegador, servidor, usuarios):
    contexto, p = _pagina(navegador, servidor, 768)
    try:
        p.goto("/feed")
        assert not p.locator("#boton-menu").is_visible()
        assert p.locator("#nav-principal a[href='/chats']").is_visible()
    finally:
        contexto.close()


def test_desde_1024_bandeja_y_detalle_en_paralelo(navegador, servidor, escenario):
    contexto, p = _pagina(navegador, servidor, 1280)
    try:
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").nth(1).wait_for()
        panel = p.locator("#panel-detalle")
        p.locator("#panel-detalle #detalle:not(.d-none)").wait_for()  # la primera tarjeta queda elegida
        bandeja, lateral = _caja(p, ".bandeja-ahora"), panel.bounding_box()
        assert lateral["x"] >= bandeja["x"] + bandeja["width"] and abs(lateral["y"] - bandeja["y"]) < 2
        assert panel.evaluate("n => getComputedStyle(n).position") == "sticky"
        segunda = p.locator(".tarjeta-publicacion").nth(1)
        titulo = segunda.locator(".enlace-titulo").inner_text()
        segunda.locator(".enlace-titulo").click()
        p.locator(f"#panel-detalle #titulo:text-is('{titulo}')").wait_for()
        assert p.url.endswith("/feed")  # sin salir de Ahora
        assert segunda.get_attribute("aria-current") == "true"  # selección marcada, no solo con color
        assert p.locator(".tarjeta-publicacion[aria-current=true]").count() == 1
        assert p.evaluate("document.activeElement.id") == "titulo"
        assert "Responder" in p.locator("#panel-detalle #acciones").inner_text()
        assert p.locator("#panel-detalle h2#titulo").count() == 1  # h1 es «Ahora»
    finally:
        contexto.close()


@pytest.mark.parametrize("ancho", [390, 1023])
def test_bajo_1024_la_tarjeta_abre_la_pagina_del_detalle(navegador, servidor, escenario, ancho):
    contexto, p = _pagina(navegador, servidor, ancho)
    try:
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        assert not p.locator("#panel-detalle").is_visible()  # apilado: sin panel vacío
        p.locator(".tarjeta-publicacion .enlace-titulo").first.click()
        p.wait_for_url("**/publicaciones/*")
        detalle = p.locator("#detalle:not(.d-none)")
        detalle.wait_for()
        assert detalle.is_visible() and p.locator("h1#titulo").count() == 1
        assert detalle.evaluate("n => getComputedStyle(n).display") != "none"
    finally:
        contexto.close()


@pytest.mark.parametrize("ancho", [320, 360, 390])  # S20-TP-06 a 320 y 360 px
def test_controles_44_px_y_enlaces_del_pie_36_px(navegador, servidor, escenario, ancho):
    contexto, p = _pagina(navegador, servidor, ancho)
    try:
        for ruta, listo in [("/feed", ".tarjeta-publicacion"), ("/publicaciones/nueva", "#titulo")]:
            p.goto(ruta)
            p.locator(listo).first.wait_for()
            bajos = p.evaluate("""() => [...document.querySelectorAll(
                'main .btn, main .form-control, main .form-select, .barra .btn')]
              .filter((n) => n.offsetParent !== null)
              .map((n) => [n.id || n.className, n.getBoundingClientRect().height])
              .filter(([, alto]) => alto < 44)""")
            assert not bajos, (ruta, bajos)
            pie = p.evaluate("() => [...document.querySelectorAll('.pie-enlaces a')].map((n) => n.getBoundingClientRect().height)")
            assert pie and min(pie) >= 36, pie
    finally:
        contexto.close()


def test_salto_al_contenido_y_foco_visible(navegador, servidor, usuarios):
    contexto, p = _pagina(navegador, servidor, 390)
    try:
        p.goto("/feed")
        salto = p.locator(".salto-contenido")
        # es el primer elemento enfocable de la página
        assert p.evaluate("document.querySelector('a[href], button, input, select, textarea').className") == "salto-contenido"
        if navegador.browser_type.name == "webkit":
            salto.focus()  # WebKit (como Safari) no lleva el foco a los enlaces con Tab por defecto
        else:
            p.keyboard.press("Tab")
            assert p.evaluate("document.activeElement.className") == "salto-contenido"
            assert salto.evaluate("n => getComputedStyle(n).outlineStyle") == "solid"  # :focus-visible
        assert salto.inner_text().strip() == "Ir al contenido principal" and salto.is_visible()
        p.keyboard.press("Enter")
        assert p.evaluate("document.activeElement.id") == "contenido"
        p.keyboard.press("Tab")
        enfocado = p.evaluate("() => { const n = document.activeElement; const e = getComputedStyle(n);"
                              " return [n.closest('main') !== null, e.outlineStyle, parseFloat(e.outlineWidth)]; }")
        assert enfocado[0] and enfocado[1] == "solid" and enfocado[2] >= 2
    finally:
        contexto.close()
