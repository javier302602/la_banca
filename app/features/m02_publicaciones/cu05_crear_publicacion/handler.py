"""CU-05 — Crear publicación. Caso de uso (handler).

RF: RF-PUB-01–07, RF-PUB-12–16 · SRS v2.0, cambio 3.1
Duración fija de 24 h (DURACION_PUBLICACION, RN-09): no se elige ni se acepta desde la solicitud.
Máximo de publicaciones activas por autor desde CFG (valor inicial 3, RF-CFG-03), verificado al confirmar
de forma atómica: dos creaciones simultáneas del mismo autor no pueden superar el máximo.

Hasta 3 imágenes con las mismas reglas que las del chat: JPG/PNG/WebP ≤ 5 MB detectados por el contenido,
decodificadas y vueltas a codificar sin EXIF. Se guardan antes de crear la publicación y se borran si la
creación falla (por ejemplo, sin cupo), para no dejar objetos huérfanos.

Video opcional (1): MP4 o WebM detectado por el contenido, tamaño máximo desde .env (PUBLICACION_VIDEO_MAX_MB).
Se guarda tal cual (no se recodifica).

v2.4 (ADR-024): el filtro (CU-28) bloquea antes de guardar lo grave y deja EN_REVISION lo ambiguo; no se
aceptan archivos retirados antes por un administrador (huella SHA-256) ni un aviso igual a otro vigente del
mismo autor. La respuesta avisa si el texto tiene un teléfono o un DNI (N-06).
"""
import hashlib

from app.shared.config.moderacion import REVISAR, Veredicto, datos_sensibles, rechazar_archivos_retirados
from app.shared.domain.contracts import (
    IClock,
    IConfigurationProvider,
    IDuplicadosPublicacionRepository,
    IFiltroModeracion,
    IIdempotenciaStore,
    IMediosBloqueadosRepository,
    ImageStorage,
    IPublicationRepository,
)
from app.shared.domain.entities import (DURACION_PUBLICACION, MAX_IMAGENES_PUBLICACION, ClaveParametro,
                                        EstadoPublicacion, ImagenAdjunta, Publicacion)
from app.shared.domain.errors import Conflicto, ErrorValidacion
from app.shared.domain.reglas import huella, segundos_restantes, validar_imagen, validar_video

PREFIJO_IMAGENES = "publicaciones"
MSG_DEMASIADAS = f"Puedes adjuntar hasta {MAX_IMAGENES_PUBLICACION} imágenes"
MSG_DUPLICADA = "Ya tienes un aviso igual publicado. Edítalo o espera a que venza"


def url_imagen_publicacion(publicacion_id: str, indice: int) -> str:
    return f"/api/publicaciones/{publicacion_id}/imagenes/{indice}"


def codigo_publicacion(referencia: int | None) -> str:
    """Código visible del aviso: «LB-» + número (consigna S18; ADR-018 lo llama referencia del taller)."""
    return f"LB-{referencia:03d}" if referencia else ""


def url_video_publicacion(publicacion_id: str) -> str:
    return f"/api/publicaciones/{publicacion_id}/video"

from .request import CrearPublicacionRequest, CupoResponse, PublicacionResponse


class CrearPublicacionHandler:
    def __init__(self, publicaciones: IPublicationRepository, config: IConfigurationProvider, clock: IClock,
                 imagenes: ImageStorage | None = None, tamano_max_video: int = 15 * 1024 * 1024,
                 filtro: IFiltroModeracion | None = None,
                 medios: IMediosBloqueadosRepository | None = None,
                 duplicados: IDuplicadosPublicacionRepository | None = None,
                 idempotencia: IIdempotenciaStore | None = None) -> None:
        self._publicaciones = publicaciones
        self._medios = medios            # v2.4: huellas de archivos retirados
        self._duplicados = duplicados    # v2.4: anti-duplicados (aviso igual vigente del mismo autor)
        self._idempotencia = idempotencia  # S26: reintentos seguros con Idempotency-Key
        self._filtro = filtro  # Fase 5: filtro automático de palabras ofensivas (CU-28)
        self._tamano_max_video = tamano_max_video
        self._config = config
        self._clock = clock
        self._imagenes = imagenes

    @staticmethod
    def _huella_solicitud(estudiante_id: str, body: CrearPublicacionRequest,
                          imagenes: list[bytes], video: bytes | None) -> str:
        h = hashlib.sha256()
        for pieza in (estudiante_id, body.tipo.value, body.titulo, body.descripcion):
            h.update(pieza.encode("utf-8"))
            h.update(b"\x00")
        for contenido in imagenes:
            h.update(huella(contenido).encode("ascii"))
            h.update(b"\x00")
        if video:
            h.update(huella(video).encode("ascii"))
        return h.hexdigest()

    async def handle(self, estudiante_id: str, nickname: str, body: CrearPublicacionRequest,
                     imagenes: list[bytes] | None = None, video: bytes | None = None) -> PublicacionResponse:
        respuesta, _ = await self.ejecutar(estudiante_id, nickname, body, imagenes, video)
        return respuesta

    async def ejecutar(
        self,
        estudiante_id: str,
        nickname: str,
        body: CrearPublicacionRequest,
        imagenes: list[bytes] | None = None,
        video: bytes | None = None,
        clave_idempotencia: str | None = None,
    ) -> tuple[PublicacionResponse, bool]:
        ahora = self._clock.ahora()
        clave_normalizada: str | None = None
        huella_solicitud: str | None = None
        if clave_idempotencia is not None:
            clave_normalizada = clave_idempotencia.strip()
            if not (1 <= len(clave_normalizada) <= 128):
                raise ErrorValidacion("La cabecera Idempotency-Key debe tener entre 1 y 128 caracteres",
                                      codigo="idempotencia_invalida", campo="Idempotency-Key")
            huella_solicitud = self._huella_solicitud(estudiante_id, body, imagenes or [], video)
            if self._idempotencia is not None:
                previo = await self._idempotencia.obtener(estudiante_id, clave_normalizada, ahora)
                if previo is not None:
                    if previo.huella_solicitud != huella_solicitud:
                        raise Conflicto("La clave Idempotency-Key ya fue utilizada con datos distintos",
                                        codigo="idempotencia_conflicto")
                    return PublicacionResponse.model_validate(previo.respuesta), True

        veredicto = self._filtro.verificar(body.titulo, body.descripcion) if self._filtro else Veredicto()
        maximo = self._config.entero(ClaveParametro.MAX_PUBLICACIONES_ACTIVAS)
        formatos = self._validar_imagenes(imagenes or [])
        mime_video = self._validar_video(video)
        await rechazar_archivos_retirados(self._medios, [*(imagenes or []), video], "imagenes")
        if self._duplicados is not None and await self._duplicados.existe(estudiante_id, body.titulo, body.descripcion, ahora):
            raise Conflicto(MSG_DUPLICADA, codigo="publicacion_duplicada")
        if (formatos or mime_video) and await self._publicaciones.contar_activas_por_usuario(estudiante_id, ahora) >= maximo:
            raise self._sin_cupo(maximo)  # antes de guardar archivos que no se usarían
        adjuntas = await self._guardar(imagenes or [], formatos)
        try:
            adjunto_video = await self._guardar_video(video, mime_video)
        except Exception:
            await self._borrar(adjuntas)
            raise
        archivos = adjuntas + ([adjunto_video] if adjunto_video else [])
        publicacion = Publicacion(
            id="", autor_id=estudiante_id, nickname_autor=nickname, tipo=body.tipo, titulo=body.titulo,
            descripcion=body.descripcion, fecha_creacion=ahora,
            fecha_expiracion=ahora + DURACION_PUBLICACION,  # RF-PUB-05 / RF-PUB-07
            imagenes=adjuntas, video=adjunto_video,
            estado=EstadoPublicacion.EN_REVISION if veredicto.nivel == REVISAR else EstadoPublicacion.ACTIVE,
        )
        try:
            publicacion_id = await self._publicaciones.crear_si_hay_cupo(publicacion, maximo, ahora)
        except Exception:
            await self._borrar(archivos)
            raise
        if publicacion_id is None:
            await self._borrar(archivos)
            raise self._sin_cupo(maximo)
        publicacion.id = publicacion_id
        if self._filtro is not None:
            await self._filtro.revisar_publicacion(publicacion, veredicto)  # capa 2: reporte automático
        respuesta = PublicacionResponse(
            id=publicacion.id, tipo=publicacion.tipo, titulo=publicacion.titulo,
            descripcion=publicacion.descripcion, nickname_autor=nickname, fecha_creacion=ahora,
            fecha_expiracion=publicacion.fecha_expiracion,
            segundos_restantes=segundos_restantes(publicacion.fecha_expiracion, ahora),
            codigo=codigo_publicacion(publicacion.referencia),
            imagenes=[url_imagen_publicacion(publicacion.id, i) for i in range(len(adjuntas))],
            video=url_video_publicacion(publicacion.id) if adjunto_video else None,
            estado=publicacion.estado.value, avisos=datos_sensibles(body.titulo, body.descripcion),
        )
        if self._idempotencia is not None and clave_normalizada is not None and huella_solicitud is not None:
            await self._idempotencia.guardar(
                estudiante_id, clave_normalizada, huella_solicitud, respuesta.model_dump(mode="json"), ahora
            )
        return respuesta, False

    @staticmethod
    def _sin_cupo(maximo: int) -> Conflicto:
        return Conflicto(f"Ya tienes {maximo} publicaciones activas. Cierra una o espera a que expire",  # RF-PUB-06
                         codigo="limite_publicaciones")

    @staticmethod
    def _validar_imagenes(imagenes: list[bytes]) -> list[str]:
        if len(imagenes) > MAX_IMAGENES_PUBLICACION:
            raise ErrorValidacion(MSG_DEMASIADAS, codigo="demasiadas_imagenes", campo="imagenes")
        formatos = []
        for contenido in imagenes:
            try:
                formatos.append(validar_imagen(contenido))
            except ValueError as e:
                raise ErrorValidacion(str(e), codigo="imagen_invalida", campo="imagenes") from None
        return formatos

    def _validar_video(self, video: bytes | None) -> str | None:
        if video is None:
            return None
        try:
            return validar_video(video, self._tamano_max_video)
        except ValueError as e:
            raise ErrorValidacion(str(e), codigo="video_invalido", campo="video") from None

    async def _guardar_video(self, video: bytes | None, mime: str | None) -> ImagenAdjunta | None:
        if video is None:
            return None
        referencia = await self._imagenes.guardar_procesado(video, mime, PREFIJO_IMAGENES)  # sin recodificar
        return ImagenAdjunta(referencia, mime, len(video), self._imagenes.bucket, huella(video))

    async def _guardar(self, imagenes: list[bytes], formatos: list[str]) -> list[ImagenAdjunta]:
        adjuntas: list[ImagenAdjunta] = []
        try:
            for contenido, mime in zip(imagenes, formatos):
                referencia = await self._imagenes.guardar(contenido, mime, PREFIJO_IMAGENES)
                adjuntas.append(ImagenAdjunta(referencia, mime, len(contenido), self._imagenes.bucket, huella(contenido)))
        except ErrorValidacion as e:
            await self._borrar(adjuntas)
            raise ErrorValidacion(e.mensaje, codigo="imagen_invalida", campo="imagenes") from None
        except Exception:
            await self._borrar(adjuntas)
            raise
        return adjuntas

    async def _borrar(self, adjuntas: list[ImagenAdjunta]) -> None:
        for a in adjuntas:
            await self._imagenes.eliminar(a.referencia)

    async def cupo(self, estudiante_id: str) -> CupoResponse:
        activas = await self._publicaciones.contar_activas_por_usuario(estudiante_id, self._clock.ahora())
        return CupoResponse(activas=activas, maximo=self._config.entero(ClaveParametro.MAX_PUBLICACIONES_ACTIVAS))
