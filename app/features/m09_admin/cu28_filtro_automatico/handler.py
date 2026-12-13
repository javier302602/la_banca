"""CU-28 — Filtro automático. Moderación en 3 capas (v2.4, ADR-024). Caso de uso (servicio).

Lo usan crear y editar publicación (CU-05, CU-29), responder (CU-10), enviar mensaje (CU-11) y el chat de la
videollamada (CU-23). Nickname y perfil (CU-01, CU-04, CU-19) se validan en sus DTO con la misma lista.
- Capa 1, `verificar` ANTES de guardar: insultos graves, odio, amenazas o enlaces maliciosos → 422 con la norma
  infringida; no se guarda nada.
- Capa 2, `revisar_*` DESPUÉS de guardar: términos ambiguos → reporte automático PENDIENTE con copia del texto y
  de las imágenes y el video (retención), y aviso a los administradores. La publicación ya se guardó EN_REVISION
  (no sale en el feed); un mensaje de chat se entrega y queda reportado.
- Capa 3 (bloqueo entre usuarios) está en CU-30.
Si el reporte automático falla, el envío del usuario no se ve afectado.
"""
import logging
from datetime import timedelta

from app.shared.config.moderacion import BLOQUEAR, REVISAR, Veredicto, clasificar, mensaje_bloqueo
from app.shared.domain.contracts import (
    IClock,
    IConfigurationProvider,
    IEmailSender,
    IFiltroReportesRepository,
    ImageStorage,
)
from app.shared.domain.entities import ClaveParametro, Mensaje, Publicacion
from app.shared.domain.errors import ErrorValidacion
from app.shared.notificaciones import avisar_a_admins

log = logging.getLogger("la_banca.cu28")


def verificar(*textos: str | None, campo: str | None = None) -> Veredicto:
    """Capa 1: lanza ErrorValidacion (422) si hay que bloquear; si no, devuelve el veredicto."""
    veredicto = clasificar(*textos)
    if veredicto.nivel == BLOQUEAR:
        extra = {"campo": campo} if campo else {}
        raise ErrorValidacion(mensaje_bloqueo(veredicto), codigo="contenido_bloqueado", norma=veredicto.norma, **extra)
    return veredicto


class FiltroAutomatico:
    def __init__(self, reportes: IFiltroReportesRepository, config: IConfigurationProvider, clock: IClock,
                 correo: IEmailSender | None = None, imagenes: ImageStorage | None = None) -> None:
        self._reportes = reportes
        self._config = config
        self._clock = clock
        self._correo = correo
        self._imagenes = imagenes

    @staticmethod
    def verificar(*textos: str | None, campo: str | None = None) -> Veredicto:
        return verificar(*textos, campo=campo)

    async def revisar_publicacion(self, p: Publicacion, veredicto: Veredicto | None = None) -> list[str]:
        veredicto = veredicto or clasificar(p.titulo, p.descripcion)
        if veredicto.nivel != REVISAR:
            return []
        archivos = [i.referencia for i in p.imagenes] + ([p.video.referencia] if p.video else [])
        copias = await self._retener(archivos)
        datos = {"publicationId": p.id, "type": p.tipo.value, "title": p.titulo, "description": p.descripcion,
                 "authorNickname": p.nickname_autor, "createdAt": p.fecha_creacion, "expiresAt": p.fecha_expiracion,
                 "imageKeys": copias}
        await self._reportar("PUBLICATION", p.id, p.autor_id, veredicto.motivos, datos, [], copias)
        return veredicto.motivos

    async def revisar_mensaje(self, chat_id: str, m: Mensaje, veredicto: Veredicto | None = None) -> list[str]:
        veredicto = veredicto or clasificar(m.texto)
        if veredicto.nivel != REVISAR:
            return []
        copias = await self._retener([m.imagen.referencia] if m.imagen else [])
        copia = {"messageId": m.id, "senderId": m.emisor_id, "senderNickname": m.nickname_emisor, "text": m.texto,
                 "imageKey": copias[0] if copias else None, "sticker": None, "document": None, "sentAt": m.fecha_envio}
        await self._reportar("CHAT", chat_id, m.emisor_id, veredicto.motivos, None, [copia], copias)
        return veredicto.motivos

    async def _retener(self, referencias: list[str]) -> list[str]:
        """Copia los archivos al área de retención: la evidencia sobrevive aunque el original se borre."""
        copias = []
        if self._imagenes is None:
            return copias
        for referencia in referencias:
            try:
                copias.append(await self._imagenes.copiar_a_retencion(referencia))
            except Exception:
                log.exception("No se pudo retener un archivo del contenido marcado")
        return copias

    async def _reportar(self, tipo, objeto_id, ofensor_id, palabras, publicacion, mensajes, copias) -> None:
        try:
            ahora = self._clock.ahora()
            dias = self._config.entero(ClaveParametro.DIAS_RETENCION_REPORTES)
            await self._reportes.crear_reporte_automatico(tipo, objeto_id, ofensor_id, palabras, publicacion, mensajes,
                                                          ahora, ahora + timedelta(days=dias), copias)
            await avisar_a_admins(self._correo, f"El filtro automático marcó un contenido ({tipo.lower()}) "
                                                f"por: {', '.join(palabras)}.")
        except Exception:  # el filtro nunca impide publicar o enviar
            log.exception("No se pudo crear el reporte automático")
