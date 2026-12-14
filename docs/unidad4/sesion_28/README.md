# Sesión 28 · Patrones de Diseño GoF (Creacionales, Estructurales y Comportamiento)

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-028](ADR-028.md)

## Patrones aplicados y justificación por fuerza de diseño

| Familia | Patrón | Participantes reales en La Banca | Problema que resuelve |
| --- | --- | --- | --- |
| **Creacional** | **Factory Method + Contenedor de Composición** | `crear_contenedor()`, `ContenedorDependencias`, `crear_image_storage()`, `crear_email_sender()` (`app/shared/contenedor.py`) | Instanciar adaptadores según entorno validado (*fail-fast*) evitando **Singleton global mutable** esparcido. |
| **Estructural** | **Adapter** | `S3ImageStorage` (adapta `boto3.client("s3")` a `ImageStorage`), `MemoryImageStorage`, `SmtpEmailSender` (adapta `smtplib` a `IEmailSender`), `ConsoleEmailSender` | Proteger el dominio y casos de uso de APIs externas incompatibles (`boto3`, `smtplib`, `pymongo`). |
| **Comportamiento** | **Strategy / Policy** | `IFiltroModeracion` → `FiltroAutomatico` / políticas sustituibles en pruebas (`_EstrategiaEstricta`, `_EstrategiaCuarentena`) | Cambiar o probar la política de moderación preventiva y cuarentena sin modificar `CrearPublicacionHandler` ni `EditarPublicacionHandler`. |
| **Comportamiento / Estructural** | **Chain of Responsibility (Pipeline Middleware)** | `registrar_solicitud` → `forzar_https` → `cabeceras_seguridad` → `idioma_de_la_solicitud` → `limitar_solicitudes` (`app/shared/web/aspectos.py`) | Encadenar preocupaciones transversales HTTP (trazabilidad, seguridad, i18n, *rate limit*) fuera de los 31 endpoints. |

## Respuestas a las preguntas de justificación (Guía S28)

1. **¿Cuáles son los cambios esperados más frecuentes?** Cambio de proveedor de almacenamiento/correo (MinIO ↔ R2/S3, Mailpit ↔ SMTP UNAS/Gmail) y ajuste de reglas/umbrales de moderación o políticas de entorno.
2. **¿Qué clase NO debería cambiar al agregar una política de moderación o proveedor?** `CrearPublicacionHandler`, `EditarPublicacionHandler` y `RegistrarCuentaHandler` permanecen cerrados a modificación y abiertos a extensión mediante inyección por contrato.
3. **¿Por qué Adapter es más claro que acoplar las llamadas externas?** Aísla excepciones, hilos (`asyncio.to_thread` para `boto3` y `smtplib`) y detalles MIME/S3 dentro de una sola clase sustituible en memoria durante pruebas unitarias.
4. **¿Cuándo omitiríamos Factory Method o un patrón formal?** Cuando solo existe una implementación estable sin variabilidad esperada (por ejemplo `BcryptPasswordHasher` o cálculos puros en `reglas.py`), evitando sobreingeniería innecesaria.

## Artefactos

- [01_comparacion_alternativas.csv](01_comparacion_alternativas.csv)
- [diagrama_patrones.mmd](diagrama_patrones.mmd) ([imagen PNG](diagrama_patrones.png))
- [02_pruebas_patrones.csv](02_pruebas_patrones.csv)
- [trazabilidad.csv](trazabilidad.csv)
- [revision_por_pares.md](revision_por_pares.md)
- [ADR-028.md](ADR-028.md)
