"""Selector de idioma de la cabecera (S22, ADR-023): es-PE / en-US.

- El middleware `idioma_de_la_solicitud` lee la cookie en cada solicitud y fija el idioma para `t()`.
- `POST /idioma` guarda la elección en la cookie (1 año) y vuelve a la misma página. Funciona sin JavaScript.
"""
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Form, Request, Response
from fastapi.responses import RedirectResponse

from app.shared.config.provider import variable
from app.shared.web.i18n import COOKIE_IDIOMA, fijar_idioma, validar_idioma

router = APIRouter()
UN_ANO = 365 * 24 * 3600


async def idioma_de_la_solicitud(request: Request, siguiente: Callable[[Request], Awaitable[Response]]) -> Response:
    fijar_idioma(request.cookies.get(COOKIE_IDIOMA))
    return await siguiente(request)


def destino_seguro(volver: str) -> str:
    """Solo rutas del mismo sitio («/feed?tipo=…»): evita una redirección abierta («//otro.sitio», «https://…»)."""
    if not volver.startswith("/") or volver.startswith(("//", "/\\")):
        return "/"
    return volver


@router.post("/idioma", include_in_schema=False)
async def cambiar_idioma(idioma: str = Form(""), volver: str = Form("/")) -> RedirectResponse:
    respuesta = RedirectResponse(destino_seguro(volver), status_code=303)
    respuesta.set_cookie(COOKIE_IDIOMA, validar_idioma(idioma), max_age=UN_ANO, httponly=True, samesite="lax",
                         path="/", secure=variable("COOKIE_SECURE", "true") != "false")
    return respuesta
