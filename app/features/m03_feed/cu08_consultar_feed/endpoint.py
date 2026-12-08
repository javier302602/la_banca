"""CU-08 — Consultar el feed «Ahora». Controlador MVC (APIRouter), sin lógica de negocio.

Las actualizaciones automáticas del feed envían `X-Actualizacion-Automatica: 1` y no reinician la
inactividad de la sesión (RF-AUT-25).
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from pymongo.asynchronous.database import AsyncDatabase

from app.shared.clock import get_clock
from app.shared.db.mongo import get_database
from app.shared.db.perfiles import MongoPerfilesPublicosRepository
from app.shared.domain.entities import TipoPublicacion
from app.shared.security.session import SesionActual, get_sesion_actual, get_sesion_opcional
from app.shared.web.plantillas import redirigir, redirigir_a_login, render

from app.features.m02_publicaciones.cu21_reaccionar_publicacion.repository import MongoReaccionesRepository

from .handler import ConsultarFeedHandler
from app.shared.db.social import MongoBloqueos

from .repository import MongoConsultarFeedRepository
from .request import ConsultarFeedRequest, FeedResponse

router = APIRouter(tags=["M03 Feed"])


def get_handler(db: AsyncDatabase = Depends(get_database)) -> ConsultarFeedHandler:
    return ConsultarFeedHandler(publicaciones=MongoConsultarFeedRepository(db), clock=get_clock(),
                                cuentas=MongoPerfilesPublicosRepository(db), bloqueos=MongoBloqueos(db),
                                reacciones=MongoReaccionesRepository(db))


@router.get("/api/feed", response_model=FeedResponse, status_code=200)
async def consultar_feed(
    body: Annotated[ConsultarFeedRequest, Query()],
    sesion: SesionActual = Depends(get_sesion_actual),
    handler: ConsultarFeedHandler = Depends(get_handler),
) -> FeedResponse:
    return await handler.handle(sesion.estudiante_id, body)


@router.get("/", include_in_schema=False)
async def inicio(request: Request, sesion: SesionActual | None = Depends(get_sesion_opcional)):
    """Con sesión, el feed; sin sesión, la portada con lema y llamada a la acción."""
    if sesion is not None:
        return redirigir("/feed")
    return render(request, "portada.html", None)


@router.get("/feed", include_in_schema=False)
async def pagina_feed(request: Request, sesion: SesionActual | None = Depends(get_sesion_opcional)):
    if sesion is None:
        return redirigir_a_login(request)
    return render(request, "m03_feed/feed.html", sesion, tipos=[t.value for t in TipoPublicacion])
