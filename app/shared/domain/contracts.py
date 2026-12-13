"""Contratos (ABC) del dominio. Los handlers dependen solo de este módulo.

Cada slice implementa en su repository.py únicamente los métodos que su handler usa
(segregación por slice); los demás conservan la implementación por defecto, que falla.
"""
import asyncio
from abc import ABC
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from app.shared.domain.entities import (
    Chat,
    ClaveParametro,
    EnlaceUnUso,
    EstadoSesion,
    Estudiante,
    IntentoAcceso,
    Mensaje,
    ParametroSistema,
    PropositoEnlace,
    Publicacion,
    Reporte,
    ResumenReacciones,
    Sesion,
    TipoObjetoReportado,
    TipoPublicacion,
    TipoReaccion,
    ReporteAdmin,
    EstadoReporte,
    UbicacionEnVivo,
    ParticipanteVideollamada,
    ReporteVideollamada,
    SalaVideollamada,
)


class IClock(ABC):
    def ahora(self) -> datetime:
        """Hora actual del servidor (UTC, con zona horaria)."""
        raise NotImplementedError


class IConfigurationProvider(ABC):
    def obtener(self, clave: ClaveParametro) -> ParametroSistema:
        raise NotImplementedError

    def obtener_todos(self) -> dict[ClaveParametro, ParametroSistema]:
        raise NotImplementedError

    def entero(self, clave: ClaveParametro) -> int:
        return int(self.obtener(clave).valor)

    def texto(self, clave: ClaveParametro) -> str:
        return str(self.obtener(clave).valor)


class IPasswordHasher(ABC):
    """`hash`/`verificar` son lentos a propósito (bcrypt, RNF-SEG-02). Desde código async se usan las variantes
    `_async`, que los ejecutan en un hilo para no bloquear el event loop del servidor mientras tanto."""

    def hash(self, contrasena: str) -> str:
        raise NotImplementedError

    def verificar(self, contrasena: str, hash_guardado: str) -> bool:
        raise NotImplementedError

    async def hash_async(self, contrasena: str) -> str:
        return await asyncio.to_thread(self.hash, contrasena)

    async def verificar_async(self, contrasena: str, hash_guardado: str) -> bool:
        return await asyncio.to_thread(self.verificar, contrasena, hash_guardado)


class ITokenService(ABC):
    def generar(self) -> tuple[str, str]:
        """Devuelve (token_plano ≥ 128 bits, hash SHA-256). Solo el hash se persiste (RNF-SEG-08)."""
        raise NotImplementedError

    def generar_codigo(self) -> tuple[str, str]:
        """Devuelve (código de 6 dígitos, hash SHA-256) para la activación por correo."""
        raise NotImplementedError

    def hash(self, token_plano: str) -> str:
        raise NotImplementedError


class IEmailSender(ABC):
    """Envío de los únicos correos del MVP: código de activación y enlace de recuperación."""

    async def enviar_activacion(self, correo: str, nickname: str, codigo: str) -> None:
        """CU-01 / CU-17 — el cuerpo contiene el código de 6 dígitos y el nickname."""
        raise NotImplementedError

    async def enviar_recuperacion(self, correo: str, enlace: str) -> None:
        """CU-18 — RF-AUT-36."""
        raise NotImplementedError

    async def enviar_aviso(self, correo: str, asunto: str, cuerpo: str) -> None:
        """Fase 5: avisos de moderación (nuevo reporte para los admins; advertencia o sanción para la persona)."""
        raise NotImplementedError


class ImageStorage(ABC):
    bucket: str = ""  # nombre del bucket, se guarda en messages.imageAttachment.storageBucket

    async def guardar(self, imagen: bytes, mime_type: str, prefijo: str = "chats") -> str:
        """Almacena la imagen sin metadatos EXIF (RNF-PRI-04) y devuelve su referencia (objectKey)."""
        raise NotImplementedError

    async def guardar_procesado(self, datos: bytes, mime_type: str, prefijo: str) -> str:
        """Almacena bytes ya validados y saneados por el slice (foto de perfil, documento) tal cual."""
        raise NotImplementedError

    async def copiar_a_retencion(self, referencia: str) -> str:
        """Copia la imagen de un chat reportado al área de retención y devuelve la nueva referencia."""
        raise NotImplementedError

    async def leer(self, referencia: str) -> bytes | None:
        """Bytes de la imagen; el acceso se autoriza antes en el slice (RNF-SEG-04)."""
        raise NotImplementedError

    async def eliminar(self, referencia: str) -> None:
        raise NotImplementedError


class IAccountRepository(ABC):
    # ESTUDIANTE (accounts)
    # Perfil (SRS v2.0): solo cuentas ACTIVE; el nickname se compara sin distinguir mayúsculas
    async def buscar_activa_por_nickname(self, nickname: str) -> Estudiante | None: raise NotImplementedError
    async def buscar_varias(self, ids: list[str]) -> dict[str, Estudiante]:
        """Cuentas por id (para pintar la foto o el avatar en el feed, el detalle y el chat)."""
        raise NotImplementedError
    async def actualizar_perfil(self, estudiante_id: str, biografia: str, avatar: str | None) -> None:
        raise NotImplementedError
    async def actualizar_foto(self, estudiante_id: str, foto: object | None) -> None:
        """Guarda (o quita, con None) la FotoPerfil de la cuenta."""
        raise NotImplementedError
    async def buscar_por_correo(self, correo: str) -> Estudiante | None: raise NotImplementedError
    async def buscar_por_id(self, estudiante_id: str) -> Estudiante | None: raise NotImplementedError
    async def existe_por_nickname(self, nickname: str, excluir_id: str | None = None) -> bool: raise NotImplementedError
    async def crear(self, estudiante: Estudiante) -> str:
        """Lanza Conflicto si el correo o el nickname ya existen (índices únicos)."""
        raise NotImplementedError
    async def eliminar(self, estudiante_id: str) -> None: raise NotImplementedError
    async def actualizar_nickname(self, estudiante_id: str, nickname: str) -> None:
        """Actualiza también las copias desnormalizadas (RF-AUT-26). Conflicto si ya está en uso."""
        raise NotImplementedError
    async def eliminar_no_activadas(self, registradas_antes_de: datetime) -> int: raise NotImplementedError
    async def quitar_aviso(self, estudiante_id: str) -> None:
        """Fase 5: la persona leyó la advertencia de un administrador."""
        raise NotImplementedError
    async def actualizar_identidad(self, estudiante_id: str, nombre: str, carrera: str) -> None:
        """Fase 4: nombre y carrera que se muestran en la videollamada."""
        raise NotImplementedError
    # Enlaces de un solo uso (subdocumentos activation / passwordReset)
    async def registrar_enlace(self, estudiante_id: str, proposito: PropositoEnlace, enlace: EnlaceUnUso) -> None:
        """Reemplaza el token vigente (RF-AUT-46 / RF-AUT-50) y guarda el historial de envíos."""
        raise NotImplementedError
    async def activar_con_codigo(self, estudiante_id: str, codigo_hash: str, ahora: datetime) -> Estudiante | None:
        """Atómico: activa la cuenta pendiente si el código coincide, está vigente y quedan intentos."""
        raise NotImplementedError
    async def sumar_intento_codigo(self, estudiante_id: str) -> int:
        """Suma un intento fallido al código de activación y devuelve el total."""
        raise NotImplementedError
    async def restablecer_con_enlace(self, token_hash: str, password_hash: str, ahora: datetime) -> Estudiante | None:
        """Atómico: cambia la contraseña de la cuenta activa con token vigente e invalida el token."""
        raise NotImplementedError
    # INTENTO_ACCESO (login_attempts)
    async def obtener_intento(self, correo: str) -> IntentoAcceso | None: raise NotImplementedError
    async def guardar_intento(self, intento: IntentoAcceso) -> None: raise NotImplementedError
    async def reiniciar_intentos(self, correo: str) -> None: raise NotImplementedError
    # SESION (sessions)
    async def crear_sesion(self, sesion: Sesion) -> str: raise NotImplementedError
    async def buscar_sesion_por_token(self, token_hash: str) -> Sesion | None: raise NotImplementedError
    async def registrar_interaccion(self, sesion_id: str, ahora: datetime, expira_en: datetime) -> None: raise NotImplementedError
    async def finalizar_sesion(self, sesion_id: str, estado: EstadoSesion, ahora: datetime) -> None: raise NotImplementedError
    async def cerrar_sesiones_de(self, estudiante_id: str, ahora: datetime, excepto: str | None = None) -> int:
        """Cierra las sesiones activas de la cuenta, salvo `excepto` (la actual, al cambiar la contraseña)."""
        raise NotImplementedError
    async def actualizar_contrasena(self, estudiante_id: str, password_hash: str) -> None: raise NotImplementedError
    async def eliminar_sesiones_vencidas(self, vencidas_antes_de: datetime) -> int:
        """Borra las sesiones (activas vencidas, cerradas o expiradas) con vencimiento anterior al corte."""
        raise NotImplementedError


class IPublicationRepository(ABC):
    async def retirar_imagenes_vencidas(self, ahora: datetime) -> list[str]:
        """Vacía imágenes y video de las publicaciones vencidas hace RETENCION_ARCHIVOS_PUBLICACION; devuelve las claves."""
        raise NotImplementedError

    async def contar_activas_por_usuario(self, autor_id: str, ahora: datetime) -> int: raise NotImplementedError
    async def crear(self, publicacion: Publicacion) -> str: raise NotImplementedError
    async def crear_si_hay_cupo(self, publicacion: Publicacion, maximo: int, ahora: datetime) -> str | None:
        """Atómico: crea solo si el autor tiene menos de `maximo` activas (RF-PUB-06). Id o None si no hay cupo.
        Al crear, asigna a `publicacion.referencia` el siguiente número correlativo (código LB-n).

        Debe serializar las creaciones simultáneas del mismo autor (otra pestaña u otro dispositivo)."""
        raise NotImplementedError
    async def listar_activas_por_usuario(self, autor_id: str, ahora: datetime) -> list[Publicacion]: raise NotImplementedError
    async def buscar_por_id(self, publicacion_id: str) -> Publicacion | None: raise NotImplementedError
    async def cerrar(self, publicacion_id: str, autor_id: str, ahora: datetime) -> bool:
        """Cierra solo si sigue activa y pertenece al autor. True si se cerró."""
        raise NotImplementedError
    async def listar_feed(
        self, ahora: datetime, tipo: TipoPublicacion | None, cursor: str | None, limite: int,
        excluir=(), q: str | None = None,
    ) -> tuple[list[Publicacion], str | None]:
        """Activas al consultar (EA-02), más recientes primero; devuelve (bloque, siguiente_cursor).
        v2.4: sin autores de `excluir` (bloqueos) y, con `q`, solo las que lo contienen en título o descripción."""
        raise NotImplementedError


class IReactionRepository(ABC):
    async def guardar(self, publicacion_id: str, estudiante_id: str, tipo: TipoReaccion,
                      publicacion_expira: datetime, ahora: datetime) -> None:
        """Crea o reemplaza la reacción del estudiante (una por publicación)."""
        raise NotImplementedError
    async def quitar(self, publicacion_id: str, estudiante_id: str) -> None: raise NotImplementedError
    async def resumen(self, publicacion_ids: list[str], estudiante_id: str) -> dict[str, ResumenReacciones]:
        """Conteos por publicación (solo las que tienen alguna reacción)."""
        raise NotImplementedError


class IUbicacionRepository(ABC):
    async def guardar(self, ubicacion: UbicacionEnVivo) -> None:
        """Reemplaza la ubicación del estudiante en el chat (no guarda historial)."""
        raise NotImplementedError
    async def buscar(self, chat_id: str, estudiante_id: str) -> UbicacionEnVivo | None: raise NotImplementedError
    async def borrar(self, chat_id: str, estudiante_id: str) -> None: raise NotImplementedError


class IVideollamadaRepository(ABC):
    """Cola de espera, salas y buzón de señales de la videollamada (en Mongo: funciona con varios workers)."""

    async def buscar_participante(self, estudiante_id: str) -> ParticipanteVideollamada | None:
        """Nickname, nombre y carrera de una cuenta ACTIVA; None si no existe o no está activa."""
        raise NotImplementedError
    async def entrar_a_la_cola(self, yo: ParticipanteVideollamada, evitar: list[str], expira_en: datetime) -> None:
        """Pone (o renueva) al estudiante en la cola."""
        raise NotImplementedError
    async def salir_de_la_cola(self, estudiante_id: str) -> bool:
        """Atómico. True si estaba en la cola; False si ya no estaba (por ejemplo, porque otro lo tomó)."""
        raise NotImplementedError
    async def tomar_al_azar(self, yo_id: str, evitar: list[str], ahora: datetime) -> ParticipanteVideollamada | None:
        """Atómico: saca de la cola a otra persona al azar (que no esté en `evitar` ni me evite) y la devuelve."""
        raise NotImplementedError
    async def crear_sala(self, participantes: list[str], ahora: datetime) -> SalaVideollamada: raise NotImplementedError
    async def cerrar_sala(self, sala_id: str, ahora: datetime) -> None: raise NotImplementedError
    async def buscar_sala(self, sala_id: str) -> SalaVideollamada | None: raise NotImplementedError
    async def enviar(self, para: str, mensaje: dict, expira_en: datetime) -> None:
        """Deja un mensaje en el buzón del estudiante (señal WebRTC, chat, emparejado, colgó)."""
        raise NotImplementedError
    async def recibir(self, estudiante_id: str) -> list[dict]:
        """Saca, en orden, los mensajes pendientes del buzón del estudiante."""
        raise NotImplementedError
    async def guardar_reporte(self, reporte: ReporteVideollamada) -> str: raise NotImplementedError


class IAdminRepository(ABC):
    """Fase 5: lo que necesita el panel de administradores."""

    async def listar_reportes(self, estado: EstadoReporte | None, limite: int) -> list[ReporteAdmin]: raise NotImplementedError
    async def contar_pendientes(self) -> int: raise NotImplementedError
    async def buscar_reporte(self, origen: str, reporte_id: str) -> ReporteAdmin | None: raise NotImplementedError
    async def marcar_reporte(self, origen: str, reporte_id: str, estado: EstadoReporte, accion: dict) -> None:
        raise NotImplementedError
    async def perfiles(self, ids: set[str]) -> dict[str, dict]:
        """Nickname, nombre y carrera por id (para mostrar quién reportó y a quién)."""
        raise NotImplementedError
    async def buscar_cuenta(self, estudiante_id: str) -> Estudiante | None: raise NotImplementedError
    async def eliminar_publicacion(self, publicacion_id: str, ahora: datetime) -> bool: raise NotImplementedError
    async def eliminar_chat(self, chat_id: str) -> list[str]:
        """Borra el chat y sus mensajes; devuelve las claves de sus archivos para borrarlos."""
        raise NotImplementedError
    async def advertir(self, estudiante_id: str, texto: str) -> None: raise NotImplementedError
    async def suspender(self, estudiante_id: str, hasta: datetime, ahora: datetime) -> None:
        """Marca la suspensión y cierra todas sus sesiones."""
        raise NotImplementedError
    async def banear(self, estudiante_id: str, ahora: datetime) -> None: raise NotImplementedError
    async def registrar_accion(self, accion: dict) -> None: raise NotImplementedError
    async def historial(self, limite: int) -> list[dict]: raise NotImplementedError
    async def quitar_aviso(self, estudiante_id: str) -> None: raise NotImplementedError
    # v2.4 (ADR-024). Con implementación vacía por omisión: los dobles de prueba anteriores siguen sirviendo.
    async def restaurar_publicacion(self, publicacion_id: str) -> bool:
        """EN_REVISION → ACTIVE (el reporte no procede)."""
        return False
    async def huellas_de_contenido(self, tipo: str, objeto_id: str) -> list[str]:
        """SHA-256 de los archivos de la publicación o del chat, antes de retirarlos."""
        return []
    async def bloquear_huellas(self, huellas: list[str], motivo: str, ahora: datetime) -> None: return None
    async def registrar_sancion(self, estudiante_id: str, sancion: dict) -> None:
        """Norma infringida de la suspensión o el baneo (se muestra al intentar entrar)."""
        return None
    async def avisar(self, estudiante_id: str, texto: str) -> None:
        """Aviso al autor de un contenido retirado (se muestra al entrar, como una advertencia)."""
        return None


class IChatRepository(ABC):
    async def buscar_por_usuario_y_publicacion(self, respondedor_id: str, publicacion_id: str) -> Chat | None: raise NotImplementedError
    async def crear_con_primer_mensaje(self, chat: Chat, primer_mensaje: Mensaje) -> str:
        """Atómico (RNF-FIA-03). Lanza Conflicto si ya existe un chat del respondedor sobre la publicación."""
        raise NotImplementedError
    async def eliminar_chat(self, chat_id: str) -> list[str]:
        """Elimina el chat y sus mensajes; devuelve las referencias de imágenes y documentos a borrar."""
        raise NotImplementedError
    async def listar_activos_por_usuario(self, usuario_id: str, ahora: datetime) -> list[Chat]: raise NotImplementedError
    async def buscar_por_id(self, chat_id: str) -> Chat | None: raise NotImplementedError
    async def listar_mensajes(self, chat_id: str, despues_de: datetime | None = None) -> list[Mensaje]: raise NotImplementedError
    async def buscar_mensaje(self, chat_id: str, mensaje_id: str) -> Mensaje | None: raise NotImplementedError
    async def agregar_mensaje(self, mensaje: Mensaje, nueva_expiracion: datetime) -> str | None:
        """Atómico: inserta y reinicia la expiración solo si el chat sigue activo. Id del mensaje o None."""
        raise NotImplementedError
    async def marcar_leido(self, chat_id: str, usuario_id: str, ahora: datetime) -> None: raise NotImplementedError
    async def eliminar_expirados(self, ahora: datetime) -> tuple[int, list[str]]:
        """Borra chats expirados y sus mensajes; devuelve (chats eliminados, referencias de imagen a borrar)."""
        raise NotImplementedError


class IReportRepository(ABC):
    async def crear(self, reporte: Reporte) -> str:
        """Inserta el reporte con su ContenidoReportado embebido en una sola operación (RNF-FIA-03)."""
        raise NotImplementedError
    async def existe_reporte(self, reportante_id: str, tipo: TipoObjetoReportado, objeto_id: str) -> bool: raise NotImplementedError
    async def eliminar_vencidos(self, ahora: datetime) -> tuple[int, list[str]]:
        """Purga REPORTE + CONTENIDO_REPORTADO vencidos; devuelve (reportes eliminados, imágenes retenidas)."""
        raise NotImplementedError


class IParameterRepository(ABC):
    """Registro de los valores efectivos en system_parameters (CU-15)."""

    async def guardar(self, parametro: ParametroSistema) -> None: raise NotImplementedError


# --- Contratos segregados (ISP / DIP, Unidad IV S26-S29) ----------------------------------------
@dataclass(frozen=True)
class RegistroIdempotencia:
    huella_solicitud: str
    respuesta: dict[str, Any]


@runtime_checkable
class ISesionRepository(Protocol):
    async def crear_sesion(self, sesion: Sesion) -> str: ...
    async def buscar_sesion_por_token(self, token_hash: str) -> Sesion | None: ...
    async def registrar_interaccion(self, sesion_id: str, ahora: datetime, expira_en: datetime) -> None: ...
    async def finalizar_sesion(self, sesion_id: str, estado: EstadoSesion, ahora: datetime) -> None: ...
    async def cerrar_sesiones_de(self, estudiante_id: str, ahora: datetime, excepto: str | None = None) -> int: ...
    async def eliminar_sesiones_vencidas(self, vencidas_antes_de: datetime) -> int: ...


@runtime_checkable
class IIntentoAccesoRepository(Protocol):
    async def obtener_intento(self, correo: str) -> IntentoAcceso | None: ...
    async def guardar_intento(self, intento: IntentoAcceso) -> None: ...
    async def reiniciar_intentos(self, correo: str) -> None: ...


@runtime_checkable
class ICredencialesCuentaRepository(Protocol):
    async def buscar_por_id(self, estudiante_id: str) -> Estudiante | None: ...
    async def actualizar_contrasena(self, estudiante_id: str, password_hash: str) -> None: ...
    async def cerrar_sesiones_de(self, estudiante_id: str, ahora: datetime, excepto: str | None = None) -> int: ...


@runtime_checkable
class IPerfilPublicoRepository(Protocol):
    async def buscar_activa_por_nickname(self, nickname: str) -> Estudiante | None: ...


@runtime_checkable
class IEdicionPublicacionRepository(Protocol):
    async def buscar_por_id(self, publicacion_id: str) -> Publicacion | None: ...
    async def editar(self, publicacion_id: str, autor_id: str, titulo: str, descripcion: str,
                     estado: Any, ahora: datetime) -> bool: ...


@runtime_checkable
class IBloqueoRepository(Protocol):
    async def relacionados(self, usuario_id: str) -> set[str]: ...
    async def hay_bloqueo(self, a: str, b: str) -> bool: ...
    async def bloqueo(self, quien: str, a_quien: str) -> bool: ...
    async def bloquear(self, quien: str, a_quien: str, ahora: datetime) -> None: ...
    async def desbloquear(self, quien: str, a_quien: str) -> bool: ...
    async def bloqueados_por(self, quien: str) -> list[dict]: ...


@runtime_checkable
class IMediosBloqueadosRepository(Protocol):
    async def bloqueado(self, contenidos: list[bytes | None]) -> bool: ...
    async def agregar(self, huellas: list[str], motivo: str, ahora: datetime) -> None: ...


@runtime_checkable
class IDuplicadosPublicacionRepository(Protocol):
    async def existe(self, autor_id: str, titulo: str, descripcion: str, ahora: datetime) -> bool: ...


@runtime_checkable
class IIntentosCambioRepository(Protocol):
    async def fallos(self, estudiante_id: str, ahora: datetime) -> int: ...
    async def sumar_fallo(self, estudiante_id: str, ahora: datetime) -> None: ...


@runtime_checkable
class IFiltroReportesRepository(Protocol):
    async def crear_reporte_automatico(
        self, tipo: str, objeto_id: str, ofensor_id: str, palabras: list[str],
        publicacion: dict | None, mensajes: list[dict], ahora: datetime,
        retencion_fin: datetime, copias: list[str] | None = None,
    ) -> str: ...


@runtime_checkable
class IFiltroModeracion(Protocol):
    """Contrato Strategy/Policy del filtro automático de moderación (S28)."""

    def verificar(self, *textos: str | None, campo: str | None = None) -> Any: ...
    async def revisar_publicacion(self, p: Publicacion, veredicto: Any = None) -> list[str]: ...
    async def revisar_mensaje(self, chat_id: str, m: Mensaje, veredicto: Any = None) -> list[str]: ...


@runtime_checkable
class IIdempotenciaStore(Protocol):
    """Almacén de claves Idempotency-Key para reintentos HTTP seguros (S26, RNF-02)."""

    async def obtener(self, sujeto: str, clave: str, ahora: datetime) -> RegistroIdempotencia | None: ...
    async def guardar(self, sujeto: str, clave: str, huella_solicitud: str, respuesta: dict[str, Any],
                      ahora: datetime) -> None: ...
