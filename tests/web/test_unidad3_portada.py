"""Unidad III · Sesión 17 (ADR-017): portada y acceso a Ahora.

Hallazgos de docs/unidad3/sesion_17/01_diagnostico_gui.docx: F-01 titular, F-02 un solo acceso a la cuenta,
F-03/F-06 ejemplos informativos que no se abren, F-04 etiquetas de texto sin íconos, F-05 las dos reglas de 24 h.
"""
import re

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.main import app
from app.shared.security.session import get_sesion_opcional


@pytest.fixture
def portada():
    def sin_sesion(request: Request):
        return None

    app.dependency_overrides[get_sesion_opcional] = sin_sesion
    respuesta = TestClient(app, follow_redirects=False).get("/")
    app.dependency_overrides.clear()
    assert respuesta.status_code == 200
    return respuesta.text


def _bloque(html: str, inicio: str, fin: str) -> str:
    return html[html.index(inicio):html.index(fin, html.index(inicio))]


def test_f01_titular_entre_clases(portada):
    assert re.search(r'<h1[^>]*id="lema"[^>]*>Entre clases también hay planes</h1>', portada)
    assert "1 hora" not in portada


def test_f02_accion_principal_y_secundaria_sin_duplicar_en_la_cabecera(portada):
    assert re.search(r'class="btn btn-primary btn-lg" href="/login" id="accion-principal">Iniciar sesión para ver Ahora</a>', portada)
    assert re.search(r'class="btn btn-outline-secondary btn-lg" href="/registro" id="accion-secundaria">Crear cuenta</a>', portada)
    cabecera = _bloque(portada, "<nav", "</nav>")
    assert 'href="/login"' not in cabecera and 'href="/registro"' not in cabecera  # sin accesos repetidos
    assert portada.count('href="/login"') == 1 and portada.count('href="/registro"') == 1


def test_f03_f04_f06_ejemplos_informativos_con_el_mismo_formato(portada):
    ejemplos = _bloque(portada, 'class="ejemplos-portada"', "</section>")
    items = re.findall(r'<li class="ejemplo-portada">\s*<span class="etiqueta-ejemplo">(\w+)</span>\s*<span>([^<]+)</span>', ejemplos)
    assert items == [("Actividad", "Organiza un repaso entre clases."), ("Necesito", "Pide una calculadora para el examen."),
                     ("Ofrezco", "Presta un libro de cálculo.")]
    assert "<a " not in ejemplos and "<button" not in ejemplos   # no se pueden abrir
    assert 'class="bi' not in ejemplos                            # sin íconos (el balón de F-04)
    assert "Inicia sesión para ver las publicaciones en Ahora." in ejemplos


def test_f05_las_dos_reglas_de_24_horas_juntas(portada):
    reglas = _bloque(portada, 'class="reglas-portada"', "</section>")
    assert '<li id="regla-publicacion">La publicación dura 24 horas desde su creación.</li>' in reglas
    assert '<li id="regla-chat">El chat expira tras 24 horas sin mensajes.</li>' in reglas
    assert "Todo dura 24 horas" not in portada


def test_ahora_sin_sesion_lleva_a_iniciar_sesion():
    """RF-AUT-08 / RNF-SEG-01: el listado real se consulta con sesión."""
    def sin_sesion(request: Request):
        return None

    app.dependency_overrides[get_sesion_opcional] = sin_sesion
    try:
        r = TestClient(app, follow_redirects=False).get("/feed")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 303 and r.headers["location"] == "/login"


def test_backend_cumple_las_dos_reglas_de_la_portada():
    """La portada promete lo que hace el sistema: 24 h fijas para la publicación (RF-PUB-05) y 24 h desde el último
    mensaje para el chat (RN-20). Las pruebas de CU-05 y CU-11 lo comprueban con el reloj; aquí, las constantes."""
    from datetime import timedelta

    from app.shared.domain.entities import DURACION_PUBLICACION, INACTIVIDAD_CHAT
    assert DURACION_PUBLICACION == timedelta(hours=24) and INACTIVIDAD_CHAT == timedelta(hours=24)
