"""Entidades del dominio alineadas con el MER (3FN) del Entregable 2 — 10 entidades.

ESTUDIANTE, INTENTO_ACCESO, SESION, PUBLICACION, CHAT, MENSAJE, MOTIVO_REPORTE, REPORTE,
CONTENIDO_REPORTADO y PARAMETRO_SISTEMA. Los valores de los Enum coinciden con los CHECK IN
del diccionario de datos (Tablas 6.1–6.8). Constantes fijas: sección 3.3 del SRS v1.9.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

from app.shared.domain.perfiles import FotoPerfil

# --- Constantes fijas (SRS §3.3) ----------------------------------------------
DURACION_PUBLICACION = timedelta(hours=24)            # RN-09
VENTANA_EDICION = timedelta(minutes=15)  # v2.4 (RF-PUB-11): edición breve de la publicación propia
UMBRAL_CUARENTENA = 3  # v2.4: reportes de usuarios distintos que ponen una publicación EN_REVISION
# Una publicación vencida no se borra: solo se oculta (filtro por expiresAt). Mongo la elimina con un índice
# TTL 30 días después de vencer; sus archivos se retiran un día antes (job EA-03) para no dejar huérfanos.
RETENCION_PUBLICACION = timedelta(days=30)
RETENCION_ARCHIVOS_PUBLICACION = RETENCION_PUBLICACION - timedelta(days=1)
VIGENCIA_UBICACION = timedelta(minutes=2)  # una ubicación en vivo sin actualizarse se borra sola (TTL)
# Videollamada (Fase 4): la cola y las señales viven en Mongo (varios workers); todo vence solo
VIGENCIA_EN_COLA = timedelta(seconds=30)      # quien deja de renovar su lugar (se cayó) sale de la cola
VIGENCIA_SENAL = timedelta(seconds=60)        # una señal no entregada se descarta
VIGENCIA_SALA = timedelta(days=30)            # la sala (quién habló con quién) se guarda para los reportes
INACTIVIDAD_CHAT = timedelta(hours=24)                # RN-20
VIGENCIA_CODIGO_ACTIVACION = timedelta(minutes=10)    # código de 6 dígitos enviado al correo
MAX_INTENTOS_CODIGO = 5                               # intentos para escribir el código antes de pedir otro
PLAZO_CUENTA_NO_ACTIVADA = timedelta(hours=72)        # RN-43
MAX_ENLACES_24H = 5                                   # RN-42 (activación) / RN-50 (recuperación)
VENTANA_ENLACES = timedelta(hours=24)                 # ventana móvil de RN-42 / RN-50
VIGENCIA_ENLACE_RECUPERACION = timedelta(minutes=30)  # RN-46
INTENTOS_FALLIDOS_BLOQUEO = 5                         # RN-39
VENTANA_INTENTOS_FALLIDOS = timedelta(minutes=15)     # RN-39
DURACION_BLOQUEO_LOGIN = timedelta(minutes=15)        # RN-39 / EA-06
TAMANO_BLOQUE_FEED = 20                               # RN-29
RETENCION_SESIONES = timedelta(days=30)               # Entregable 2 §7.3: se conservan los últimos 30 días

LONGITUD_NICKNAME = (3, 20)
PATRON_NICKNAME = r"^[A-Za-z0-9_]+$"
LONGITUD_CONTRASENA = (8, 64)
LONGITUD_TITULO = (1, 80)
LONGITUD_DESCRIPCION = (1, 500)
LONGITUD_MENSAJE = 500
LONGITUD_OBSERVACION = 300
FORMATOS_IMAGEN = ("image/jpeg", "image/png", "image/webp")
TAMANO_MAX_IMAGEN = 5 * 1024 * 1024  # 5 242 880 bytes
MAX_IMAGENES_PUBLICACION = 3        # SRS v2.0, cambio 3.1
STICKERS = tuple(f"sticker-{n:02d}" for n in range(1, 21))  # SRS v2.0, cambio 4.3: paquete propio de 20


# --- Enumeraciones (valores = CHECK IN del Entregable 2) --------------------
class EstadoCuenta(str, Enum):
    PENDIENTE_ACTIVACION = "PENDIENTE_ACTIVACION"
    ACTIVA = "ACTIVA"


class EstadoSesion(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"


class TipoPublicacion(str, Enum):
    NECESITO = "NECESITO"
    OFREZCO = "OFREZCO"
    ACTIVIDAD = "ACTIVIDAD"


class EstadoPublicacion(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"
    REMOVED = "REMOVED"   # Fase 5: eliminada por un administrador (se oculta; el TTL la borra a los 30 días)
    EN_REVISION = "EN_REVISION"  # v2.4 (ADR-024): cuarentena por términos ambiguos o ≥ 3 reportes; no sale en el feed


ESTADOS_VIGENTES = (EstadoPublicacion.ACTIVE, EstadoPublicacion.EN_REVISION)


class EstadoReporte(str, Enum):
    """Fase 5: los reportes sin estado (anteriores al panel) se tratan como PENDIENTE."""
    PENDIENTE = "PENDIENTE"
    RESUELTO = "RESUELTO"
    DESCARTADO = "DESCARTADO"


class AccionAdmin(str, Enum):
    ELIMINAR_CONTENIDO = "ELIMINAR_CONTENIDO"
    ADVERTIR = "ADVERTIR"
    SUSPENDER = "SUSPENDER"
    BANEAR = "BANEAR"
    DESCARTAR = "DESCARTAR"


class TipoReaccion(str, Enum):
    """Reacciones a una publicación (una por estudiante; el emoji se pinta en el frontend)."""
    ME_GUSTA = "ME_GUSTA"
    ME_ENCANTA = "ME_ENCANTA"
    ME_DIVIERTE = "ME_DIVIERTE"
    ME_ASOMBRA = "ME_ASOMBRA"
    ME_ENTRISTECE = "ME_ENTRISTECE"


class MotivoReporteVideollamada(str, Enum):
    OBSCENO = "OBSCENO"      # contenido obsceno
    INSULTOS = "INSULTOS"
    SPAM = "SPAM"
    OTRO = "OTRO"


class EstadoChat(str, Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class TipoObjetoReportado(str, Enum):
    PUBLICATION = "PUBLICATION"
    CHAT = "CHAT"


class CodigoMotivo(str, Enum):
    """Los 5 motivos predefinidos (DD-05). Catálogo maestro: MOTIVOS_REPORTE."""

    INAPPROPRIATE = "INAPPROPRIATE"
    HARASSMENT = "HARASSMENT"
    SPAM = "SPAM"
    FRAUD = "FRAUD"
    OTHER = "OTHER"


class PropositoEnlace(str, Enum):
    ACTIVACION = "ACTIVACION"
    RECUPERACION = "RECUPERACION"


class TipoDatoParametro(str, Enum):
    STRING = "STRING"
    INT = "INT"
    ARRAY = "ARRAY"


class ClaveParametro(str, Enum):
    DOMINIO_INSTITUCIONAL = "DOMINIO_INSTITUCIONAL"                      # RF-CFG-01
    MAX_PUBLICACIONES_ACTIVAS = "CFG_MAX_PUBLICACIONES_ACTIVAS"          # RF-CFG-03
    ANTICIPACION_AVISO_CHAT_MIN = "CFG_ANTICIPACION_AVISO_CHAT_MIN"      # RF-CFG-05
    DIAS_RETENCION_REPORTES = "CFG_DIAS_RETENCION_REPORTES"              # RF-CFG-06
    HORAS_INACTIVIDAD_SESION = "CFG_HORAS_INACTIVIDAD_SESION"            # RF-CFG-07


# --- Objetos de valor embebidos ---------------------------------------------
@dataclass
class EnlaceUnUso:
    """Subdocumento activation / passwordReset de ESTUDIANTE. Solo se guarda el hash SHA-256.

    `envios_en` guarda los instantes de envío para aplicar la ventana móvil de 24 h (RN-42/RN-50);
    `envios` (sentCount del Entregable 2) es la cantidad de envíos dentro de esa ventana.
    """

    token_hash: str | None = None
    expira_en: datetime | None = None
    envios_en: list[datetime] = field(default_factory=list)
    intentos: int = 0  # solo activación: intentos fallidos con el código vigente

    def envios_en_ventana(self, ahora: datetime) -> int:
        return sum(1 for t in self.envios_en if t > ahora - VENTANA_ENLACES)

    @property
    def envios(self) -> int:
        return len(self.envios_en)


@dataclass
class AceptacionTerminos:
    """RF-AUT-17: versión y fecha/hora de aceptación de términos y política."""

    version: str
    fecha: datetime


@dataclass
class ImagenAdjunta:
    """Subdocumento imageAttachment de MENSAJE (metadatos del objeto en ImageStorage)."""

    referencia: str    # objectKey en el bucket
    mime_type: str     # FORMATOS_IMAGEN
    tamano_bytes: int  # 1 .. TAMANO_MAX_IMAGEN
    bucket: str | None = None  # storageBucket (Entregable 2 §5.3)
    sha256: str | None = None  # v2.4: huella del archivo subido; si se sanciona, no se puede volver a subir


# --- Entidades (10) -----------------------------------------------------------
@dataclass
class Estudiante:
    """1. ESTUDIANTE — colección accounts (Tabla 6.1)."""

    id: str
    correo_institucional: str  # interno (RN-04): nunca se expone en DTOs de respuesta
    password_hash: str
    nickname: str
    estado: EstadoCuenta
    fecha_registro: datetime
    aceptacion: AceptacionTerminos | None = None
    activacion: EnlaceUnUso = field(default_factory=EnlaceUnUso)
    recuperacion: EnlaceUnUso = field(default_factory=EnlaceUnUso)
    fecha_activacion: datetime | None = None
    # Perfil (SRS v2.0, cambio 2.1): lo que ven los demás junto al nickname; nunca el correo
    biografia: str = ""
    avatar: str | None = None       # avatar-NN elegido; no se guarda ningún grupo ni género
    foto: FotoPerfil | None = None
    # Fase 4: datos reales para la videollamada (no anónima). No se muestran en el perfil público.
    nombre: str = ""
    carrera: str = ""
    # Fase 5: moderación. Una cuenta suspendida o baneada no puede iniciar sesión ni usar sus sesiones.
    suspendido_hasta: datetime | None = None
    baneado: bool = False
    aviso_pendiente: str | None = None   # advertencia de un admin; se muestra hasta que la persona la lee
    sancion_norma: str | None = None     # v2.4: norma de la suspensión o el baneo (N-01…), para apelar

    def bloqueada(self, ahora: datetime) -> bool:
        return self.baneado or (self.suspendido_hasta is not None and ahora < self.suspendido_hasta)

    @property
    def fecha_ingreso(self) -> datetime:
        return self.fecha_activacion or self.fecha_registro

    def pendiente_vencida(self, ahora: datetime) -> bool:
        """EA-07 evaluado al consultar: cuenta pendiente con más de 72 h ya no existe (RN-43)."""
        return (self.estado is EstadoCuenta.PENDIENTE_ACTIVACION
                and ahora >= self.fecha_registro + PLAZO_CUENTA_NO_ACTIVADA)


@dataclass
class IntentoAcceso:
    """2. INTENTO_ACCESO — colección login_attempts (Tabla 6.2). Por correo, exista o no la cuenta (PA-27).

    `fallos` guarda los instantes de los fallos consecutivos que siguen dentro de la ventana móvil de
    15 min (como máximo 5): conteo_fallidos = len(fallos), primer_fallo = fallos[0] (RN-39).
    """

    correo_ingresado: str
    conteo_fallidos: int  # 1..5
    primer_fallo: datetime
    ultimo_fallo: datetime
    bloqueado_hasta: datetime | None = None  # 5.º fallo + 15 min (RN-39)
    id: str | None = None
    fallos: list[datetime] = field(default_factory=list)

    def registrar_fallo(self, ahora: datetime) -> None:
        """Ventana móvil (RF-AUT-19): descarta los fallos con más de 15 min y agrega el actual."""
        recientes = [t for t in self.fallos if t > ahora - VENTANA_INTENTOS_FALLIDOS]
        self.fallos = (recientes + [ahora])[-INTENTOS_FALLIDOS_BLOQUEO:]
        self.conteo_fallidos = len(self.fallos)
        self.primer_fallo = self.fallos[0]
        self.ultimo_fallo = ahora
        if self.conteo_fallidos >= INTENTOS_FALLIDOS_BLOQUEO:
            self.bloqueado_hasta = ahora + DURACION_BLOQUEO_LOGIN


@dataclass
class Sesion:
    """3. SESION — colección sessions (Tabla 6.3)."""

    id: str
    estudiante_id: str
    token_hash: str
    fecha_inicio: datetime
    ultima_interaccion: datetime
    fecha_expiracion: datetime  # ultima_interaccion + CFG_HORAS_INACTIVIDAD_SESION (EA-01)
    estado: EstadoSesion = EstadoSesion.ACTIVE
    fecha_cierre: datetime | None = None


@dataclass
class Publicacion:
    """4. PUBLICACION — colección publications (Tabla 6.4)."""

    id: str
    autor_id: str
    nickname_autor: str  # desnormalizado para el feed
    tipo: TipoPublicacion
    titulo: str
    descripcion: str
    fecha_creacion: datetime
    fecha_expiracion: datetime  # fecha_creacion + DURACION_PUBLICACION (RN-09)
    estado: EstadoPublicacion = EstadoPublicacion.ACTIVE
    fecha_cierre: datetime | None = None
    imagenes: list[ImagenAdjunta] = field(default_factory=list)  # 0..3 (SRS v2.0, cambio 3.1)
    video: ImagenAdjunta | None = None  # 0..1 (mismos metadatos que una imagen: clave, MIME, tamaño)
    referencia: int | None = None       # número correlativo del aviso; se muestra como «LB-018» (Unidad III, S18)
    fecha_edicion: datetime | None = None  # v2.4 (RF-PUB-11): se muestra «Editado»

    def activa(self, ahora: datetime) -> bool:
        """EA-02 evaluado al consultar."""
        return self.estado is EstadoPublicacion.ACTIVE and ahora < self.fecha_expiracion

    def vigente(self, ahora: datetime) -> bool:
        """Activa o en revisión, sin vencer: cuenta para el cupo del autor y sale en «Mis publicaciones»."""
        return self.estado in ESTADOS_VIGENTES and ahora < self.fecha_expiracion


@dataclass
class UbicacionEnVivo:
    """Última posición que un estudiante comparte en un chat (colección live_locations). Sin historial."""

    chat_id: str
    estudiante_id: str
    nickname: str
    lat: float
    lng: float
    precision: float  # metros
    actualizado: datetime
    expira_en: datetime


@dataclass
class ParticipanteVideollamada:
    """Lo que la otra persona ve en la videollamada (no es anónima: nombre y carrera)."""

    estudiante_id: str
    nickname: str
    nombre: str
    carrera: str


@dataclass
class SalaVideollamada:
    """Una llamada entre dos estudiantes. Solo se guarda quién y cuándo, nunca el audio ni el video."""

    id: str
    participantes: list[str]
    inicio: datetime
    fin: datetime | None = None


@dataclass
class ReporteVideollamada:
    id: str
    sala_id: str
    reportante_id: str
    reportado_id: str
    motivo: MotivoReporteVideollamada
    detalle: str
    fecha: datetime


@dataclass
class ReporteAdmin:
    """Fase 5: un reporte tal como lo ve el panel, venga de reports (publicación/chat) o de videocall_reports."""

    origen: str                    # "contenido" (colección reports) | "videollamada" (videocall_reports)
    id: str
    tipo: str                      # PUBLICACION | CHAT | VIDEOLLAMADA
    motivo: str                    # código del motivo
    detalle: str
    fecha: datetime
    estado: EstadoReporte
    automatico: bool               # creado por el filtro de palabras, no por una persona
    reportante_id: str | None
    reportado_id: str
    objeto_id: str | None          # publicación, chat o sala
    contenido: dict = field(default_factory=dict)   # copia guardada al reportar (sin video en videollamadas)
    imagenes: list[str] = field(default_factory=list)  # claves en el área de retención
    acciones: list[dict] = field(default_factory=list)


@dataclass
class ResumenReacciones:
    """Conteo de reacciones de una publicación y la del estudiante que consulta."""

    conteos: dict[TipoReaccion, int] = field(default_factory=dict)
    mia: TipoReaccion | None = None


@dataclass
class Chat:
    """5. CHAT — colección chats (Tabla 6.5). Único por (publicacion_id, respondedor_id)."""

    id: str
    publicacion_id: str
    autor_id: str
    respondedor_id: str  # distinto de autor_id
    fecha_inicio: datetime
    ultima_actividad: datetime
    fecha_expiracion: datetime  # ultima_actividad + INACTIVIDAD_CHAT (RN-20)
    # Contexto desnormalizado para la cabecera aunque la publicación expire (RF-CHT-22)
    tipo_publicacion: TipoPublicacion = TipoPublicacion.NECESITO
    titulo_publicacion: str = ""
    nickname_autor: str = ""
    nickname_respondedor: str = ""
    ultima_lectura: dict[str, datetime] = field(default_factory=dict)  # RF-CHT-21
    estado: EstadoChat = EstadoChat.ACTIVE

    @property
    def participantes(self) -> tuple[str, str]:
        return (self.autor_id, self.respondedor_id)

    def activo(self, ahora: datetime) -> bool:
        """EA-03 evaluado al consultar."""
        return self.estado is EstadoChat.ACTIVE and ahora < self.fecha_expiracion

    def contraparte(self, usuario_id: str) -> tuple[str, str]:
        """(id, nickname) del interlocutor."""
        if usuario_id == self.autor_id:
            return self.respondedor_id, self.nickname_respondedor
        return self.autor_id, self.nickname_autor

    def tiene_no_leidos(self, usuario_id: str) -> bool:
        leido = self.ultima_lectura.get(usuario_id)
        return leido is None or self.ultima_actividad > leido


@dataclass
class Mensaje:
    """6. MENSAJE — colección messages (Tabla 6.6). Exactamente un contenido: texto, imagen, sticker o
    documento (RN-19 modificada por el SRS v2.0)."""

    id: str
    chat_id: str
    emisor_id: str
    nickname_emisor: str  # desnormalizado para el render del chat
    fecha_envio: datetime
    texto: str | None = None
    imagen: ImagenAdjunta | None = None
    sticker: str | None = None                 # sticker-NN
    documento: DocumentoAdjunto | None = None

    @property
    def archivos(self) -> list[str]:
        """Objetos del almacenamiento que pertenecen al mensaje (imagen o documento)."""
        return [a.referencia for a in (self.imagen, self.documento) if a is not None]


@dataclass(frozen=True)
class DocumentoAdjunto:
    """Subdocumento documentAttachment de MENSAJE (SRS v2.0, cambio 4.4)."""

    referencia: str    # objectKey (prefijo documentos/)
    mime_type: str
    tamano_bytes: int  # 1 .. TAMANO_MAX_DOCUMENTO
    nombre: str        # saneado, con la extensión del tipo detectado por contenido
    tipo: str          # pdf | docx | xlsx | pptx | txt, o audio: mp3 | wav | ogg | m4a | aac | flac
    bucket: str | None = None
    sha256: str | None = None


@dataclass
class MotivoReporte:
    """7. MOTIVO_REPORTE — catálogo maestro de los 5 motivos (3FN)."""

    codigo: CodigoMotivo
    nombre: str
    descripcion: str = ""
    activo: bool = True


MOTIVOS_REPORTE: dict[CodigoMotivo, MotivoReporte] = {
    m.codigo: m
    for m in [  # RF-REP-03
        MotivoReporte(CodigoMotivo.INAPPROPRIATE, "Contenido obsceno o inapropiado"),
        MotivoReporte(CodigoMotivo.HARASSMENT, "Insultos o acoso"),
        MotivoReporte(CodigoMotivo.SPAM, "Spam"),
        MotivoReporte(CodigoMotivo.FRAUD, "Fraude o engaño"),
        MotivoReporte(CodigoMotivo.OTHER, "Otro"),
    ]
}


@dataclass
class ContenidoReportado:
    """9. CONTENIDO_REPORTADO — instantánea inmutable 1:1 con REPORTE (subdocumento reportedContentSnapshot).

    `mensajes` usa las claves del Entregable 2 (messageId, senderId, senderNickname, text, imageKey, sentAt).
    `datos_publicacion` es la copia de la publicación reportada (RF-REP-06) o, en un chat, el contexto de su
    publicación de origen.
    """

    usuario_reportado_id: str
    mensajes: list[dict] = field(default_factory=list)
    snapshot_imagenes: list[str] = field(default_factory=list)  # claves protegidas en ImageStorage
    datos_publicacion: dict | None = None
    capturado_en: datetime | None = None


@dataclass
class Reporte:
    """8. REPORTE — colección reports (Tabla 6.7)."""

    id: str
    reportante_id: str
    tipo_objeto: TipoObjetoReportado
    objeto_id: str
    codigo_motivo: CodigoMotivo
    fecha_reporte: datetime
    fecha_retencion_fin: datetime  # fecha_reporte + CFG_DIAS_RETENCION_REPORTES (EA-05)
    contenido: ContenidoReportado
    observacion: str | None = None


@dataclass
class ParametroSistema:
    """10. PARAMETRO_SISTEMA — colección system_parameters + variables de entorno (Tabla 6.8)."""

    clave: ClaveParametro
    valor: str | int | list[str]
    tipo_dato: TipoDatoParametro
    rango_permitido: dict
    fecha_actualizacion: datetime
