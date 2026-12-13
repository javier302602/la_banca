"""Controles de red social guardados en Mongo (v2.4, ADR-024). Funcionan con varios workers porque nada queda
en la memoria del proceso.

- user_blocks:          {blockerId, blockedId, createdAt}. Bloquear oculta el feed, impide el chat y evita
                        que la videollamada empareje a las dos personas (en los dos sentidos).
- blocked_media_hashes: {_id: sha256, reason, createdAt}. Huella de archivos retirados por un administrador:
                        el mismo archivo no se puede volver a subir.
- rate_limits:          {_id, count, expiresAt}. Contadores por ventana fija (límite de solicitudes) y marcas de
                        envíos recientes (anti-duplicados). Se borran solos con el índice TTL.
"""
import hashlib
from datetime import datetime, timedelta

from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.shared.db.mongo import oid
from app.shared.domain.contracts import RegistroIdempotencia
from app.shared.domain.reglas import huella


class MongoBloqueos:
    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    async def relacionados(self, usuario_id: str) -> set[str]:
        """Personas que bloqueé o que me bloquearon."""
        yo = oid(usuario_id)
        if yo is None:
            return set()
        ids = set()
        async for d in self._db.user_blocks.find({"$or": [{"blockerId": yo}, {"blockedId": yo}]},
                                                 {"blockerId": 1, "blockedId": 1}):
            ids.add(str(d["blockedId"] if d["blockerId"] == yo else d["blockerId"]))
        return ids

    async def hay_bloqueo(self, a: str, b: str) -> bool:
        x, y = oid(a), oid(b)
        return await self._db.user_blocks.count_documents(
            {"$or": [{"blockerId": x, "blockedId": y}, {"blockerId": y, "blockedId": x}]}, limit=1) > 0

    async def bloqueo(self, quien: str, a_quien: str) -> bool:
        """Solo en un sentido: «quien» bloqueó a «a_quien»."""
        return await self._db.user_blocks.count_documents({"blockerId": oid(quien), "blockedId": oid(a_quien)}, limit=1) > 0

    async def bloquear(self, quien: str, a_quien: str, ahora: datetime) -> None:
        try:
            await self._db.user_blocks.insert_one({"blockerId": oid(quien), "blockedId": oid(a_quien), "createdAt": ahora})
        except DuplicateKeyError:
            pass  # ya estaba bloqueada

    async def desbloquear(self, quien: str, a_quien: str) -> bool:
        r = await self._db.user_blocks.delete_one({"blockerId": oid(quien), "blockedId": oid(a_quien)})
        return r.deleted_count == 1

    async def bloqueados_por(self, quien: str) -> list[dict]:
        """Las que bloqueó esta persona, con su nickname (para «Mi perfil»)."""
        docs = await self._db.user_blocks.find({"blockerId": oid(quien)}).sort("createdAt", -1).to_list(200)
        cuentas = {d["_id"]: d["nickname"] async for d in
                   self._db.accounts.find({"_id": {"$in": [d["blockedId"] for d in docs]}}, {"nickname": 1})}
        return [{"nickname": cuentas[d["blockedId"]], "fecha": d["createdAt"]} for d in docs if d["blockedId"] in cuentas]


class MongoMediosBloqueados:
    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    async def bloqueado(self, contenidos: list[bytes | None]) -> bool:
        huellas = [huella(c) for c in contenidos if c]
        return bool(huellas) and await self._db.blocked_media_hashes.count_documents(
            {"_id": {"$in": huellas}}, limit=1) > 0

    async def agregar(self, huellas: list[str], motivo: str, ahora: datetime) -> None:
        for h in dict.fromkeys(h for h in huellas if h):
            await self._db.blocked_media_hashes.update_one(
                {"_id": h}, {"$setOnInsert": {"reason": motivo, "createdAt": ahora}}, upsert=True)


class MongoContadores:
    """Límite de solicitudes y anti-duplicados sobre la colección rate_limits."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    async def sumar(self, regla: str, sujeto: str, ventana_s: int, ahora: datetime) -> int:
        """Suma 1 en la ventana fija actual y devuelve el total de la ventana."""
        numero = int(ahora.timestamp()) // ventana_s
        fin = datetime.fromtimestamp((numero + 1) * ventana_s, tz=ahora.tzinfo)
        doc = await self._db.rate_limits.find_one_and_update(
            {"_id": f"{regla}:{sujeto}:{numero}"}, {"$inc": {"count": 1}, "$setOnInsert": {"expiresAt": fin}},
            upsert=True, return_document=ReturnDocument.AFTER)
        return doc["count"]

    async def veces(self, clave: str, ventana: timedelta, ahora: datetime) -> int:
        """Cuántas veces se envió lo mismo (clave) dentro de la ventana, contando esta. Anti-duplicados."""
        _id = "dup:" + hashlib.sha256(clave.encode()).hexdigest()
        anterior = await self._db.rate_limits.find_one_and_update(
            {"_id": _id}, {"$set": {"expiresAt": ahora + ventana}, "$inc": {"count": 1}},
            upsert=True, return_document=ReturnDocument.BEFORE)
        if anterior is None or anterior["expiresAt"] <= ahora:  # nuevo o vencido (el TTL aún no lo borró)
            await self._db.rate_limits.update_one({"_id": _id}, {"$set": {"count": 1}})
            return 1
        return anterior["count"] + 1


class MongoIdempotenciaStore:
    """Claves Idempotency-Key guardadas en `rate_limits` con expiración TTL de 24 h (S26, RNF-02)."""

    def __init__(self, db: AsyncDatabase, ttl: timedelta = timedelta(hours=24)) -> None:
        self._db = db
        self._ttl = ttl

    @staticmethod
    def _clave(sujeto: str, clave: str) -> str:
        return f"idem:{sujeto}:{hashlib.sha256(clave.encode()).hexdigest()}"

    async def obtener(self, sujeto: str, clave: str, ahora: datetime) -> RegistroIdempotencia | None:
        doc = await self._db.rate_limits.find_one({"_id": self._clave(sujeto, clave), "expiresAt": {"$gt": ahora}})
        if doc is None or "payloadHash" not in doc or "responseBody" not in doc:
            return None
        return RegistroIdempotencia(huella_solicitud=doc["payloadHash"], respuesta=dict(doc["responseBody"]))

    async def guardar(self, sujeto: str, clave: str, huella_solicitud: str, respuesta: dict, ahora: datetime) -> None:
        await self._db.rate_limits.update_one(
            {"_id": self._clave(sujeto, clave)},
            {"$set": {"payloadHash": huella_solicitud, "responseBody": respuesta, "expiresAt": ahora + self._ttl}},
            upsert=True,
        )
