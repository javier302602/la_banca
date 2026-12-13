# Revisión por pares · Sesión 26

**Fecha:** 13 de diciembre de 2026  
**Equipo:** Grupo 6 — La Banca  
**Revisor:** Castillejo Salazar (revisión cruzada sobre contratos implementados por Estrada Irazabal y Mamani Salas)

| Aspecto revisado | Cumple (S/N) | Observación verificable | Acción / archivo |
| --- | :---: | --- | --- |
| Contrato de entrada/salida y DTOs | S | `CrearPublicacionRequest` y `PublicacionResponse` aíslan las entidades BSON y no exponen `_id` ni correo institucional. | `app/features/m02_publicaciones/cu05_crear_publicacion/request.py` |
| Idempotencia en reintentos | S | `POST /api/publicaciones` con `Idempotency-Key` responde `200` + `Idempotent-Replayed: true` en reintento idéntico y `409` si cambia el payload. | `cu05/handler.py`, `cu05/endpoint.py`, `app/shared/db/social.py` |
| Contrato de error e interoperabilidad | S | `problem_details.py` entrega `application/problem+json` (RFC 9457) cuando el cliente lo solicita con `Accept`, manteniendo compatibilidad JSON para la GUI. | `app/shared/web/problem_details.py`, `app/main.py` |
| Protección ante fallos de BD (`RNF-SEG`) | S | `PyMongoError` simulado con `MONGO_URI` interna en el mensaje retorna `503 servicio_no_disponible` sin filtrar IP ni credenciales. | `tests/shared/test_unidad4_s25_s30.py::test_s26_t5_fallo_bd_503_sin_filtracion_y_problem_json` |
| Diagramas y trazabilidad | S | `componentes_s26.mmd` y `secuencias_s26.mmd` cubren éxito, reintento, `422` y `503`. | [componentes_s26.mmd](componentes_s26.mmd), [secuencias_s26.mmd](secuencias_s26.mmd) |
