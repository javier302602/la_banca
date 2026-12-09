"""CU-08 — Consultar el feed «Ahora». DTOs Pydantic.

Los DTOs de respuesta nunca exponen el correo institucional, solo el nickname (RF-FED-04).
"""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.shared.domain.entities import TAMANO_BLOQUE_FEED, TipoPublicacion
from app.features.m02_publicaciones.cu21_reaccionar_publicacion.request import ReaccionesResponse
from app.shared.domain.perfiles import Apariencia


class ConsultarFeedRequest(BaseModel):
    tipo: TipoPublicacion | None = None  # None = «Todos» (RF-FED-18)
    cursor: str | None = Field(default=None, max_length=256)
    q: str | None = Field(default=None, max_length=60)  # v2.4 (PA-34): busca en título y descripción

    @field_validator("q")
    @classmethod
    def _q(cls, valor: str | None) -> str | None:
        valor = " ".join((valor or "").split())
        return valor if len(valor) >= 2 else None  # 0–1 letra: sin búsqueda


class FeedItemResponse(BaseModel):
    id: str
    tipo: TipoPublicacion
    titulo: str
    nickname_autor: str
    apariencia_autor: Apariencia  # foto, avatar o iniciales (SRS v2.0, cambio 2.4)
    fecha_creacion: datetime
    fecha_expiracion: datetime
    segundos_restantes: int
    es_propia: bool  # «Tu publicación» (RF-FED-07); sin Responder ni Reportar (RF-FED-12)
    num_imagenes: int = 0          # SRS v2.0, cambio 3.1
    miniatura: str | None = None   # primera imagen de la galería
    extracto: str = ""             # inicio de la descripción para la tarjeta
    video: str | None = None       # URL del video, si tiene
    reacciones: ReaccionesResponse = ReaccionesResponse()
    editado: bool = False          # v2.4 (edición breve, ADR-024): «Editado»


class FeedResponse(BaseModel):
    ahora: datetime
    items: list[FeedItemResponse]
    siguiente_cursor: str | None = None
    tamano_bloque: int = TAMANO_BLOQUE_FEED
    mensaje_vacio: str | None = None
