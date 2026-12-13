"""CU-30 — Bloquear a un usuario (v2.4, ADR-024: capa 3 de la moderación). Caso de uso (handler).

Bloquear a alguien, en los dos sentidos: no se ven sus publicaciones en el feed ni en el detalle, no se
pueden escribir por chat y la videollamada no los empareja. La otra persona no recibe ningún aviso. Se puede
desbloquear desde su perfil o desde «Mi perfil».
"""
from app.shared.domain.contracts import IBloqueoRepository, IClock, IPerfilPublicoRepository
from app.shared.domain.errors import ErrorValidacion, NoEncontrado

from .request import BloqueadoResponse, BloqueadosResponse

MSG_NO_EXISTE = "Ese perfil no existe"
MSG_A_TI_MISMO = "No puedes bloquearte a ti mismo"


class BloquearUsuarioHandler:
    def __init__(self, cuentas: IPerfilPublicoRepository, bloqueos: IBloqueoRepository, clock: IClock) -> None:
        self._cuentas = cuentas    # buscar_activa_por_nickname
        self._bloqueos = bloqueos  # MongoBloqueos
        self._clock = clock

    async def _cuenta(self, estudiante_id: str, nickname: str) -> str:
        e = await self._cuentas.buscar_activa_por_nickname(nickname)
        if e is None:
            raise NoEncontrado(MSG_NO_EXISTE, codigo="perfil_inexistente")
        if e.id == estudiante_id:
            raise ErrorValidacion(MSG_A_TI_MISMO, codigo="bloqueo_propio")
        return e.id

    async def bloquear(self, estudiante_id: str, nickname: str) -> None:
        await self._bloqueos.bloquear(estudiante_id, await self._cuenta(estudiante_id, nickname), self._clock.ahora())

    async def desbloquear(self, estudiante_id: str, nickname: str) -> None:
        await self._bloqueos.desbloquear(estudiante_id, await self._cuenta(estudiante_id, nickname))

    async def listar(self, estudiante_id: str) -> BloqueadosResponse:
        return BloqueadosResponse(items=[BloqueadoResponse(**b) for b in await self._bloqueos.bloqueados_por(estudiante_id)])
