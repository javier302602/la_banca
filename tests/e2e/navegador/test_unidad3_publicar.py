"""Unidad III · Sesión 18 (ADR-018): Publicar y Mis publicaciones en el navegador.

Estados de docs/unidad3/sesion_18/02_matriz_estados_gui.csv y mensajes exactos de 03_mensajes_y_prevencion.csv.
Usa la cuenta «dani» y cierra antes y después sus publicaciones activas, para no depender del cupo de otras pruebas.
"""
import re

import pytest

from tests.e2e.navegador.conftest import iniciar_sesion

MSG_TIPO = "Selecciona un tipo de publicación."
MSG_TITULO = "El campo «Título» debe tener entre 1 y 80 caracteres."
MSG_DESCRIPCION = "El campo «Descripción» debe tener entre 1 y 500 caracteres."
MSG_FALLO = "No se pudo publicar. Tus datos se conservaron. Selecciona Reintentar publicación."
MSG_CUPO = "Ya tienes 3 publicaciones activas. Cierra una o espera a que expire"


def _cerrar_todas(contexto):
    for p in contexto.request.get("/api/publicaciones/mias").json()["items"]:
        contexto.request.post(f"/api/publicaciones/{p['id']}/cerrar")


def _publicar_api(contexto, titulo):
    r = contexto.request.post("/api/publicaciones", data={"tipo": "OFREZCO", "titulo": titulo, "descripcion": "x"})
    assert r.ok, r.text()


def _error(pagina, campo):
    return pagina.locator(f"[data-error-de='{campo}']").inner_text().strip()


@pytest.fixture
def dani(navegador, servidor, usuarios):
    contexto = navegador.new_context(base_url=servidor, locale="es-PE")
    iniciar_sesion(contexto, "dani@unas.edu.pe")
    _cerrar_todas(contexto)
    yield contexto
    _cerrar_todas(contexto)
    contexto.close()


def test_formulario_validacion_y_conservacion(dani):
    p = dani.new_page()
    p.goto("/publicaciones/nueva")
    p.locator("#cupo:has-text('Publicaciones activas: 0 de 3')").wait_for()
    assert p.locator("#aviso-vigencia").inner_text() == "Tu publicación estará activa durante 24 horas."
    assert p.locator("input[name=tipo]:checked").count() == 0                    # sin preselección
    assert p.locator("[name*=durac], [name*=vigencia]").count() == 0             # sin control de duración
    assert p.locator("#contador-titulo").inner_text() == "0/80"
    p.fill("#titulo", "Repaso de derivadas")
    assert p.locator("#contador-titulo").inner_text() == "19/80"

    # Enviar sin nada: los tres mensajes exactos junto a su campo y foco en el primero (tipo)
    p.fill("#titulo", "")
    p.click("#boton-publicar")
    assert (_error(p, "tipo"), _error(p, "titulo"), _error(p, "descripcion")) == (MSG_TIPO, MSG_TITULO, MSG_DESCRIPCION)
    assert p.evaluate("document.activeElement.name") == "tipo"

    # Falta solo el tipo: se conservan título y descripción
    p.fill("#titulo", "Repaso de derivadas")
    p.fill("#descripcion", "Biblioteca, 25 min. Revisaremos dos ejercicios antes de clase.")
    p.click("#boton-publicar")
    assert _error(p, "tipo") == MSG_TIPO and p.locator("[data-error-de='titulo']").count() == 0
    assert p.input_value("#titulo") == "Repaso de derivadas" and "25 min" in p.input_value("#descripcion")
    assert p.locator("#contador-descripcion").inner_text() == "62/500"


def test_enviando_fallo_reintento_y_exito(dani):
    p = dani.new_page()
    p.goto("/publicaciones/nueva")
    p.locator("#cupo:has-text('0 de 3')").wait_for()
    p.check("#tipo-ACTIVIDAD")
    p.fill("#titulo", "Repaso de derivadas")
    p.fill("#descripcion", "Biblioteca, 25 min.")

    # Fallo técnico: mensaje exacto, botón «Reintentar publicación» y datos conservados
    p.route("**/api/publicaciones", lambda ruta: ruta.fulfill(status=500, body="{}")
            if ruta.request.method == "POST" else ruta.continue_())
    p.click("#boton-publicar")
    aviso = p.locator("#aviso-envio")
    aviso.locator("text=" + MSG_FALLO).wait_for()
    assert p.input_value("#titulo") == "Repaso de derivadas" and p.is_checked("#tipo-ACTIVIDAD")
    p.unroute("**/api/publicaciones")

    # Enviando: «Publicando tu aviso…» y el doble clic no envía dos veces
    pendientes, envios = [], []
    p.route("**/api/publicaciones", lambda ruta: (envios.append(1), pendientes.append(ruta))
            if ruta.request.method == "POST" else ruta.continue_())
    aviso.get_by_role("button", name="Reintentar publicación").click()
    p.locator("#estado-envio:has-text('Publicando tu aviso…')").wait_for()
    assert p.locator("#boton-publicar").is_disabled()
    p.locator("#boton-publicar").dispatch_event("click")    # activación repetida: se ignora
    p.wait_for_timeout(300)
    assert len(envios) == 1
    pendientes[0].continue_()
    p.unroute("**/api/publicaciones")

    # Éxito: «Aviso publicado», código LB-n y el aviso en Mis publicaciones y en Ahora
    p.locator("#confirmacion:not([hidden])").wait_for()
    assert p.locator("#titulo-confirmacion").inner_text() == "Aviso publicado"
    assert re.fullmatch(r"LB-\d{3,}", p.locator("#codigo-publicacion").inner_text())
    p.click("#ver-mias")
    p.locator("#lista li", has_text="Repaso de derivadas").wait_for()
    p.goto("/feed")
    p.locator(".tarjeta-publicacion", has_text="Repaso de derivadas").wait_for()


def test_cupo_lleno_antes_y_desde_otra_pestana(dani):
    p = dani.new_page()
    for i in range(2):
        _publicar_api(dani, f"Aviso {i}")
    p.goto("/publicaciones/nueva")
    p.locator("#cupo:has-text('2 de 3')").wait_for()
    p.check("#tipo-NECESITO")
    p.fill("#titulo", "Busco calculadora")
    p.fill("#descripcion", "Para el examen")
    _publicar_api(dani, "Aviso desde otra pestaña")      # el cupo se llena después de abrir el formulario
    p.click("#boton-publicar")
    aviso = p.locator("#aviso-envio")
    aviso.locator(f"text={MSG_CUPO}").wait_for()
    assert aviso.get_by_role("link", name="Ir a Mis publicaciones").get_attribute("href") == "/publicaciones/mias"
    assert p.input_value("#titulo") == "Busco calculadora"          # datos conservados
    # Al volver a abrir Publicar ya se avisa antes de escribir
    p.goto("/publicaciones/nueva")
    p.locator("#aviso-cupo").get_by_role("link", name="Ir a Mis publicaciones").wait_for()
    assert MSG_CUPO in p.locator("#aviso-cupo").inner_text()


def test_cancelar_con_borrador_advierte(dani):
    p = dani.new_page()
    p.goto("/publicaciones/nueva")
    p.click("#cancelar")                                   # sin borrador: sale directo
    p.wait_for_url("**/feed")
    p.goto("/publicaciones/nueva")
    p.fill("#titulo", "Borrador")
    p.click("#cancelar")
    dialogo = p.locator("#dialogo-descartar")
    dialogo.wait_for()
    dialogo.get_by_role("button", name="Seguir editando").click()
    assert p.url.endswith("/publicaciones/nueva") and p.input_value("#titulo") == "Borrador"
    p.click("#cancelar")
    dialogo.get_by_role("button", name="Descartar y salir").click()
    p.wait_for_url("**/feed")
    assert dani.request.get("/api/publicaciones/mias").json()["items"] == []   # no se creó nada


def test_mis_publicaciones_y_cerrar_con_confirmacion(dani):
    _publicar_api(dani, "Apuntes limpios de Cálculo I")
    p = dani.new_page()
    p.goto("/publicaciones/mias")
    fila = p.locator("#lista li", has_text="Apuntes limpios de Cálculo I")
    fila.wait_for()
    assert "Ofrezco" in fila.inner_text() and re.search(r"\d+ h|\d+ min", fila.inner_text())
    boton = fila.get_by_role("button", name="Cerrar publicación")
    assert "Cerrar sesión" not in boton.inner_text()
    boton.click()
    dialogo = p.locator("#dialogo-cerrar-publicacion")
    texto = dialogo.locator("#texto-cerrar-publicacion").inner_text()
    assert "«Apuntes limpios de Cálculo I»" in texto and "no se puede reactivar" in texto
    dialogo.get_by_role("button", name="Cancelar").click()
    assert fila.is_visible()
    boton.click()
    dialogo.get_by_role("button", name="Cerrar publicación").click()
    p.locator("#mensajes[role=status]:has-text('Se cerró «Apuntes limpios de Cálculo I».')").wait_for()
    fila.wait_for(state="detached")
