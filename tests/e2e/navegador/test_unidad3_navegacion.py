"""Unidad III · Sesión 19 (ADR-019, ampliado por ADR-022): navegación, flujos y retornos en el navegador.

Puntos de interacción P-01 a P-06 (docs/unidad3/sesion_19/puntos_interaccion.csv) y hallazgos #15, #19 y #28.
"""
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from tests.e2e.navegador.conftest import esperar_condicion, iniciar_sesion, publicar, responder

MENU = ["Ahora", "Publicar", "Mis publicaciones", "Mis chats", "Videollamada"]


def _contexto(navegador, servidor, correo, **opciones):
    contexto = navegador.new_context(base_url=servidor, locale="es-PE", **opciones)
    iniciar_sesion(contexto, correo)
    return contexto


def _cerrar_todas(contexto):
    for p in contexto.request.get("/api/publicaciones/mias").json()["items"]:
        contexto.request.post(f"/api/publicaciones/{p['id']}/cerrar")


def test_p01_menu_seccion_activa_insignia_y_admin(navegador, servidor, usuarios):
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe", viewport={"width": 1280, "height": 900})
    dani = _contexto(navegador, servidor, "dani@unas.edu.pe", viewport={"width": 1280, "height": 900})
    try:
        p = ana.new_page()
        for ruta, nombre in [("/feed", "Ahora"), ("/publicaciones/nueva", "Publicar"), ("/publicaciones/mias", "Mis publicaciones"),
                             ("/chats", "Mis chats"), ("/videollamada", "Videollamada")]:
            p.goto(ruta)
            menu = [n.strip() for n in p.locator("#nav-principal .navbar-nav .nav-link").all_inner_texts()]
            assert [m.split("\n")[0].strip() for m in menu] == MENU
            activo = p.locator("#nav-principal [aria-current=page]")
            assert activo.count() == 1 and nombre in activo.inner_text()
        # A la derecha: Mi perfil y Cerrar sesión; «Admin» solo para administradores (ADR-022)
        assert p.locator("#nav-nickname").inner_text().strip() == "Mi perfil"
        assert p.locator("[data-cerrar-sesion]").count() == 1 and p.locator("#nav-admin").count() == 0
        q = dani.new_page()
        q.goto("/feed")
        assert q.locator("#nav-admin").count() == 1

        # Insignia «N nuevos»: se refresca cada 30 s con la cabecera que NO reinicia la inactividad (RF-AUT-25)
        p.clock.install()
        p.goto("/feed")
        with p.expect_request(lambda r: r.url.endswith("/api/chats") and r.headers.get("x-actualizacion-automatica") == "1",
                              timeout=10_000):
            p.clock.fast_forward(31_000)
    finally:
        ana.close()
        dani.close()


def test_p02_filtro_se_mantiene_al_recargar_y_ver_todos(navegador, servidor, usuarios):
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe")
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        publicar(caro, "Repaso de derivadas", "ACTIVIDAD")
        publicar(caro, "Busco calculadora", "NECESITO")
        p = ana.new_page()
        p.goto("/feed")
        p.locator(".tarjeta-publicacion").first.wait_for()
        p.locator(".tarjeta-publicacion", has_text="Busco calculadora").wait_for()
        p.select_option("#filtro-tipo", "ACTIVIDAD")
        p.locator(".tarjeta-publicacion", has_text="Busco calculadora").wait_for(state="detached")
        assert p.locator(".tarjeta-publicacion", has_text="Repaso de derivadas").count() >= 1
        assert p.url.endswith("/feed?tipo=ACTIVIDAD")
        p.reload()                                         # el filtro se mantiene al recargar
        p.locator(".tarjeta-publicacion", has_text="Repaso de derivadas").wait_for()
        assert p.input_value("#filtro-tipo") == "ACTIVIDAD"
        assert p.locator(".tarjeta-publicacion", has_text="Busco calculadora").count() == 0
        p.click("#quitar-filtro")                          # «Ver todos»
        p.locator(".tarjeta-publicacion", has_text="Busco calculadora").wait_for()
        assert p.input_value("#filtro-tipo") == "" and p.url.endswith("/feed")
        # Bloque de 20, de la más reciente a la más antigua (la API manda el orden y el tamaño)
        r = ana.request.get("/api/feed").json()
        # como fechas: en texto, «07Z» (0 ms) quedaría antes que «07.026Z» del mismo segundo
        fechas = [datetime.fromisoformat(i["fecha_creacion"].replace("Z", "+00:00")) for i in r["items"]]
        assert r["tamano_bloque"] == 20 and fechas == sorted(fechas, reverse=True)
    finally:
        _cerrar_todas(caro)
        caro.close()
        ana.close()


def test_p03_detalle_propio_ajeno_y_vencido(navegador, servidor, usuarios, base_navegador):
    db, _ = base_navegador
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe")
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        pid = publicar(caro, "Apuntes limpios de Cálculo I")
        # Ajena: descripción, @autor, tiempo restante, Responder y Reportar
        p = ana.new_page()
        p.goto(f"/publicaciones/{pid}")
        p.locator("#detalle:not(.d-none)").wait_for()
        assert "@caro_3" in p.locator("#autor").inner_text() and p.locator("#restante").inner_text()
        acciones = p.locator("#acciones").inner_text()
        assert "Responder" in acciones and "Reportar" in acciones and "Cerrar publicación" not in acciones
        # Propia: «Tu publicación» y «Cerrar publicación», sin Responder ni Reportar (#15)
        q = caro.new_page()
        q.goto(f"/publicaciones/{pid}")
        q.locator("#detalle:not(.d-none)").wait_for()
        assert q.locator("#propia").is_visible()
        acciones = q.locator("#acciones").inner_text()
        assert "Cerrar publicación" in acciones and "Responder" not in acciones and "Reportar" not in acciones
        q.click("#cerrar-publicacion")
        dialogo = q.locator("#dialogo-cerrar-publicacion")
        assert "«Apuntes limpios de Cálculo I»" in dialogo.inner_text() and "no se puede reactivar" in dialogo.inner_text()
        dialogo.get_by_role("button", name="Cerrar publicación").click()
        q.wait_for_url("**/publicaciones/mias")
        # Vencida (o cerrada): aviso y «← Volver al feed»
        db.publications.update_one({"_id": ObjectId(pid)}, {"$set": {"expiresAt": datetime.now(timezone.utc) - timedelta(minutes=1)}})
        p.goto(f"/publicaciones/{pid}")
        p.locator("#mensajes-detalle:has-text('Esta publicación ya no está disponible')").wait_for()
        assert p.locator("a.enlace-retorno[href='/feed']").inner_text().strip() == "← Volver al feed"
    finally:
        _cerrar_todas(caro)
        caro.close()
        ana.close()


def test_p05_p06_responder_con_contexto_abrir_chat_y_borrador(navegador, servidor, usuarios):
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe")
    beto = _contexto(navegador, servidor, "beto@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        pid = publicar(caro, "Repaso de derivadas", "ACTIVIDAD")
        p = beto.new_page()
        p.goto(f"/publicaciones/{pid}/responder")
        contexto = p.locator("#contexto:not(.d-none)")
        contexto.wait_for()
        texto = contexto.inner_text()
        assert "Repaso de derivadas" in texto and "Actividad" in texto and "@caro_3" in texto and "Los presto" in texto
        assert p.locator("#form-mensaje [type=submit]").inner_text().strip() == "Enviar y abrir chat"
        volver = p.locator("a.enlace-retorno")
        assert volver.inner_text().strip() == "← Volver a la publicación"
        caja = volver.bounding_box()
        assert caja["height"] >= 24 and caja["width"] >= 24                     # WCAG 2.5.8
        # Con un mensaje escrito, volver pide confirmar antes de descartar (P-06)
        p.fill("#texto", "Hola, me apunto")
        volver.click()
        p.locator("#dialogo-descartar").get_by_role("button", name="Seguir editando").click()
        assert p.input_value("#texto") == "Hola, me apunto"
        # Enviar y abrir chat → el chat; si se vuelve a Responder, ofrece «Abrir chat»
        p.click("#form-mensaje [type=submit]")
        p.wait_for_url("**/chats/*")
        chat = p.url.rsplit("/", 1)[1]
        assert p.locator("a.enlace-retorno[href='/chats']").inner_text().strip() == "← Mis chats"
        p.goto(f"/publicaciones/{pid}/responder")
        abrir = p.locator("#chat-existente:not(.d-none) #abrir-chat")
        abrir.wait_for()
        assert abrir.get_attribute("href") == f"/chats/{chat}" and p.locator("#form-mensaje").is_hidden()
    finally:
        _cerrar_todas(caro)
        caro.close()
        beto.close()


def test_reportar_con_contexto_motivos_y_retorno(navegador, servidor, usuarios):
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe")
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        pid = publicar(caro, "Vendo apuntes", "OFREZCO")
        p = ana.new_page()
        p.goto(f"/publicaciones/{pid}/reportar")
        tarjeta = p.locator("#contexto-reporte:not(.d-none)")
        tarjeta.wait_for()
        assert "Vendo apuntes" in tarjeta.inner_text() and "@caro_3" in tarjeta.inner_text()   # (#19)
        assert p.locator("input[name=codigo_motivo]").count() == 5
        assert p.get_attribute("#observacion", "maxlength") == "300"
        p.check("#motivo-SPAM")
        p.fill("#observacion", "x" * 300)
        assert p.locator("#contador-observacion").inner_text() == "300/300"
        p.click("#enviar")
        p.locator("#mensajes:has-text('Reporte registrado. Gracias por avisar')").wait_for()
        volver = p.locator("#volver-origen")
        assert volver.inner_text() == "← Volver a la publicación" and volver.get_attribute("href") == f"/publicaciones/{pid}"
        # Chat: también con contexto y retorno al chat
        chat = responder(ana, pid, "Hola")
        q = caro.new_page()
        q.goto(f"/chats/{chat}/reportar")
        q.locator("#contexto-reporte:not(.d-none):has-text('@ana_07')").wait_for()
    finally:
        _cerrar_todas(caro)
        caro.close()
        ana.close()


def test_404_conserva_la_barra_de_sesion_y_el_pie(navegador, servidor, usuarios):
    """Hallazgo #28: las páginas de error conservan la barra de sesión; el pie es igual en todas las vistas."""
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    anonimo = navegador.new_context(base_url=servidor, locale="es-PE")
    try:
        p = ana.new_page()
        p.goto("/no-existe")
        assert p.locator("#nav-principal .nav-link", has_text="Mis chats").count() == 1
        assert p.locator("main a.btn", has_text="Ir al inicio").get_attribute("href") == "/feed"
        pie = [t.strip() for t in p.locator("footer a").all_inner_texts()]
        assert pie[:3] == ["Normas de la Comunidad", "Términos de uso y política de privacidad", "Ayuda"]  # v2.4
        q = anonimo.new_page()
        q.goto("/no-existe")
        assert q.locator("main a.btn", has_text="Ir al inicio").get_attribute("href") == "/"
    finally:
        ana.close()
        anonimo.close()


def _chats_sin_leer(contexto) -> int:
    return sum(1 for c in contexto.request.get("/api/chats").json()["items"] if c["no_leidos"])


def _insignia(pagina) -> str:
    """Texto de «N nuevos» en el menú, una vez cargado."""
    esperar_condicion(pagina, "document.getElementById('nav-no-leidos').dataset.cargado === '1'")
    return pagina.locator("#nav-no-leidos").inner_text()


def test_abrir_reportar_no_cambia_el_contador_de_nuevos(navegador, servidor, usuarios):
    """La tarjeta de contexto de Reportar consulta el chat en modo solo lectura: «N nuevos» no cambia."""
    caro = _contexto(navegador, servidor, "caro@unas.edu.pe", viewport={"width": 1280, "height": 900})
    ana = _contexto(navegador, servidor, "ana@unas.edu.pe")
    try:
        _cerrar_todas(caro)
        chat = responder(ana, publicar(caro, "Préstamo de calculadora"), "Hola, ¿sigue disponible?")
        antes = _chats_sin_leer(caro)
        p = caro.new_page()
        p.goto("/feed")
        insignia_antes = _insignia(p)
        assert antes >= 1 and insignia_antes.endswith(("nuevo", "nuevos"))
        p.goto(f"/chats/{chat}/reportar")
        p.locator("#contexto-reporte:not(.d-none):has-text('@ana_07')").wait_for()
        p.goto("/feed")
        assert _insignia(p) == insignia_antes and _chats_sin_leer(caro) == antes
    finally:
        _cerrar_todas(caro)
        caro.close()
        ana.close()
