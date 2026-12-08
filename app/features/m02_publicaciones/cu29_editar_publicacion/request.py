"""CU-29 — Editar publicación. DTOs Pydantic (mismas reglas de título y descripción que CU-05, RN-08)."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.features.m02_publicaciones.cu05_crear_publicacion.request import (MSG_DESCRIPCION, MSG_TITULO,
                                                                            _texto_entre)
from app.shared.domain.entities import LONGITUD_DESCRIPCION, LONGITUD_TITULO


class EditarPublicacionRequest(BaseModel):
    titulo: str = Field(default="", max_length=1000, validate_default=True)
    descripcion: str = Field(default="", max_length=5000, validate_default=True)

    @field_validator("titulo")
    @classmethod
    def _titulo(cls, v: str) -> str:
        return _texto_entre(v, LONGITUD_TITULO, MSG_TITULO)

    @field_validator("descripcion")
    @classmethod
    def _descripcion(cls, v: str) -> str:
        return _texto_entre(v, LONGITUD_DESCRIPCION, MSG_DESCRIPCION)


class PublicacionEditadaResponse(BaseModel):
    id: str
    titulo: str
    descripcion: str
    estado: str
    editado: bool = True
    fecha_edicion: datetime
    avisos: list[str] = []
