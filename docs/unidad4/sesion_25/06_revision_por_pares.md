# Ficha de revisión por pares · Sesión 25

**Fecha:** 13 de diciembre de 2026  
**Equipo:** Grupo 6 — La Banca  
**Revisor:** Javier Orneta (revisión cruzada sobre cambios de Estrada Irazabal y Checya Rosas)

| Aspecto revisado | Cumple (S/N) | Observación verificable | Acción / archivo |
| --- | :---: | --- | --- |
| Tipos y rangos | S | `CATALOGO_PARAMETROS` define rango entero (`1..10`, `1..60`, `1..30`, `1..72`) y conserva el último válido ante error (`RF-CFG-09`). | Verificado en `app/shared/config/provider.py` |
| DEV / TEST / PROD | S | Se bloquea `NIVEL_LOG=debug`, `IMAGE_STORAGE=memoria` y `EMAIL_SENDER=consola` en `produccion`; se añadió rechazo *fail-fast* ante selectores inválidos en `DEV`/`TEST`. | `app/shared/config/provider.py`, `scripts/verificar_produccion.py` |
| No hay secretos | S | `.env.example` usa valores marcadores sin credenciales reales; `verificar_produccion.py` nunca imprime valores secretos en consola. | `.env.example`, `tests/scripts/test_verificar_produccion.py` |
| Pruebas ejecutables | S | `pytest` ejecuta `TC-25-01` a `TC-25-06` en verde sin dependencias de red ni Docker. | `tests/shared/test_unidad4_s25_s30.py` |
| Trazabilidad completa | S | Cada requisito `RF-25-01` y `RNF-25-02..05` enlaza decisión `ADR-025`, módulo y caso de prueba. | [05_matriz_trazabilidad.csv](05_matriz_trazabilidad.csv) |

## Reflexión individual

**Pregunta:** *¿Qué parámetro o punto de variación tiene mayor impacto en el mantenimiento futuro y por qué?*

El punto de variación `IMAGE_STORAGE` (`MemoryImageStorage` vs `S3ImageStorage`) junto con la selección de contratos en `ContenedorDependencias` tiene el mayor impacto, porque desacopla completamente las operaciones de archivos (publicaciones, fotos de perfil, documentos y retención de reportes) del proveedor concreto (MinIO local, Cloudflare R2 o AWS S3). Al contar además con validación *fail-fast* al arrancar, cualquier error de configuración en un cambio de proveedor se detecta antes de atender tráfico real y sin modificar una sola línea de los casos de uso.
