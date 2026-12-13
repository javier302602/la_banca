"""Cliente async de PyMongo (AsyncMongoClient) compartido, helpers de mapeo y creación de colecciones/índices del Entregable 2 (Anexo B).

Las operaciones atómicas de varios documentos usan transacciones: MongoDB debe ser un replica set
(MongoDB Atlas lo es; en local: `mongod --replSet rs0` o la imagen de Docker con replica set).
"""
import asyncio
import logging
import random
import re
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import AsyncMongoClient
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.collation import Collation
from pymongo.errors import CollectionInvalid, DuplicateKeyError, PyMongoError

from app.shared.config.provider import variable

log = logging.getLogger("la_banca.db")

# Colación sin distinción de mayúsculas para el nickname (RN-05 / RN-33)
COLACION_NICKNAME = Collation(locale="en", strength=2)

# Un cliente por event loop: el cliente async queda ligado al loop en que se usa por primera vez y algunos
# entornos (pruebas, runtimes serverless) crean más de un loop en el mismo proceso.
_clientes: dict[asyncio.AbstractEventLoop, AsyncMongoClient] = {}
_indices_creados = False
T = TypeVar("T")


def get_client() -> AsyncMongoClient:
    loop = asyncio.get_running_loop()
    cliente = _clientes.get(loop)
    if cliente is None:
        uri = variable("MONGO_URI")
        if not uri:
            raise RuntimeError("Falta configurar MONGO_URI")
        for viejo in [l for l in _clientes if l.is_closed()]:
            _clientes.pop(viejo)  # su loop ya cerró: no se puede esperar close(); se libera la referencia
        cliente = _clientes[loop] = AsyncMongoClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    return cliente


def base_de_datos() -> AsyncDatabase:
    """Base configurada (Entregable 2: la_banca_db). Debe llamarse dentro de un event loop."""
    return get_client()[variable("MONGO_DB", "la_banca_db")]


async def get_database() -> AsyncDatabase:
    """Dependencia FastAPI (async: se resuelve en el event loop de la solicitud)."""
    return base_de_datos()


def oid(valor: str | None) -> ObjectId | None:
    """Convierte un id de la API en ObjectId; None si no es válido (se trata como no encontrado)."""
    try:
        return ObjectId(valor) if valor else None
    except (InvalidId, TypeError):
        return None


def campo_duplicado(error: DuplicateKeyError) -> str:
    """Nombre del campo que violó un índice único ('email', 'nickname', …)."""
    patron = (error.details or {}).get("keyPattern") or {}
    return next(iter(patron), "")


MAX_INTENTOS_TRANSACCION = 10
ESPERA_MAXIMA_REINTENTO = 0.2  # s


async def en_transaccion(db: AsyncDatabase,
                         operacion: Callable[[AsyncClientSession], Awaitable[T]],
                         intentos: int = MAX_INTENTOS_TRANSACCION) -> T:
    """Ejecuta `operacion(sesion)` en una transacción (RNF-FIA-03).

    Ante un error con la etiqueta TransientTransactionError (p. ej. WriteConflict entre dos transacciones que
    escriben el mismo documento) se aborta y se repite la operación completa; ante
    UnknownTransactionCommitResult se reintenta solo la confirmación.
    """
    for intento in range(1, intentos + 1):
        async with db.client.start_session() as sesion:
            await sesion.start_transaction()
            try:
                resultado = await operacion(sesion)
                await _confirmar(sesion)
                return resultado
            except PyMongoError as error:
                await _abortar(sesion)
                if error.has_error_label("TransientTransactionError") and intento < intentos:
                    log.info("Transacción transitoria fallida (%s); reintento %d", error, intento)
                    # backoff exponencial con jitter: las transacciones en conflicto no vuelven a chocar al unísono
                    await asyncio.sleep(random.uniform(0, min(ESPERA_MAXIMA_REINTENTO, 0.005 * 2 ** intento)))
                    continue
                raise
            except BaseException:
                await _abortar(sesion)
                raise
    raise RuntimeError("inalcanzable")


async def _confirmar(sesion, intentos: int = 3) -> None:
    for intento in range(1, intentos + 1):
        try:
            await sesion.commit_transaction()
            return
        except PyMongoError as error:
            if error.has_error_label("UnknownTransactionCommitResult") and intento < intentos:
                continue
            raise


async def _abortar(sesion) -> None:
    if sesion.in_transaction:
        try:
            await sesion.abort_transaction()
        except PyMongoError:
            pass


# --- Esquema físico (Entregable 2, Anexo B) ------------------------------------
from app.shared.domain.entities import RETENCION_PUBLICACION  # noqa: E402
from app.shared.domain.perfiles import AVATARES, BIOGRAFIA_MAX  # noqa: E402

def _validador_accounts(dominio: str | None) -> dict:
    patron_email = (f"^[a-z0-9._%+-]+@{re.escape(dominio.lower())}$" if dominio else "^[^@\\s]+@[^@\\s]+$")
    enlace = lambda minimo: {  # noqa: E731
        "bsonType": "object",
        "properties": {
            "tokenHash": {"bsonType": ["string", "null"]},
            "expiresAt": {"bsonType": ["date", "null"]},
            "sentCount": {"bsonType": "int", "minimum": minimo, "maximum": 5},
            "attempts": {"bsonType": "int", "minimum": 0},
        },
    }
    return {"$jsonSchema": {
        "bsonType": "object",
        "required": ["email", "passwordHash", "nickname", "status", "createdAt"],
        "properties": {
            "email": {"bsonType": "string", "pattern": patron_email},
            "passwordHash": {"bsonType": "string", "minLength": 60},
            "nickname": {"bsonType": "string", "pattern": "^[a-zA-Z0-9_]{3,20}$"},
            "status": {"enum": ["PENDIENTE_ACTIVACION", "ACTIVA"]},
            "activation": enlace(1),
            "passwordReset": enlace(0),
            "createdAt": {"bsonType": "date"},
            "activatedAt": {"bsonType": ["date", "null"]},
            # Perfil (SRS v2.0): biografía, avatar del catálogo y foto; nunca un dato de género
            "bio": {"bsonType": "string", "maxLength": BIOGRAFIA_MAX},
            "fullName": {"bsonType": "string", "maxLength": 80},   # Fase 4: videollamada
            "career": {"bsonType": "string", "maxLength": 80},
            "avatar": {"enum": [*AVATARES, None]},
            "photo": {"bsonType": ["object", "null"], "required": ["objectKey", "mimeType", "updatedAt"],
                      "properties": {"objectKey": {"bsonType": "string"}, "mimeType": {"bsonType": "string"},
                                     "updatedAt": {"bsonType": "date"}}},
        },
    }}


VALIDADOR_LOGIN_ATTEMPTS = {"$jsonSchema": {
    "bsonType": "object",
    "required": ["email", "failedCount", "firstFailedAt", "lastFailedAt"],
    "properties": {
        "email": {"bsonType": "string"},
        "failedCount": {"bsonType": "int", "minimum": 1, "maximum": 5},
        "firstFailedAt": {"bsonType": "date"},
        "lastFailedAt": {"bsonType": "date"},
        "lockedUntil": {"bsonType": ["date", "null"]},
        "failedAt": {"bsonType": "array", "maxItems": 5, "items": {"bsonType": "date"}},  # ventana móvil (RN-39)
    },
}}

# --- v2.4 (ADR-024): integridad en la base. Validan lo esencial de cada documento (campos obligatorios,
# tipos y valores permitidos) con validationLevel "moderate", como accounts y login_attempts.
_ID = {"bsonType": "objectId"}
_FECHA = {"bsonType": "date"}
_FECHA_O_NULO = {"bsonType": ["date", "null"]}
_NUMERO = {"bsonType": ["double", "int", "long"]}
_ARCHIVO = {"bsonType": ["object", "null"], "required": ["objectKey", "mimeType", "sizeBytes"],
            "properties": {"objectKey": {"bsonType": "string"}, "mimeType": {"bsonType": "string"},
                           "sizeBytes": {"bsonType": ["int", "long"], "minimum": 1},
                           "sha256": {"bsonType": "string", "pattern": "^[0-9a-f]{64}$"}}}
NORMA = {"bsonType": "string", "pattern": "^N-0[1-8]$"}


def _esquema(requeridos: list[str], propiedades: dict) -> dict:
    return {"$jsonSchema": {"bsonType": "object", "required": requeridos, "properties": propiedades}}


VALIDADORES_V24 = {
    "publications": _esquema(
        ["authorId", "authorNickname", "type", "title", "description", "createdAt", "expiresAt", "status"],
        {"authorId": _ID, "authorNickname": {"bsonType": "string"},
         "type": {"enum": ["NECESITO", "OFREZCO", "ACTIVIDAD"]},
         "title": {"bsonType": "string", "minLength": 1, "maxLength": 80},          # RN-08
         "description": {"bsonType": "string", "minLength": 1, "maxLength": 500},   # RN-08
         "createdAt": _FECHA, "expiresAt": _FECHA, "closedAt": _FECHA_O_NULO, "editedAt": _FECHA_O_NULO,
         "status": {"enum": ["ACTIVE", "CLOSED", "EXPIRED", "REMOVED", "EN_REVISION"]},
         "images": {"bsonType": "array", "maxItems": 3, "items": _ARCHIVO}, "video": _ARCHIVO,
         "reference": {"bsonType": ["int", "long", "null"]}}),
    "chats": _esquema(
        ["publicationId", "participants", "startedAt", "expiresAt", "status"],
        {"publicationId": _ID, "authorId": _ID, "responderId": _ID,
         "participants": {"bsonType": "array", "minItems": 1, "maxItems": 2, "items": _ID},
         "startedAt": _FECHA, "lastActivityAt": _FECHA, "expiresAt": _FECHA, "status": {"enum": ["ACTIVE", "EXPIRED"]}}),
    "messages": _esquema(
        ["chatId", "senderId", "sentAt"],
        {"chatId": _ID, "senderId": _ID, "senderNickname": {"bsonType": "string"}, "sentAt": _FECHA,
         "text": {"bsonType": ["string", "null"], "maxLength": 2000}, "sticker": {"bsonType": ["string", "null"]},
         "imageAttachment": _ARCHIVO, "documentAttachment": _ARCHIVO}),
    "reports": _esquema(
        ["targetType", "targetId", "reasonCode", "reportedAt", "retentionEndsAt", "reportedContentSnapshot"],
        {"reporterId": {"bsonType": ["objectId", "null"]}, "automatic": {"bsonType": "bool"},
         "targetType": {"enum": ["PUBLICATION", "CHAT"]}, "targetId": _ID,
         "reasonCode": {"enum": ["INAPPROPRIATE", "HARASSMENT", "SPAM", "FRAUD", "OTHER"]},
         "status": {"enum": ["PENDIENTE", "RESUELTO", "DESCARTADO"]},
         "reportedAt": _FECHA, "retentionEndsAt": _FECHA,
         "reportedContentSnapshot": {"bsonType": "object", "required": ["offenderUserId"]},
         "actions": {"bsonType": "array"}}),
    "admin_actions": _esquema(
        ["action", "adminId", "at"],
        {"action": {"enum": ["ELIMINAR_CONTENIDO", "ADVERTIR", "SUSPENDER", "BANEAR", "DESCARTAR", "CONSULTAR"]},
         "adminId": {"bsonType": "string"}, "at": _FECHA, "detail": {"bsonType": "string"}, "rule": NORMA}),
    "user_blocks": _esquema(["blockerId", "blockedId", "createdAt"],
                            {"blockerId": _ID, "blockedId": _ID, "createdAt": _FECHA}),
    "blocked_media_hashes": _esquema(["_id", "createdAt"],
                                     {"_id": {"bsonType": "string", "pattern": "^[0-9a-f]{64}$"},
                                      "reason": {"bsonType": "string"}, "createdAt": _FECHA}),
    "rate_limits": _esquema(["_id", "expiresAt"],
                            {"_id": {"bsonType": "string"}, "count": {"bsonType": ["int", "long"]},
                             "payloadHash": {"bsonType": "string"}, "responseBody": {"bsonType": "object"},
                             "expiresAt": _FECHA}),
}

VALIDADORES_V27 = {
    "sessions": _esquema(
        ["userId", "tokenHash", "startedAt", "lastInteractionAt", "expiresAt", "status"],
        {"userId": _ID, "tokenHash": {"bsonType": "string", "minLength": 1},
         "startedAt": _FECHA, "lastInteractionAt": _FECHA, "expiresAt": _FECHA,
         "closedAt": _FECHA_O_NULO, "status": {"enum": ["ACTIVE", "CLOSED", "EXPIRED"]}}),
    "system_parameters": _esquema(
        ["_id", "value", "valueType", "updatedAt"],
        {"_id": {"bsonType": "string"}, "value": {"bsonType": ["int", "long", "double", "string", "bool"]},
         "valueType": {"bsonType": "string"}, "allowedRange": {"bsonType": ["object", "string", "null"]},
         "updatedAt": _FECHA}),
    "reactions": _esquema(
        ["publicationId", "userId", "type", "createdAt", "publicationExpiresAt"],
        {"publicationId": _ID, "userId": _ID,
         "type": {"enum": ["ME_GUSTA", "ME_ENCANTA", "ME_DIVIERTE", "ME_ASOMBRA", "ME_ENTRISTECE"]},
         "createdAt": _FECHA, "publicationExpiresAt": _FECHA}),
    "live_locations": _esquema(
        ["chatId", "userId", "nickname", "lat", "lng", "updatedAt", "expiresAt"],
        {"chatId": _ID, "userId": _ID, "nickname": {"bsonType": "string"},
         "lat": _NUMERO, "lng": _NUMERO, "accuracy": {"bsonType": ["double", "int", "long", "null"]},
         "updatedAt": _FECHA, "expiresAt": _FECHA}),
    "videocall_queue": _esquema(
        ["userId", "nickname", "expiresAt"],
        {"userId": _ID, "nickname": {"bsonType": "string"}, "fullName": {"bsonType": "string"},
         "career": {"bsonType": "string"}, "avoid": {"bsonType": "array", "items": _ID}, "expiresAt": _FECHA}),
    "videocall_signals": _esquema(
        ["to", "message", "expiresAt"],
        {"to": _ID, "message": {"bsonType": "object"}, "expiresAt": _FECHA}),
    "videocall_rooms": _esquema(
        ["participants", "startedAt", "expiresAt"],
        {"participants": {"bsonType": "array", "minItems": 2, "maxItems": 2, "items": _ID},
         "startedAt": _FECHA, "endedAt": _FECHA_O_NULO, "expiresAt": _FECHA}),
    "videocall_reports": _esquema(
        ["roomId", "reporterId", "reportedId", "reason", "createdAt", "status"],
        {"roomId": _ID, "reporterId": _ID, "reportedId": _ID,
         "reason": {"enum": ["OBSCENO", "INSULTOS", "SPAM", "OTRO"]},
         "detail": {"bsonType": "string", "maxLength": 500}, "createdAt": _FECHA,
         "status": {"enum": ["PENDIENTE", "RESUELTO", "DESCARTADO"]}, "actions": {"bsonType": "array"}}),
    "counters": _esquema(
        ["_id", "n"],
        {"_id": {"bsonType": "string"}, "n": {"bsonType": ["int", "long"], "minimum": 1}}),
}

COLECCIONES = ["accounts", "login_attempts", "sessions", "publications", "chats", "messages",
               "reports", "system_parameters", "reactions", "live_locations",
               "videocall_queue", "videocall_signals", "videocall_rooms", "videocall_reports", "admin_actions", "counters",
               "user_blocks", "blocked_media_hashes", "rate_limits"]  # v2.4 / v2.7


def validadores_esquema(dominio: str | None = "unas.edu.pe") -> dict[str, dict]:
    """Devuelve el catálogo completo de validadores `$jsonSchema` para las 19 colecciones."""
    return {
        "accounts": _validador_accounts(dominio),
        "login_attempts": VALIDADOR_LOGIN_ATTEMPTS,
        **VALIDADORES_V24,
        **VALIDADORES_V27,
    }


async def _asegurar_coleccion(db: AsyncDatabase, nombre: str, validador: dict | None) -> None:
    opciones: dict[str, Any] = {}
    if validador:
        # "moderate": las cuentas creadas con un dominio anterior siguen siendo editables (RF-CFG-12)
        opciones = {"validator": validador, "validationLevel": "moderate"}
    try:
        await db.create_collection(nombre, **opciones)
    except CollectionInvalid:
        if validador:
            await db.command("collMod", nombre, **opciones)


async def _asegurar_colecciones(db: AsyncDatabase, dominio: str | None) -> None:
    validadores = validadores_esquema(dominio)
    for nombre in COLECCIONES:
        await _asegurar_coleccion(db, nombre, validadores.get(nombre))


async def _indices_acceso(db: AsyncDatabase) -> None:
    await db.accounts.create_index([("email", ASCENDING)], unique=True, name="uq_accounts_email")
    await db.accounts.create_index([("nickname", ASCENDING)], unique=True, name="uq_accounts_nickname",
                                   collation=COLACION_NICKNAME)
    await db.accounts.create_index([("activation.expiresAt", ASCENDING)], name="ix_accounts_activation_exp")
    await db.accounts.create_index([("activation.tokenHash", ASCENDING)], name="ix_accounts_activation_token",
                                   sparse=True)
    await db.accounts.create_index([("passwordReset.tokenHash", ASCENDING)], name="ix_accounts_reset_token",
                                   sparse=True)
    await db.accounts.create_index([("status", ASCENDING), ("createdAt", ASCENDING)], name="ix_accounts_pending")

    await db.login_attempts.create_index([("email", ASCENDING)], unique=True, name="uq_login_attempts_email")
    await db.login_attempts.create_index([("lockedUntil", ASCENDING)], expireAfterSeconds=0,
                                         name="ttl_login_attempts_locked")
    await db.login_attempts.create_index([("lastFailedAt", ASCENDING)], expireAfterSeconds=900,
                                         name="ttl_login_attempts_cleanup")

    await db.sessions.create_index([("tokenHash", ASCENDING)], unique=True, name="uq_sessions_token")
    await db.sessions.create_index([("userId", ASCENDING), ("status", ASCENDING)], name="ix_sessions_user_status")
    await db.sessions.create_index([("expiresAt", ASCENDING)], name="ix_sessions_exp")


async def _indices_publicaciones_y_chat(db: AsyncDatabase) -> None:
    await db.publications.create_index([("status", ASCENDING), ("type", ASCENDING), ("createdAt", DESCENDING),
                                        ("expiresAt", ASCENDING)], name="ix_publications_feed")
    await db.publications.create_index([("authorId", ASCENDING), ("status", ASCENDING), ("expiresAt", ASCENDING)],
                                       name="ix_publications_author_act")
    # Las vencidas solo se ocultan (filtro por expiresAt); Mongo las borra 30 días después de vencer.
    await db.publications.create_index([("expiresAt", ASCENDING)], name="ttl_publications_retencion",
                                       expireAfterSeconds=int(RETENCION_PUBLICACION.total_seconds()))

    # Reacciones: una por estudiante y publicación; se borran junto con la publicación (mismo TTL).
    await db.reactions.create_index([("publicationId", ASCENDING), ("userId", ASCENDING)], unique=True,
                                    name="uq_reactions_pub_user")
    await db.reactions.create_index([("publicationExpiresAt", ASCENDING)], name="ttl_reactions_retencion",
                                    expireAfterSeconds=int(RETENCION_PUBLICACION.total_seconds()))

    await db.chats.create_index([("publicationId", ASCENDING), ("responderId", ASCENDING)], unique=True,
                                name="uq_chats_pub_responder")
    await db.chats.create_index([("participants", ASCENDING), ("status", ASCENDING), ("expiresAt", DESCENDING)],
                                name="ix_chats_participants_exp")
    await db.messages.create_index([("chatId", ASCENDING), ("sentAt", ASCENDING)], name="ix_messages_chat_sent")


async def _indices_tiempo_real_y_moderacion(db: AsyncDatabase) -> None:
    # Ubicación en vivo (CU-22): una por estudiante y chat; se borra sola al vencer expiresAt
    await db.live_locations.create_index([("chatId", ASCENDING), ("userId", ASCENDING)], unique=True,
                                         name="uq_live_locations_chat_user")
    await db.live_locations.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0, name="ttl_live_locations")

    # Videollamada (Fase 4): cola, buzón de señales y salas vencen solas (TTL)
    await db.videocall_queue.create_index([("userId", ASCENDING)], unique=True, name="uq_videocall_queue_user")
    await db.videocall_queue.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0, name="ttl_videocall_queue")
    await db.videocall_signals.create_index([("to", ASCENDING), ("_id", ASCENDING)], name="ix_videocall_signals_to")
    await db.videocall_signals.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0, name="ttl_videocall_signals")
    await db.videocall_rooms.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0, name="ttl_videocall_rooms")
    await db.videocall_reports.create_index([("createdAt", DESCENDING)], name="ix_videocall_reports_created")
    await db.videocall_reports.create_index([("status", ASCENDING), ("createdAt", DESCENDING)],
                                            name="ix_videocall_reports_status")

    await db.reports.create_index([("retentionEndsAt", ASCENDING)], name="ix_reports_retention_end")
    await db.reports.create_index([("targetType", ASCENDING), ("targetId", ASCENDING)], name="ix_reports_target")
    await db.reports.create_index([("status", ASCENDING), ("reportedAt", DESCENDING)], name="ix_reports_status")
    await db.admin_actions.create_index([("at", DESCENDING)], name="ix_admin_actions_at")

    await db.user_blocks.create_index([("blockerId", ASCENDING), ("blockedId", ASCENDING)], unique=True,
                                      name="uq_user_blocks_pair")
    await db.user_blocks.create_index([("blockedId", ASCENDING)], name="ix_user_blocks_blocked")
    await db.rate_limits.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0, name="ttl_rate_limits")


async def crear_indices(db: AsyncDatabase, dominio: str | None) -> None:
    """Crea colecciones, validadores $jsonSchema e índices. Idempotente."""
    await _asegurar_colecciones(db, dominio)
    await _indices_acceso(db)
    await _indices_publicaciones_y_chat(db)
    await _indices_tiempo_real_y_moderacion(db)


async def asegurar_indices_una_vez() -> None:
    """Se invoca al arrancar la app; un fallo se registra sin impedir el arranque."""
    global _indices_creados
    if _indices_creados:
        return
    from app.shared.config.provider import get_config
    from app.shared.domain.entities import ClaveParametro

    try:
        try:
            dominio = get_config().texto(ClaveParametro.DOMINIO_INSTITUCIONAL)
        except RuntimeError:
            dominio = None
        await crear_indices(base_de_datos(), dominio)
        _indices_creados = True
    except (PyMongoError, RuntimeError) as error:
        log.error("No se pudieron crear los índices de MongoDB: %s", error)
