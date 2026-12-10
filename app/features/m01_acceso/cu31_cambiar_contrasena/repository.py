"""CU-31 — Cambiar la contraseña. Implementación Mongo de lo que necesita el slice."""
from datetime import datetime

from pymongo.asynchronous.database import AsyncDatabase

from app.shared.db.mapeo import doc_a_estudiante
from app.shared.db.mongo import oid
from app.shared.db.social import MongoContadores
from app.shared.domain.contracts import IAccountRepository
from app.shared.domain.entities import VENTANA_INTENTOS_FALLIDOS, EstadoSesion

REGLA = "cambio_contrasena"
VENTANA_S = int(VENTANA_INTENTOS_FALLIDOS.total_seconds())


class MongoCambiarContrasenaRepository(IAccountRepository):
    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    async def buscar_por_id(self, estudiante_id):
        doc = await self._db.accounts.find_one({"_id": oid(estudiante_id)})
        return doc_a_estudiante(doc) if doc else None

    async def actualizar_contrasena(self, estudiante_id, password_hash):
        await self._db.accounts.update_one({"_id": oid(estudiante_id)}, {"$set": {"passwordHash": password_hash}})

    async def cerrar_sesiones_de(self, estudiante_id, ahora, excepto=None):
        filtro: dict = {"userId": oid(estudiante_id), "status": EstadoSesion.ACTIVE.value}
        if excepto:
            filtro["_id"] = {"$ne": oid(excepto)}
        resultado = await self._db.sessions.update_many(
            filtro, {"$set": {"status": EstadoSesion.CLOSED.value, "closedAt": ahora}})
        return resultado.modified_count


class MongoIntentosCambio:
    """Contraseñas actuales incorrectas por cuenta, en ventanas fijas de 15 min (colección rate_limits, con TTL)."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    def _clave(self, estudiante_id: str, ahora: datetime) -> str:
        return f"{REGLA}:{estudiante_id}:{int(ahora.timestamp()) // VENTANA_S}"

    async def fallos(self, estudiante_id: str, ahora: datetime) -> int:
        doc = await self._db.rate_limits.find_one({"_id": self._clave(estudiante_id, ahora)})
        return doc["count"] if doc else 0

    async def sumar_fallo(self, estudiante_id: str, ahora: datetime) -> None:
        await MongoContadores(self._db).sumar(REGLA, estudiante_id, VENTANA_S, ahora)
