"""CU-05 — Crear publicación. DTOs Pydantic.

Los DTOs de respuesta nunca exponen el correo institucional, solo el nickname.
Cualquier campo extra (p. ej. una duración) se ignora sin error (RF-PUB-16).
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared.domain.entities import LONGITUD_DESCRIPCION, LONGITUD_TITULO, TipoPublicacion
from app.shared.domain.reglas import normalizar_texto

# Mensaje del tipo: docs/unidad3/sesion_18/03_mensajes_y_prevencion.csv (ADR-018). Largos: RN-08 con el formato
# de mensaje de la S22 («El campo «Título» debe tener…», ADR-023), que nombra el campo.
MSG_TIPO = "Selecciona un tipo de publicación."
MSG_TITULO = f"El campo «Título» debe tener entre {LONGITUD_TITULO[0]} y {LONGITUD_TITULO[1]} caracteres."
MSG_DESCRIPCION = (f"El campo «Descripción» debe tener entre {LONGITUD_DESCRIPCION[0]} y {LONGITUD_DESCRIPCION[1]} "
                   "caracteres.")


def _texto_entre(valor: str, limites: tuple[int, int], mensaje: str) -> str:
    texto = normalizar_texto(valor)
    if not limites[0] <= len(texto) <= limites[1]:
        raise ValueError(mensaje)
    return texto


class CrearPublicacionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tipo: TipoPublicacion = Field(default=None, validate_default=True)  # obligatorio, sin preselección (RF-PUB-02)
    titulo: str = Field(default="", max_length=1000, validate_default=True)
    descripcion: str = Field(default="", max_length=5000, validate_default=True)

    @field_validator("tipo", mode="before")
    @classmethod
    def _tipo(cls, v):
        if v not in {t.value for t in TipoPublicacion} and not isinstance(v, TipoPublicacion):
            raise ValueError(MSG_TIPO)
        return v

    @field_validator("titulo")
    @classmethod
    def _titulo(cls, v: str) -> str:
        return _texto_entre(v, LONGITUD_TITULO, MSG_TITULO)  # RF-PUB-03

    @field_validator("descripcion")
    @classmethod
    def _descripcion(cls, v: str) -> str:
        return _texto_entre(v, LONGITUD_DESCRIPCION, MSG_DESCRIPCION)  # RF-PUB-04


class PublicacionResponse(BaseModel):
    id: str
    tipo: TipoPublicacion
    titulo: str
    descripcion: str
    nickname_autor: str
    fecha_creacion: datetime
    fecha_expiracion: datetime
    segundos_restantes: int
    codigo: str = ""          # referencia visible del aviso, p. ej. «LB-018» (consigna S18)
    imagenes: list[str] = []  # URLs de la galería (SRS v2.0, cambio 3.1)
    video: str | None = None
    estado: str = "ACTIVE"    # v2.4: EN_REVISION si el filtro la puso en cuarentena (no sale en el feed)
    avisos: list[str] = []    # v2.4 (N-06): datos personales detectados («teléfono», «DNI»); solo avisa


class CupoResponse(BaseModel):
    """RF-PUB-13: «Publicaciones activas: N de M»."""

    activas: int
    maximo: int
