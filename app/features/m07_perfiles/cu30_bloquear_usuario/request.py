"""CU-30 — Bloquear a un usuario. DTOs Pydantic."""
from datetime import datetime

from pydantic import BaseModel


class BloqueadoResponse(BaseModel):
    nickname: str
    fecha: datetime


class BloqueadosResponse(BaseModel):
    items: list[BloqueadoResponse]
