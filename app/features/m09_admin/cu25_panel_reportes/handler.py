"""CU-25 — Panel de reportes. Caso de uso (handler).

Muestra a los administradores TODOS los reportes juntos, más recientes primero: publicaciones y chats (de una
persona o del filtro automático) y videollamadas (quién reportó, a quién, motivo y fecha; sin video). El número
de pendientes alimenta el aviso del menú.
"""
from app.shared.domain.contracts import IAdminRepository, ImageStorage
from app.shared.domain.entities import EstadoReporte, ReporteAdmin
from app.shared.domain.errors import NoEncontrado
from app.shared.storage.image_storage import mime_de_referencia

from .request import PanelResponse, PendientesResponse, PerfilBreve, ReporteAdminResponse

LIMITE = 200


def url_imagen_retenida(r: ReporteAdmin, indice: int) -> str:
    return f"/api/admin/reportes/{r.origen}/{r.id}/imagenes/{indice}"


def respuesta(r: ReporteAdmin, perfiles: dict[str, dict]) -> ReporteAdminResponse:
    def perfil(i: str | None) -> PerfilBreve | None:
        return PerfilBreve(id=i, **perfiles[i]) if i and i in perfiles else None

    return ReporteAdminResponse(
        origen=r.origen, id=r.id, tipo=r.tipo, motivo=r.motivo, detalle=r.detalle, fecha=r.fecha, estado=r.estado.value,
        automatico=r.automatico, reportante=perfil(r.reportante_id), reportado=perfil(r.reportado_id),
        objeto_id=r.objeto_id, contenido=r.contenido,
        imagenes=[url_imagen_retenida(r, i) for i in range(len(r.imagenes))],
        archivos={clave: url_imagen_retenida(r, i) for i, clave in enumerate(r.imagenes)}, acciones=r.acciones)


class PanelReportesHandler:
    def __init__(self, admin: IAdminRepository, imagenes: ImageStorage | None = None, clock=None) -> None:
        self._admin = admin
        self._imagenes = imagenes
        self._clock = clock  # v2.4: con reloj se audita cada consulta de contenido reportado

    async def _auditar(self, admin_id: str | None, detalle: str, reporte_id: str | None = None) -> None:
        if admin_id and self._clock is not None and hasattr(self._admin, "registrar_consulta"):
            await self._admin.registrar_consulta(admin_id, detalle, self._clock.ahora(), reporte_id)

    async def listar(self, estado: EstadoReporte | None, admin_id: str | None = None) -> PanelResponse:
        reportes = await self._admin.listar_reportes(estado, LIMITE)
        await self._auditar(admin_id, f"Panel de reportes ({estado.value if estado else 'todos'}, {len(reportes)})")
        perfiles = await self._admin.perfiles({i for r in reportes for i in (r.reportante_id, r.reportado_id) if i})
        return PanelResponse(pendientes=await self._admin.contar_pendientes(),
                             reportes=[respuesta(r, perfiles) for r in reportes])

    async def pendientes(self) -> PendientesResponse:
        return PendientesResponse(pendientes=await self._admin.contar_pendientes())

    async def imagen(self, origen: str, reporte_id: str, indice: int, admin_id: str | None = None) -> tuple[bytes, str]:
        """Imagen o archivo retenido al reportar (el original pudo borrarse al expirar el chat)."""
        r = await self._admin.buscar_reporte(origen, reporte_id)
        await self._auditar(admin_id, f"Archivo {indice + 1} del reporte", reporte_id)
        clave = r.imagenes[indice] if r and 0 <= indice < len(r.imagenes) else None
        contenido = await self._imagenes.leer(clave) if clave else None
        if contenido is None:
            raise NoEncontrado("La imagen no existe", codigo="imagen_inexistente")
        return contenido, mime_de_referencia(clave)
