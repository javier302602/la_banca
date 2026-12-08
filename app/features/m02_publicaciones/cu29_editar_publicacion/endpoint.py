"""CU-29 — Editar publicación. Controlador (APIRouter), sin lógica de negocio."""
from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.features.m09_admin.cu28_filtro_automatico.handler import FiltroAutomatico
from app.features.m09_admin.cu28_filtro_automatico.repository import MongoFiltroRepository
from app.shared.clock import get_clock
from app.shared.config.provider import get_config
from app.shared.db.mongo import get_database
from app.shared.email.sender import get_email_sender
from app.shared.security.session import SesionActual, get_sesion_actual
from app.shared.storage.image_storage import get_image_storage

from .handler import EditarPublicacionHandler
from .repository import MongoEditarPublicacionRepository
from .request import EditarPublicacionRequest, PublicacionEditadaResponse

router = APIRouter(tags=["M02 Publicaciones"])


def get_handler(db: AsyncDatabase = Depends(get_database)) -> EditarPublicacionHandler:
    return EditarPublicacionHandler(
        MongoEditarPublicacionRepository(db), get_clock(),
        FiltroAutomatico(MongoFiltroRepository(db), get_config(), get_clock(), get_email_sender(), get_image_storage()))


@router.patch("/api/publicaciones/{publicacion_id}", response_model=PublicacionEditadaResponse, status_code=200)
async def editar_publicacion(publicacion_id: str, body: EditarPublicacionRequest,
                             sesion: SesionActual = Depends(get_sesion_actual),
                             handler: EditarPublicacionHandler = Depends(get_handler)) -> PublicacionEditadaResponse:
    return await handler.handle(sesion.estudiante_id, publicacion_id, body)
