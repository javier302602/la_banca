"""CU-29 — Editar publicación. Implementación Mongo."""
from pymongo.asynchronous.database import AsyncDatabase

from app.shared.db.mapeo import doc_a_publicacion
from app.shared.db.mongo import oid
from app.shared.domain.entities import EstadoPublicacion


class MongoEditarPublicacionRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._db = db

    async def buscar_por_id(self, publicacion_id):
        clave = oid(publicacion_id)
        doc = await self._db.publications.find_one({"_id": clave}) if clave else None
        return doc_a_publicacion(doc) if doc else None

    async def editar(self, publicacion_id, autor_id, titulo, descripcion, estado, ahora) -> bool:
        """Condicional: sigue siendo del autor, activa y sin vencer (si no, no cambia nada)."""
        r = await self._db.publications.update_one(
            {"_id": oid(publicacion_id), "authorId": oid(autor_id), "status": EstadoPublicacion.ACTIVE.value,
             "expiresAt": {"$gt": ahora}},
            {"$set": {"title": titulo, "description": descripcion, "status": estado.value, "editedAt": ahora}})
        return r.modified_count == 1
