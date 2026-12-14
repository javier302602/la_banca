# Sesión 25 · Configuración, variabilidad, parametrización y separación de ambientes

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-025](ADR-025.md)

## Propósito y adaptación al proyecto

Se aplica el taller S25 sobre la configuración real de **La Banca**:

1. **Separación conceptual:** se distinguen explícitamente datos de negocio (`EstadoPublicacion`, `EstadoReporte`, `Publicacion`), parámetros de negocio configurables en caliente (`CFG_*`, `DOMINIO_INSTITUCIONAL`), parámetros técnicos (`NIVEL_LOG`, `PUBLICACION_VIDEO_MAX_MB`), puntos de variación (`IMAGE_STORAGE`, `EMAIL_SENDER`, `SMTP_TLS`, `ENTORNO`) y secretos (`MONGO_URI`, `STORAGE_SECRET_KEY`, `SMTP_PASSWORD`, `CRON_SECRET`, `WEBRTC_TURN_CLAVE`).
2. **Validación *fail-fast* (`v2.7.0`):** `verificar_entorno()` y las fábricas `crear_image_storage()` / `crear_email_sender()` rechazan valores inválidos en **cualquier** ambiente (`desarrollo`, `pruebas`, `produccion`) sin caer silenciosamente en proveedores por omisión (`MemoryImageStorage` / `ConsoleEmailSender`).
3. **Restricciones de producción:** en `ENTORNO=produccion` se prohíbe `NIVEL_LOG=debug`, `IMAGE_STORAGE=memoria`, `EMAIL_SENDER=consola`, `SMTP_TLS=ninguno` y la ausencia de `TERMINOS_VERSION`, `TERMINOS_FECHA` o `CANAL_ARCO`.

## Inventario de artefactos

- [01_inventario_configuracion.csv](01_inventario_configuracion.csv) — Inventario clasificado de variables y datos de La Banca.
- [02_ambientes.csv](02_ambientes.csv) — Matriz comparativa `DEV` / `TEST` / `PROD`.
- [03_diagrama_variabilidad.mmd](03_diagrama_variabilidad.mmd) ([imagen PNG](03_diagrama_variabilidad.png)) — Flujo de configuración tipada, validación y selección de estrategias.
- [04_pruebas.csv](04_pruebas.csv) — Casos de prueba `TC-25-01` a `TC-25-06` vinculados a `pytest`.
- [05_matriz_trazabilidad.csv](05_matriz_trazabilidad.csv) — Matriz requisito–decisión–artefacto–prueba.
- [06_revision_por_pares.md](06_revision_por_pares.md) — Revisión cruzada con observaciones reproducibles y reflexión individual.
- [ADR-025.md](ADR-025.md) — Registro de decisión arquitectónica.

## Declaración de uso de IA

En este proyecto las herramientas de asistencia con inteligencia artificial se utilizaron únicamente como apoyo en la redacción y estructuración de archivos `README.md` y documentación técnica en Markdown del repositorio para agilizar el proceso. No se emplearon en la redacción de los documentos formales en formato Word (`.docx`) ni sustituyeron las decisiones de diseño e ingeniería del equipo.
