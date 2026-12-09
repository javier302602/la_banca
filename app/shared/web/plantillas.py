"""Plantillas Jinja2 compartidas por las vistas de los slices (MVC).

Jinja2Templates activa el autoescape para .html: todo texto de usuario se muestra literal (RNF-SEG-05).
"""
from pathlib import Path

from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.shared.security.session import SesionActual
from app.shared.version import VERSION
from app.shared.web.i18n import ZONA_HORARIA, contexto_plantillas, t, traducir_api

DIRECTORIO = Path(__file__).resolve().parents[3] / "web" / "templates"
# i18n: todas las plantillas toman sus textos del catálogo (web/i18n/<idioma>.json); `idioma`, `catalogo_js` e
# `idiomas` salen del idioma de la solicitud (S22, ADR-023)
plantillas = Jinja2Templates(directory=DIRECTORIO, context_processors=[contexto_plantillas])
plantillas.env.globals.update(t=t, traducir_api=traducir_api, zona_horaria=ZONA_HORARIA, version=VERSION)


def render(request: Request, nombre: str, sesion: SesionActual | None = None, **contexto):
    return plantillas.TemplateResponse(request, nombre, {"sesion": sesion, **contexto},
                                       headers={"Cache-Control": "no-store"})


def redirigir_a_login(request: Request) -> RedirectResponse:
    """Sin sesión válida: al inicio de sesión, con el aviso de inactividad si corresponde (RF-AUT-23)."""
    motivo = getattr(request.state, "motivo_sin_sesion", None)
    destino = "/login?motivo=inactividad" if motivo == "sesion_expirada" else "/login"
    return RedirectResponse(destino, status_code=303)


def redirigir(destino: str) -> RedirectResponse:
    return RedirectResponse(destino, status_code=303)
