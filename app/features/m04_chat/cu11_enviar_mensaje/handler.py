"""CU-11 — Enviar mensaje en un chat. Caso de uso (handler).

RF: RF-CHT-08–12, RF-CHT-15, RF-CHT-20, RF-CHT-22, RF-CHT-25, RF-CHT-26
Solo los participantes de un chat vigente pueden enviar. Cada mensaje reinicia el conteo de
inactividad: nueva expiración = hora del mensaje + 24 h (RF-CHT-12). El chat se verifica de forma
atómica al registrar el mensaje, por si expira entre la lectura y la escritura.
v2.4 (ADR-024): filtro en 3 capas (CU-28), sin mensajes entre personas bloqueadas (CU-30), sin archivos
retirados y sin repetir el mismo texto más de 2 veces en 1 minuto (anti-spam, contado en Mongo).
"""
from datetime import timedelta

from app.shared.config.moderacion import rechazar_archivos_retirados
from app.shared.clock import hora_hhmm
from app.shared.domain.contracts import IChatRepository, IClock, ImageStorage
from app.shared.domain.audios import validar_audio
from app.shared.domain.documentos import validar_documento
from app.shared.domain.entities import INACTIVIDAD_CHAT, DocumentoAdjunto, ImagenAdjunta, Mensaje
from app.shared.domain.errors import Conflicto, ErrorValidacion, NoDisponible, NoEncontrado, Prohibido
from app.shared.domain.reglas import huella

from .request import DocumentoResponse, MensajeEntrante, MensajeResponse

PREFIJO_DOCUMENTOS = "documentos"

MSG_EXPIRADO = "Este chat expiró"  # RF-CHT-25
MSG_BLOQUEO = "No puedes escribir a esta persona"
MSG_REPETIDO = "Ya enviaste ese mensaje. Espera un momento antes de repetirlo"
REPETICIONES_MAX, VENTANA_REPETICION = 2, timedelta(minutes=1)


def url_imagen(chat_id: str, mensaje_id: str) -> str:
    return f"/api/chats/{chat_id}/mensajes/{mensaje_id}/imagen"


def url_documento(chat_id: str, mensaje_id: str) -> str:
    return f"/api/chats/{chat_id}/mensajes/{mensaje_id}/documento"


def url_sticker(sticker: str) -> str:
    return f"/static/stickers/{sticker}.svg"


def documento_response(chat_id: str, mensaje_id: str, d: DocumentoAdjunto | None) -> DocumentoResponse | None:
    if d is None:
        return None
    return DocumentoResponse(nombre=d.nombre, tipo=d.tipo, tamano_bytes=d.tamano_bytes,
                             url=url_documento(chat_id, mensaje_id))


class EnviarMensajeHandler:
    def __init__(self, chats: IChatRepository, imagenes: ImageStorage, clock: IClock,
                 tamano_max_audio: int = 20 * 1024 * 1024, filtro=None, bloqueos=None, medios=None,
                 contadores=None) -> None:
        self._chats = chats
        self._bloqueos, self._medios, self._contadores = bloqueos, medios, contadores  # v2.4
        self._filtro = filtro  # Fase 5: filtro automático de palabras ofensivas (CU-28)
        self._tamano_max_audio = tamano_max_audio
        self._imagenes = imagenes
        self._clock = clock

    async def handle(self, estudiante_id: str, nickname: str, chat_id: str, body: MensajeEntrante) -> MensajeResponse:
        ahora = self._clock.ahora()
        chat = await self._chats.buscar_por_id(chat_id)
        if chat is None or estudiante_id not in chat.participantes:
            raise NoEncontrado("El chat no existe", codigo="chat_inexistente")  # RNF-SEG-04
        if not chat.activo(ahora):
            raise NoDisponible(MSG_EXPIRADO, codigo="chat_expirado")  # RF-CHT-15
        veredicto = self._filtro.verificar(body.texto, campo="texto") if self._filtro and body.texto else None
        otro = next((p for p in chat.participantes if p != estudiante_id), None)
        if self._bloqueos is not None and otro and await self._bloqueos.hay_bloqueo(estudiante_id, otro):
            raise Prohibido(MSG_BLOQUEO, codigo="usuario_bloqueado")
        if (self._contadores is not None and body.texto and await self._contadores.veces(
                f"msg:{estudiante_id}:{chat.id}:{body.texto.lower()}", VENTANA_REPETICION, ahora) > REPETICIONES_MAX):
            raise Conflicto(MSG_REPETIDO, codigo="mensaje_repetido")
        await rechazar_archivos_retirados(self._medios, [body.imagen, body.documento], "imagen")

        imagen = documento = None
        if body.documento is not None:
            campo = "audio" if body.es_audio else "documento"
            try:
                validado = (validar_audio(body.documento, body.documento_nombre, self._tamano_max_audio)
                            if body.es_audio else validar_documento(body.documento, body.documento_nombre))
            except ValueError as e:
                raise ErrorValidacion(str(e), codigo=f"{campo}_invalido", campo=campo) from None
            referencia = await self._imagenes.guardar_procesado(body.documento, validado.mime_type, PREFIJO_DOCUMENTOS)
            documento = DocumentoAdjunto(referencia, validado.mime_type, len(body.documento), validado.nombre,
                                         validado.tipo, self._imagenes.bucket, huella(body.documento))
        if body.imagen is not None:
            referencia = await self._imagenes.guardar(body.imagen, body.imagen_mime)
            imagen = ImagenAdjunta(referencia, body.imagen_mime, len(body.imagen), self._imagenes.bucket,
                                   huella(body.imagen))
        mensaje = Mensaje(id="", chat_id=chat.id, emisor_id=estudiante_id, nickname_emisor=nickname,
                          fecha_envio=ahora, texto=body.texto, imagen=imagen, sticker=body.sticker, documento=documento)
        expiracion = ahora + INACTIVIDAD_CHAT
        try:
            mensaje_id = await self._chats.agregar_mensaje(mensaje, expiracion)
        except Exception:
            await self._borrar(mensaje)
            raise
        if mensaje_id is None:
            await self._borrar(mensaje)
            raise NoDisponible(MSG_EXPIRADO, codigo="chat_expirado")
        if veredicto is not None:
            mensaje.id = mensaje_id
            await self._filtro.revisar_mensaje(chat.id, mensaje, veredicto)  # capa 2: se entrega y queda reportado
        return MensajeResponse(id=mensaje_id, es_propio=True, nickname_emisor=nickname, texto=body.texto,
                               imagen_url=url_imagen(chat.id, mensaje_id) if imagen else None,
                               sticker=body.sticker, sticker_url=url_sticker(body.sticker) if body.sticker else None,
                               documento=documento_response(chat.id, mensaje_id, documento),
                               fecha_envio=ahora, hora=hora_hhmm(ahora), fecha_expiracion_chat=expiracion)

    async def _borrar(self, mensaje: Mensaje) -> None:
        for referencia in mensaje.archivos:
            await self._imagenes.eliminar(referencia)
