"""v2.4 (bloque 2): búsqueda en el feed, migas de pan, vista previa del video, /ayuda y mensajes de
moderación traducidos a en-US."""
from tests.e2e.navegador.conftest import iniciar_sesion, publicar

WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64  # cabecera EBML: basta para elegir el archivo (no se sube)


def test_busqueda_en_el_feed_con_tipo_y_en_la_url(navegador, servidor, usuarios):
    caro = navegador.new_context(base_url=servidor, locale="es-PE")
    try:
        iniciar_sesion(caro, "caro@unas.edu.pe")
        publicar(caro, "Clases de Física", "OFREZCO")
        publicar(caro, "Busco química", "NECESITO")
        p = caro.new_page()
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        assert p.locator("label[for=busqueda]").is_visible()
        p.fill("#busqueda", "FISICA")
        p.press("#busqueda", "Enter")
        p.wait_for_url("**/feed?q=FISICA")
        p.locator(".tarjeta-publicacion:has-text('Busco química')").wait_for(state="detached")
        assert p.locator(".tarjeta-publicacion").count() == 1 and "Clases de Física" in p.locator("#lista").inner_text()
        p.goto("/feed?q=fisica&tipo=NECESITO")  # se conserva al recargar, combinado con el tipo
        p.locator("#vacio:not(.d-none)").wait_for()
        assert p.locator("#vacio-texto").inner_text() == "No hay publicaciones que coincidan con tu búsqueda"
        assert p.input_value("#busqueda") == "fisica" and p.input_value("#filtro-tipo") == "NECESITO"
        p.click("#quitar-filtro")
        p.locator(".tarjeta-publicacion >> nth=1").wait_for()
        assert p.input_value("#busqueda") == "" and p.url.endswith("/feed")
    finally:
        for pub in caro.request.get("/api/publicaciones/mias").json().get("items", []):
            caro.request.post(f"/api/publicaciones/{pub['id']}/cerrar")
        caro.close()


def test_migas_vista_previa_de_video_y_recordatorio(navegador, servidor, usuarios, tmp_path):
    ana = navegador.new_context(base_url=servidor, locale="es-PE")
    try:
        iniciar_sesion(ana, "ana@unas.edu.pe")
        p = ana.new_page()
        p.goto("/publicaciones/nueva")
        migas = p.locator("nav.migas")
        assert migas.get_attribute("aria-label") == "Ruta de navegación"
        assert migas.locator("a[href='/feed']").inner_text() == "Ahora"
        assert migas.locator("[aria-current=page]").inner_text() == "Publicar un aviso"
        assert p.locator("#recordatorio-normas a[href='/normas']").is_visible()
        video = tmp_path / "clase.webm"
        video.write_bytes(WEBM)
        p.set_input_files("#video", str(video))
        p.locator("#vista-video:not([hidden]) video").wait_for()
        p.click("#quitar-video")
        assert p.locator("#vista-video").is_hidden() and p.evaluate("document.getElementById('video').files.length") == 0
        p.goto("/normas")
        assert p.locator("nav.migas a[href='/ayuda']").count() == 1
        p.goto("/ayuda")
        for tema in ("buscar", "editar", "videollamada", "bloquear", "normas", "idioma"):
            assert p.locator(f"#ayuda-{tema}").is_visible()
    finally:
        ana.close()


def test_mensaje_de_moderacion_en_ingles(navegador, servidor, usuarios):
    ana = navegador.new_context(base_url=servidor, locale="en-US")
    try:
        iniciar_sesion(ana, "ana@unas.edu.pe")
        ana.add_cookies([{"name": "banca_idioma", "value": "en-US", "url": servidor}])
        r = ana.request.post("/api/publicaciones", data={"tipo": "OFREZCO", "titulo": "Aviso",
                                                         "descripcion": "te voy a matar"})
        assert r.status == 422
        assert r.json()["detail"] == ("Not published: the text breaks rule N-02 No threats or violence. "
                                      "Please check the Community Guidelines.")
    finally:
        ana.close()


def test_perfil_no_pisa_lo_escrito_si_la_carga_llega_tarde(navegador, servidor, usuarios):
    """Antes, si la persona escribía antes de que llegara GET /api/cuentas/me/perfil, la respuesta borraba lo
    escrito y guardar daba 422 (falló así en Firefox en la suite completa)."""
    caro = navegador.new_context(base_url=servidor, locale="es-PE")
    try:
        iniciar_sesion(caro, "caro@unas.edu.pe")
        p = caro.new_page()
        retenidas = []
        p.route("**/api/cuentas/me/perfil", lambda ruta: retenidas.append(ruta))  # la respuesta queda en espera
        p.goto("/perfil#videollamada")
        while not retenidas:
            p.wait_for_timeout(50)
        p.fill("#nombre", "Caro Luna")
        p.select_option("#carrera", "Zootecnia")
        with p.expect_response("**/api/cuentas/me/perfil"):
            retenidas[0].continue_()  # ahora llega la carga, después de lo escrito
        p.wait_for_timeout(200)
        assert p.input_value("#nombre") == "Caro Luna" and p.input_value("#carrera") == "Zootecnia"
        p.click("#form-identidad button[type=submit]")
        p.locator("#mensajes-identidad .alert-success").wait_for()
    finally:
        caro.close()
