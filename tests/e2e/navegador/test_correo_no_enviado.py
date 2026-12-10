"""v2.5: si el servidor de correo falla en el registro, la API responde 503 y el formulario lo dice; la página no se
rompe. La recuperación responde siempre igual (RN-47, v2.6): ver tests/features/m01_acceso/cu18_recuperar_contrasena."""
import json

MENSAJE = "No se pudo enviar el correo, intenta de nuevo"


def _fallo(ruta):
    ruta.fulfill(status=503, content_type="application/json",
                 body=json.dumps({"detail": MENSAJE, "codigo": "correo_no_enviado"}))


def test_registro_muestra_que_no_se_pudo_enviar_el_correo(pagina):
    pagina.route("**/api/cuentas", _fallo)
    pagina.goto("/registro")
    pagina.fill("#correo", "ana.nueva@unas.edu.pe")
    pagina.fill("#nickname", "ana_nueva")
    pagina.fill("#contrasena", "clave1234")
    pagina.fill("#confirmacion", "clave1234")
    pagina.check("#acepta_terminos")
    pagina.locator("#form-registro button[type=submit]").click()
    pagina.get_by_text(MENSAJE).first.wait_for()
    assert pagina.locator("#form-registro").is_visible()   # se puede reintentar sin recargar

