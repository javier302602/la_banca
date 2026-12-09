"""CU-06 — Ver mis publicaciones activas. DTOs Pydantic."""
from datetime import datetime

from pydantic import BaseModel

from app.shared.domain.entities import TipoPublicacion


class MiPublicacionResponse(BaseModel):
    id: str
    tipo: TipoPublicacion
    titulo: str
    descripcion: str = ""       # v2.4: para editarla (CU-29)
    fecha_creacion: datetime
    fecha_expiracion: datetime
    segundos_restantes: int
    estado: str = "ACTIVE"      # v2.4: EN_REVISION mientras un administrador la revisa
    editado: bool = False       # v2.4 (edición breve, ADR-024)
    editable: bool = False      # aún dentro de la ventana de edición


class MisPublicacionesResponse(BaseModel):
    ahora: datetime  # hora del sistema para recalcular el tiempo restante en el cliente (RF-FED-09)
    items: list[MiPublicacionResponse]
