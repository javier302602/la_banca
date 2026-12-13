"""CU-29 — Editar publicación (V2 en la sección 2.2 del SRS v1.9; v2.4, ADR-024; respeta RF-PUB-11: no extiende ni reactiva). Caso de uso (handler).

Edición breve: solo el autor, solo una publicación ACTIVA y solo dentro de VENTANA_EDICION (15 min) desde que
se creó; así nadie cambia el aviso después de que otras personas ya respondieron. Se cambian título y
descripción (no el tipo ni los archivos). El texto nuevo pasa otra vez por el filtro (CU-28): lo grave no se
guarda y lo ambiguo deja la publicación EN_REVISION. La publicación queda marcada «Editado».
"""
from app.shared.config.moderacion import REVISAR, Veredicto, datos_sensibles
from app.shared.domain.contracts import IClock, IEdicionPublicacionRepository, IFiltroModeracion
from app.shared.domain.entities import VENTANA_EDICION, EstadoPublicacion
from app.shared.domain.errors import Conflicto, NoEncontrado

from .request import EditarPublicacionRequest, PublicacionEditadaResponse

MSG_NO_EXISTE = "La publicación no existe"
MSG_FUERA_DE_PLAZO = (f"Solo puedes editar una publicación activa durante los primeros "
                      f"{int(VENTANA_EDICION.total_seconds() // 60)} minutos")


class EditarPublicacionHandler:
    def __init__(self, publicaciones: IEdicionPublicacionRepository, clock: IClock,
                 filtro: IFiltroModeracion | None = None) -> None:
        self._publicaciones = publicaciones  # buscar_por_id, editar
        self._clock = clock
        self._filtro = filtro

    async def handle(self, estudiante_id: str, publicacion_id: str,
                     body: EditarPublicacionRequest) -> PublicacionEditadaResponse:
        ahora = self._clock.ahora()
        p = await self._publicaciones.buscar_por_id(publicacion_id)
        if p is None or p.autor_id != estudiante_id:
            raise NoEncontrado(MSG_NO_EXISTE, codigo="publicacion_inexistente")
        if not p.activa(ahora) or ahora >= p.fecha_creacion + VENTANA_EDICION:
            raise Conflicto(MSG_FUERA_DE_PLAZO, codigo="edicion_fuera_de_plazo")
        veredicto = self._filtro.verificar(body.titulo, body.descripcion) if self._filtro else Veredicto()
        estado = EstadoPublicacion.EN_REVISION if veredicto.nivel == REVISAR else EstadoPublicacion.ACTIVE
        if not await self._publicaciones.editar(p.id, estudiante_id, body.titulo, body.descripcion, estado, ahora):
            raise Conflicto(MSG_FUERA_DE_PLAZO, codigo="edicion_fuera_de_plazo")  # cambió mientras tanto
        p.titulo, p.descripcion, p.estado, p.fecha_edicion = body.titulo, body.descripcion, estado, ahora
        if self._filtro is not None:
            await self._filtro.revisar_publicacion(p, veredicto)
        return PublicacionEditadaResponse(id=p.id, titulo=p.titulo, descripcion=p.descripcion, estado=estado.value,
                                          fecha_edicion=ahora, avisos=datos_sensibles(p.titulo, p.descripcion))
