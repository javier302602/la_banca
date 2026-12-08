"""CU-30 — Bloquear a un usuario. Controlador (APIRouter), sin lógica de negocio."""
from fastapi import APIRouter, Depends, Response
from pymongo.asynchronous.database import AsyncDatabase

from app.shared.db.perfiles import MongoPerfilesPublicosRepository
from app.shared.clock import get_clock
from app.shared.db.mongo import get_database
from app.shared.db.social import MongoBloqueos
from app.shared.security.session import SesionActual, get_sesion_actual

from .handler import BloquearUsuarioHandler
from .request import BloqueadosResponse

router = APIRouter(tags=["M07 Perfiles"])


def get_handler(db: AsyncDatabase = Depends(get_database)) -> BloquearUsuarioHandler:
    return BloquearUsuarioHandler(MongoPerfilesPublicosRepository(db), MongoBloqueos(db), get_clock())


@router.get("/api/bloqueos", response_model=BloqueadosResponse, status_code=200)
async def listar_bloqueos(sesion: SesionActual = Depends(get_sesion_actual),
                          handler: BloquearUsuarioHandler = Depends(get_handler)) -> BloqueadosResponse:
    return await handler.listar(sesion.estudiante_id)


@router.put("/api/bloqueos/{nickname}", status_code=204)
async def bloquear(nickname: str, sesion: SesionActual = Depends(get_sesion_actual),
                   handler: BloquearUsuarioHandler = Depends(get_handler)) -> Response:
    await handler.bloquear(sesion.estudiante_id, nickname)
    return Response(status_code=204)


@router.delete("/api/bloqueos/{nickname}", status_code=204)
async def desbloquear(nickname: str, sesion: SesionActual = Depends(get_sesion_actual),
                      handler: BloquearUsuarioHandler = Depends(get_handler)) -> Response:
    await handler.desbloquear(sesion.estudiante_id, nickname)
    return Response(status_code=204)
