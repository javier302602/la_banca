# Sesión 26 · Contratos, interfaces, dependencias, manejo de errores e idempotencia

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-026](ADR-026.md)

## Contrato del flujo principal (`CU-05 · POST /api/publicaciones`)

- **Entrada (`CrearPublicacionRequest`):** `tipo` (`NECESITO | OFREZCO | ACTIVIDAD`), `titulo` (`1..80` caracteres normalizados), `descripcion` (`1..500` caracteres normalizados), cabecera opcional `Idempotency-Key` (`1..128` caracteres) y archivos adjuntos validados por contenido.
- **Salida (`PublicacionResponse`):** `201 Created` en creación nueva con código correlativo `LB-n` y sin exponer `_id` ni correo institucional; `200 OK` + cabecera `Idempotent-Replayed: true` ante reintento idéntico.
- **Errores interoperables:** `application/problem+json` (**RFC 9457**) cuando el consumidor envía `Accept: application/problem+json`, conservando `{"detail", "codigo", ...}` para el cliente web existente; `PyMongoError` retorna `503 servicio_no_disponible` sin filtrar URIs ni trazas.

## Respuestas a las preguntas de discusión (Guía S26)

1. **¿El contrato cambia si sustituyo el almacenamiento/BD?** No: el controlador y el consumidor solo conocen los DTOs (`CrearPublicacionRequest`, `PublicacionResponse`), mientras el handler depende únicamente de puertos (`IPublicationRepository`, `IIdempotenciaStore`, `ImageStorage`).
2. **¿El fallo de la base debe mostrarse igual que un error de validación?** No: la validación de negocio responde `422 Unprocessable Entity` señalando el campo corregible por la persona usuaria; una caída de persistencia responde `503 Service Unavailable` con mensaje neutro y log técnico interno.
3. **¿Qué relación existe entre la clave de idempotencia y las operaciones críticas?** Ante *timeouts* o doble envío por red móvil universitaria, la clave `Idempotency-Key` + huella SHA-256 del payload garantiza que la operación produzca exactamente una publicación sin duplicados ni pérdida de correlativo.

## Artefactos de la sesión

- [contrato_api_openapi.yaml](contrato_api_openapi.yaml)
- [componentes_s26.mmd](componentes_s26.mmd) ([imagen PNG](componentes_s26.png))
- [secuencias_s26.mmd](secuencias_s26.mmd) ([imagen PNG](secuencias_s26.png))
- [matriz_errores.csv](matriz_errores.csv)
- [matriz_pruebas.csv](matriz_pruebas.csv)
- [matriz_trazabilidad.csv](matriz_trazabilidad.csv)
- [lista_verificacion.csv](lista_verificacion.csv)
- [revision_por_pares.md](revision_por_pares.md)
- [ADR-026.md](ADR-026.md)
