"""CU-31 — Cambiar la contraseña. Controlador MVC (APIRouter), sin lógica de negocio."""
from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.shared.clock import get_clock
from app.shared.db.mongo import get_database
from app.shared.email.sender import get_email_sender
from app.shared.security.hashing import BcryptPasswordHasher
from app.shared.security.session import SesionActual, get_sesion_actual

from .handler import CambiarContrasenaHandler
from .repository import MongoCambiarContrasenaRepository, MongoIntentosCambio
from .request import CambiarContrasenaRequest, MensajeResponse

router = APIRouter(tags=["M01 Acceso"])


def get_handler(db: AsyncDatabase = Depends(get_database)) -> CambiarContrasenaHandler:
    return CambiarContrasenaHandler(cuentas=MongoCambiarContrasenaRepository(db), intentos=MongoIntentosCambio(db),
                                    hasher=BcryptPasswordHasher(), correo=get_email_sender(), clock=get_clock())


@router.put("/api/cuentas/me/contrasena", response_model=MensajeResponse, status_code=200)
async def cambiar_contrasena(
    body: CambiarContrasenaRequest,
    sesion: SesionActual = Depends(get_sesion_actual),
    handler: CambiarContrasenaHandler = Depends(get_handler),
) -> MensajeResponse:
    return await handler.handle(sesion.estudiante_id, sesion.sesion_id, body)
