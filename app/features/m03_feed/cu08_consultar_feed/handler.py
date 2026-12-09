"""CU-08 — Consultar el feed «Ahora». Caso de uso (handler).

RF: RF-FED-01–04, RF-FED-06–09, RF-FED-11–13, RF-FED-15–19
EA-02 (Expirar publicación; RF-PUB-09, RF-FED-02) se evalúa en la consulta: solo entran publicaciones con
estado ACTIVE y fecha_expiracion > ahora. Las vencidas no se borran: quedan ocultas y Mongo las elimina con
el índice TTL a los 30 días. Filtro opcional por tipo (RN-44), orden por creación descendente
(RF-FED-03) y bloques de 20 con cursor (RF-FED-19). Las propias se marcan «Tu publicación» (RF-FED-07).
"""
from app.features.m02_publicaciones.cu05_crear_publicacion.handler import url_imagen_publicacion, url_video_publicacion
from app.features.m02_publicaciones.cu21_reaccionar_publicacion.request import ReaccionesResponse
from app.shared.domain.contracts import IAccountRepository, IClock, IPublicationRepository, IReactionRepository
from app.shared.domain.entities import TAMANO_BLOQUE_FEED
from app.shared.domain.perfiles import apariencias
from app.shared.domain.reglas import segundos_restantes

from .request import ConsultarFeedRequest, FeedItemResponse, FeedResponse

MSG_VACIO = "No hay publicaciones activas en este momento"               # RF-FED-06
MSG_VACIO_TIPO = "No hay publicaciones de este tipo en este momento"     # RF-FED-15
MSG_VACIO_BUSQUEDA = "No hay publicaciones que coincidan con tu búsqueda"  # v2.4 (PA-34)
LARGO_EXTRACTO = 140


def extracto(texto: str) -> str:
    texto = " ".join(texto.split())
    return texto if len(texto) <= LARGO_EXTRACTO else texto[:LARGO_EXTRACTO - 1].rstrip() + "…"


class ConsultarFeedHandler:
    def __init__(self, publicaciones: IPublicationRepository, clock: IClock,
                 cuentas: IAccountRepository | None = None, reacciones: IReactionRepository | None = None,
                 bloqueos=None) -> None:
        self._publicaciones = publicaciones
        self._bloqueos = bloqueos  # v2.4 (CU-30)
        self._reacciones = reacciones
        self._clock = clock
        self._cuentas = cuentas

    async def handle(self, estudiante_id: str, body: ConsultarFeedRequest) -> FeedResponse:
        ahora = self._clock.ahora()
        excluir = sorted(await self._bloqueos.relacionados(estudiante_id)) if self._bloqueos else []
        bloque, siguiente = await self._publicaciones.listar_feed(ahora, body.tipo, body.cursor, TAMANO_BLOQUE_FEED,
                                                                  excluir=excluir, q=body.q)
        bloque = [p for p in bloque if p.activa(ahora)]
        caras = await apariencias(self._cuentas, {p.autor_id: p.nickname_autor for p in bloque})
        reacciones = await self._reacciones.resumen([p.id for p in bloque], estudiante_id) if self._reacciones else {}
        items = [
            FeedItemResponse(id=p.id, tipo=p.tipo, titulo=p.titulo, nickname_autor=p.nickname_autor,
                             apariencia_autor=caras[p.autor_id],
                             fecha_creacion=p.fecha_creacion, fecha_expiracion=p.fecha_expiracion,
                             segundos_restantes=segundos_restantes(p.fecha_expiracion, ahora),
                             es_propia=p.autor_id == estudiante_id, num_imagenes=len(p.imagenes),
                             miniatura=url_imagen_publicacion(p.id, 0) if p.imagenes else None,
                             extracto=extracto(p.descripcion),
                             video=url_video_publicacion(p.id) if p.video else None,
                             reacciones=ReaccionesResponse.desde(reacciones.get(p.id)),
                             editado=p.fecha_edicion is not None)
            for p in bloque
        ]
        vacio = None
        if not items and body.cursor is None:
            vacio = MSG_VACIO_BUSQUEDA if body.q else MSG_VACIO_TIPO if body.tipo else MSG_VACIO
        return FeedResponse(ahora=ahora, items=items, siguiente_cursor=siguiente, mensaje_vacio=vacio)
