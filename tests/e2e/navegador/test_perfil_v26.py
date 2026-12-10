"""v2.6: /perfil en dos columnas desde 1024 px y cambio de contraseña (CU-31, SC-26)."""
from datetime import datetime, timezone

import pytest

from tests.e2e.navegador.conftest import CLAVE, iniciar_sesion

SECCIONES = ["cuenta", "foto-biografia", "videollamada", "seguridad", "bloqueados"]


def _cuenta(base_navegador, correo, nickname):
    """Cuenta propia del test: cambiarle la contraseña no afecta a las demás pruebas."""
    from app.shared.db.mapeo import estudiante_a_doc
    from app.shared.domain.entities import AceptacionTerminos, EnlaceUnUso, EstadoCuenta, Estudiante
    from app.shared.security.hashing import BcryptPasswordHasher

    db, _ = base_navegador
    ahora = datetime.now(timezone.utc)
    doc = estudiante_a_doc(Estudiante("", correo, BcryptPasswordHasher(costo=4).hash(CLAVE), nickname,
                                      EstadoCuenta.ACTIVA, ahora, AceptacionTerminos("1.0", ahora),
                                      activacion=EnlaceUnUso(None, None, [ahora]), fecha_activacion=ahora))
    db.accounts.replace_one({"email": correo}, doc, upsert=True)
    db.rate_limits.delete_many({"_id": {"$regex": "^cambio_contrasena:"}})


def _visibles(p):
    return [s for s in SECCIONES if p.locator(f"#{s}").is_visible()]


@pytest.mark.parametrize("ancho", [360, 768, 1024, 1280])
def test_diseno_segun_el_ancho(navegador, servidor, usuarios, ancho):
    ctx = navegador.new_context(base_url=servidor, locale="es-PE", viewport={"width": ancho, "height": 900})
    try:
        iniciar_sesion(ctx, "ana@unas.edu.pe")
        p = ctx.new_page()
        p.goto("/perfil")
        p.locator("#vista-avatar[data-iniciales], #vista-avatar img").first.wait_for()
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")   # sin scroll horizontal
        nombre, carrera = p.locator("#nombre").bounding_box(), p.locator("#carrera").bounding_box()
        if ancho < 1024:
            assert p.locator(".menu-perfil").is_hidden()
            assert _visibles(p) == SECCIONES                       # una debajo de otra, como antes
            mismo_renglon = ancho >= 768
        else:
            assert p.locator(".menu-perfil").is_visible() and _visibles(p) == ["cuenta"]
            lateral, contenido = p.locator(".perfil-lateral").bounding_box(), p.locator(".perfil-contenido").bounding_box()
            assert lateral["x"] + lateral["width"] <= contenido["x"]              # dos columnas
            assert p.locator(".contenedor-perfil").bounding_box()["width"] <= 1100
            assert p.locator(".perfil-lateral").evaluate("e => getComputedStyle(e).position") == "sticky"
            p.click("a[data-seccion=videollamada]")
            p.locator("#cuenta").wait_for(state="hidden")       # hashchange llega después del clic
            assert _visibles(p) == ["videollamada"]
            assert p.get_attribute("a[data-seccion=videollamada]", "aria-current") == "true"
            assert p.evaluate("document.activeElement.id") == "titulo-identidad"
            nombre, carrera = p.locator("#nombre").bounding_box(), p.locator("#carrera").bounding_box()
            mismo_renglon = True
        if mismo_renglon:  # nombre y carrera lado a lado cuando caben
            assert abs(nombre["y"] - carrera["y"]) < 2 and nombre["x"] < carrera["x"]
    finally:
        ctx.close()


def test_cambiar_contrasena_cierra_las_otras_sesiones(navegador, servidor, base_navegador, registro_servidor):
    _cuenta(base_navegador, "eva@unas.edu.pe", "eva_26")
    actual, otra = (navegador.new_context(base_url=servidor, locale="es-PE") for _ in range(2))
    try:
        iniciar_sesion(actual, "eva@unas.edu.pe")
        iniciar_sesion(otra, "eva@unas.edu.pe")
        p = actual.new_page()
        p.goto("/perfil#seguridad")
        p.fill("#actual", "equivocada1")
        p.fill("#nueva", "NuevaClave26")
        p.fill("#confirmacion", "NuevaClave26")
        p.click("#form-contrasena button[type=submit]")
        p.locator("#seguridad").get_by_text("La contraseña actual no es correcta").first.wait_for()
        assert p.locator("#actual").get_attribute("aria-invalid") == "true"             # el error queda en el campo
        assert p.input_value("#actual") == ""
        p.fill("#actual", CLAVE)
        p.fill("#nueva", "NuevaClave26")
        p.fill("#confirmacion", "NuevaClave26")
        p.click("#form-contrasena button[type=submit]")
        p.locator("#mensajes-seguridad .alert-success").wait_for()
        assert "Cerramos tus otras sesiones" in p.locator("#mensajes-seguridad").inner_text()
        assert actual.request.get("/api/cuentas/me/perfil").status == 200          # la actual sigue abierta
        assert otra.request.get("/api/cuentas/me/perfil").status == 401            # la otra se cerró
        nueva = actual.request.post("/api/sesiones", data={"correo": "eva@unas.edu.pe", "contrasena": "NuevaClave26"})
        assert nueva.ok
        assert "Cambiaste tu contrase" in registro_servidor.read_text(encoding="utf-8", errors="replace")  # aviso
    finally:
        actual.close()
        otra.close()


def test_cinco_contrasenas_actuales_incorrectas_bloquean_el_cambio(navegador, servidor, base_navegador):
    _cuenta(base_navegador, "fio@unas.edu.pe", "fio_26")
    ctx = navegador.new_context(base_url=servidor, locale="es-PE")
    try:
        iniciar_sesion(ctx, "fio@unas.edu.pe")
        cuerpo = {"actual": "equivocada1", "nueva": "NuevaClave26", "confirmacion": "NuevaClave26"}
        estados = [ctx.request.put("/api/cuentas/me/contrasena", data=cuerpo).status for _ in range(5)]
        assert estados == [422] * 5
        r = ctx.request.put("/api/cuentas/me/contrasena", data={**cuerpo, "actual": CLAVE})
        assert r.status == 429 and "15 min" in r.json()["detail"]
    finally:
        ctx.close()

