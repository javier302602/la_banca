"""Unidad III · Bloque 6: escenarios E-01 y E-02 (docs/unidad3/sesion_19/escenarios.csv) y las pruebas TP de la
S20 (sesion_20/matriz_pruebas.csv) y la S21 (sesion_21/documentacion/pruebas.csv) que no cubre otro archivo.

Los IDs se escriben S20-TP-xx y S21-TP-xx porque los dos CSV repiten la numeración TP-01…; la relación completa
regla → código → prueba está en docs/unidad3/trazabilidad_implementacion.csv.
"""
import re

import pytest

from tests.e2e.navegador.conftest import iniciar_sesion, publicar

MSG_TIPO = "Selecciona un tipo de publicación."
MSG_VACIO_TIPO = "No hay publicaciones de este tipo en este momento"


def _contexto(navegador, servidor, correo, ancho, alto=800):
    contexto = navegador.new_context(base_url=servidor, locale="es-PE", viewport={"width": ancho, "height": alto})
    iniciar_sesion(contexto, correo)
    return contexto


def _cerrar_todas(contexto):
    for p in contexto.request.get("/api/publicaciones/mias").json()["items"]:
        contexto.request.post(f"/api/publicaciones/{p['id']}/cerrar")


def _sin_desplazamiento_horizontal(pagina):
    return pagina.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def test_e01_publicar_un_repaso_desde_el_movil(navegador, servidor, usuarios):
    """E-01 (360 px): Publicar desde el menú colapsado, error junto al campo sin perder lo escrito, confirmación con
    código LB y el aviso en Mis publicaciones (con «Cerrar») y primero en Ahora como «Tu publicación»."""
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe", 360, 740)
    try:
        _cerrar_todas(caro)
        p = caro.new_page()
        p.goto("/feed")
        p.click("#boton-menu")
        p.locator("#nav-principal.show").wait_for()
        p.locator("#nav-principal a[href='/publicaciones/nueva']").click()
        p.wait_for_url("**/publicaciones/nueva")
        p.locator("#cupo:has-text('0 de 3')").wait_for()
        assert "24 horas" in p.locator("#aviso-vigencia").inner_text()

        # Excepción 1: sin tipo → mensaje junto al campo y el texto se conserva
        p.fill("#titulo", "Repaso de derivadas")
        p.fill("#descripcion", "Biblioteca, 25 min. Revisaremos dos ejercicios antes de clase")
        p.click("#boton-publicar")
        p.locator(f"[data-error-de='tipo']:has-text('{MSG_TIPO}')").wait_for()
        assert p.input_value("#titulo") == "Repaso de derivadas"
        assert _sin_desplazamiento_horizontal(p)

        p.check("#tipo-ACTIVIDAD")
        p.click("#boton-publicar")
        p.locator("#confirmacion:not([hidden])").wait_for()
        assert re.fullmatch(r"LB-\d{3,}", p.locator("#codigo-publicacion").inner_text())
        p.click("#ver-mias")
        fila = p.locator("#lista li", has_text="Repaso de derivadas")
        fila.wait_for()
        assert fila.get_by_role("button", name="Cerrar publicación").count() == 1
        p.goto("/feed")
        primera = p.locator(".tarjeta-publicacion").first
        primera.locator(".enlace-titulo:text-is('Repaso de derivadas')").wait_for()
        assert primera.locator(".etiqueta-propia").inner_text() == "Tu publicación"
    finally:
        _cerrar_todas(caro)
        caro.close()


def test_e02_encontrar_el_repaso_y_responder_en_escritorio(navegador, servidor, usuarios):
    """E-02 (1024 px): filtrar por Actividad, abrir el aviso (panel de detalle), Responder con la tarjeta de contexto,
    abrir el chat 1 a 1 y ver «N nuevos» del otro lado; al volver, «Abrir chat» reemplaza a «Responder»."""
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe", 1024)
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe", 1024)
    try:
        _cerrar_todas(ana)
        pid = publicar(ana, "Repaso de derivadas", "ACTIVIDAD")
        publicar(ana, "Presto apuntes de física", "OFREZCO")
        p = beto.new_page()
        p.goto("/feed")
        oferta = p.locator(".tarjeta-publicacion", has_text="Presto apuntes de física")
        oferta.wait_for()
        p.select_option("#filtro-tipo", "ACTIVIDAD")
        oferta.wait_for(state="detached")
        tarjeta = p.locator(f".tarjeta-publicacion[data-id='{pid}']")
        tarjeta.locator(".enlace-titulo").click()
        p.locator("#panel-detalle #titulo:text-is('Repaso de derivadas')").wait_for()
        responder = p.locator(f"#panel-detalle #acciones a[href='/publicaciones/{pid}/responder']")
        responder.click()
        p.wait_for_url(f"**/publicaciones/{pid}/responder")
        p.locator("#contexto:not(.d-none)").wait_for()
        assert p.inner_text("#contexto-autor") == "@ana_07"
        p.fill("#texto", "Hola, me sumo al repaso")
        p.click("#form-mensaje button[type=submit]")
        p.wait_for_url(re.compile(r"/chats/[0-9a-f]{24}$"))
        p.goto("/chats")
        p.locator("#lista a", has_text="Repaso de derivadas").wait_for()

        q = ana.new_page()
        q.goto("/feed")
        q.locator("#nav-no-leidos:not(.d-none)").wait_for()
        assert re.search(r"\d", q.inner_text("#nav-no-leidos"))

        # Excepción 2: ya hay chat sobre ese aviso → «Abrir chat» en lugar de «Responder»
        p.goto("/feed?tipo=ACTIVIDAD")
        p.locator(f".tarjeta-publicacion[data-id='{pid}'] .enlace-titulo").click()
        acciones = p.locator("#panel-detalle #acciones")
        acciones.locator("a:has-text('Abrir chat')").wait_for()
        assert "Responder" not in acciones.inner_text()
    finally:
        _cerrar_todas(ana)
        ana.close()
        beto.close()


def test_s20_tp05_estado_y_cupo_en_vivo_a_390(navegador, servidor, usuarios):
    """S20-TP-05 (390 px): al publicar, la confirmación se anuncia en una región role=status y el cupo de Ahora
    pasa a «1 de 3»."""
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe", 390)
    try:
        _cerrar_todas(caro)
        p = caro.new_page()
        p.goto("/feed")
        p.locator("#dato-cupo:has-text('0 de 3')").wait_for()
        p.click("#publicar-aviso")
        p.wait_for_url("**/publicaciones/nueva")
        p.check("#tipo-OFREZCO")
        p.fill("#titulo", "Prueba S20")
        p.fill("#descripcion", "Validación en vivo")
        p.click("#boton-publicar")
        confirmacion = p.locator("#confirmacion:not([hidden])")
        confirmacion.wait_for()
        assert confirmacion.get_attribute("role") == "status"
        assert "Aviso publicado" in confirmacion.inner_text()
        p.goto("/feed")
        p.locator("#dato-cupo:has-text('1 de 3')").wait_for()
    finally:
        _cerrar_todas(caro)
        caro.close()


def test_s21_tp07_filtro_sin_resultados_muestra_estado_vacio(navegador, servidor, usuarios):
    """S21-TP-07: un filtro sin coincidencias informa un estado vacío comprensible (y el filtro activo se distingue
    por el botón «Ver todos»)."""
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe", 1280)
    try:
        _cerrar_todas(ana)
        publicar(ana, "Solo una actividad", "ACTIVIDAD")
        p = ana.new_page()
        p.goto("/feed?tipo=NECESITO")
        vacio = p.locator("#vacio:not(.d-none)")
        vacio.wait_for()
        assert MSG_VACIO_TIPO in vacio.inner_text()
        assert p.locator(".tarjeta-publicacion").count() == 0
        assert p.locator("#quitar-filtro").is_visible()
    finally:
        _cerrar_todas(ana)
        ana.close()


CONTRASTE_JS = """(selector) => {
  const rgb = (c) => c.match(/[\\d.]+/g).slice(0, 3).map(Number);
  const lum = (c) => { const [r, g, b] = rgb(c).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
                       return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const fondo = (n) => { while (n) { const f = getComputedStyle(n).backgroundColor;
                                     if (!/rgba\\(.*, 0\\)$|transparent/.test(f)) return f; n = n.parentElement; } return "rgb(255,255,255)"; };
  return [...document.querySelectorAll(selector)].map((n) => {
    const a = lum(getComputedStyle(n).color), b = lum(fondo(n));
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  });
}"""


@pytest.mark.parametrize("modo", ["claro", "oscuro"])
def test_s21_tp10_tema_mantiene_el_contraste(navegador, servidor, usuarios, modo):
    """S21-TP-10: con el control de tema, superficies y textos cambian y mantienen contraste AA (texto, botón
    principal y chips de tipo); el modo oscuro usa el fondo #0b0b0f."""
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe", 1280)
    try:
        publicar(ana, "Chip de prueba", "NECESITO")
        p = ana.new_page()
        p.emulate_media(reduced_motion="reduce")  # sin transición de colores: se mide el color final
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        if modo == "oscuro" and p.evaluate("document.documentElement.dataset.bsTheme") != "dark":
            p.click("#boton-tema")
        if modo == "claro" and p.evaluate("document.documentElement.dataset.bsTheme") == "dark":
            p.click("#boton-tema")
        fondo = p.evaluate("getComputedStyle(document.body).backgroundColor")
        assert fondo == ("rgb(11, 11, 15)" if modo == "oscuro" else "rgb(244, 242, 250)")
        for selector in ("main h1", ".subtitulo-ahora", "#publicar-aviso", ".etiqueta-tipo", ".enlace-titulo"):
            ratios = p.evaluate(CONTRASTE_JS, selector)
            assert ratios and min(ratios) >= 4.5, (modo, selector, ratios)
        assert p.evaluate("getComputedStyle(document.querySelector('#publicar-aviso')).backgroundImage") == "none"
    finally:
        _cerrar_todas(ana)
        ana.close()
