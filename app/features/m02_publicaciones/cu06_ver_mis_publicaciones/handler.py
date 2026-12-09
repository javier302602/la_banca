"""CU-06 — Ver mis publicaciones activas. Caso de uso (handler).

RF: RF-PUB-10, RF-FED-09
Lista las publicaciones vigentes del autor (activas o EN_REVISION, v2.4) (EA-02 al consultar), de la más reciente a la más antigua,
con su tiempo restante calculado con la hora del sistema.
"""
from app.shared.domain.contracts import IClock, IPublicationRepository
from app.shared.domain.entities import VENTANA_EDICION, EstadoPublicacion, Publicacion
from app.shared.domain.reglas import segundos_restantes

from .request import MiPublicacionResponse, MisPublicacionesResponse


def editable(p: Publicacion, ahora) -> bool:
    """v2.4 (edición, V2 en la sección 2.2 del SRS v1.9): edición breve, solo activa y dentro de VENTANA_EDICION desde su creación."""
    return p.estado is EstadoPublicacion.ACTIVE and ahora < p.fecha_creacion + VENTANA_EDICION


class VerMisPublicacionesHandler:
    def __init__(self, publicaciones: IPublicationRepository, clock: IClock) -> None:
        self._publicaciones = publicaciones
        self._clock = clock

    async def handle(self, estudiante_id: str) -> MisPublicacionesResponse:
        ahora = self._clock.ahora()
        propias = await self._publicaciones.listar_activas_por_usuario(estudiante_id, ahora)
        return MisPublicacionesResponse(ahora=ahora, items=[
            MiPublicacionResponse(id=p.id, tipo=p.tipo, titulo=p.titulo, descripcion=p.descripcion,
                                  fecha_creacion=p.fecha_creacion,
                                  fecha_expiracion=p.fecha_expiracion,
                                  segundos_restantes=segundos_restantes(p.fecha_expiracion, ahora),
                                  estado=p.estado.value, editado=p.fecha_edicion is not None,
                                  editable=editable(p, ahora))
            for p in propias if p.vigente(ahora)
        ])
