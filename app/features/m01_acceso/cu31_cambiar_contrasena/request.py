"""CU-31 — Cambiar la contraseña. DTOs Pydantic."""
from pydantic import BaseModel, Field, ValidationInfo, field_validator

from app.shared.domain.reglas import validar_confirmacion, validar_contrasena


class CambiarContrasenaRequest(BaseModel):
    actual: str = Field(..., min_length=1, max_length=256)
    nueva: str = Field(..., max_length=256)
    confirmacion: str = Field(..., max_length=256)

    @field_validator("nueva")
    @classmethod
    def _nueva(cls, v: str) -> str:
        return validar_contrasena(v)  # RN-30: 8 a 64 caracteres, una letra y un dígito

    @field_validator("confirmacion")
    @classmethod
    def _confirmacion(cls, v: str, info: ValidationInfo) -> str:
        if "nueva" in info.data:
            validar_confirmacion(info.data["nueva"], v)
        return v


class MensajeResponse(BaseModel):
    mensaje: str
