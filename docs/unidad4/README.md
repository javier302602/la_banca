# Unidad IV · Diseño de Aplicación (`S25`–`S30`) · La Banca (`v2.7.0`)

Paquete completo de artefactos de arquitectura, contratos, mantenibilidad, patrones de diseño, organización de paquetes y prueba de concepto transversal (PI4) aplicado al sistema **La Banca** (`Universidad Nacional Agraria de la Selva — FIIS`, curso *Diseño Detallado de Software*).

## Estructura de entregables

| Carpeta / Archivo | Sesión | Contenido principal | Decisión |
| --- | :---: | --- | --- |
| [sesion_25](sesion_25/README.md) | S25 | Inventario de configuración/secretos/datos, matriz `DEV`/`TEST`/`PROD`, diagrama de variabilidad, pruebas y revisión por pares | [ADR-025](sesion_25/ADR-025.md) |
| [sesion_26](sesion_26/README.md) | S26 | Contrato OpenAPI 3.1 (`POST /api/publicaciones` con `Idempotency-Key`), soporte RFC 9457, manejo `503` sin filtración, matriz de errores, diagramas de componentes y secuencias | [ADR-026](sesion_26/ADR-026.md) |
| [sesion_27](sesion_27/README.md) | S27 | Diagnóstico de mantenibilidad y *code smells*, refactorización de `crear_indices` y segregación de contratos (`Protocol`), comparativa antes/después | [ADR-027](sesion_27/ADR-027.md) |
| [sesion_28](sesion_28/README.md) | S28 | Comparación de alternativas y catálogo GoF (`Strategy`, `Adapter`, `Factory/Contenedor`, `Chain of Responsibility`), eliminación de singletons globales mutables | [ADR-028](sesion_28/ADR-028.md) |
| [sesion_29](sesion_29/README.md) | S29 | Árbol de paquetes híbrido (*vertical slices* `m01`–`m09` + dominio compartido), validación en 3 niveles, mapeo DTO↔Entidad y guardas AST | [ADR-029](sesion_29/ADR-029.md) |
| [sesion_30](sesion_30/README.md) | S30 (PI4) | Prueba de concepto transversal GUI → HTTP → Handler → Dominio → MongoDB/MinIO, checklist `E01`–`E06`, trazabilidad E2E y CI en `.github/workflows/ci.yml` | [ADR-030](sesion_30/ADR-030.md) |
| [trazabilidad_implementacion.csv](trazabilidad_implementacion.csv) | S25–S30 | Trazabilidad automatizada y verificada por [tests/shared/test_unidad4_trazabilidad.py](../../tests/shared/test_unidad4_trazabilidad.py) | `ADR-025`–`030` |

## Verificación automatizada

```powershell
pytest -v tests/shared/test_arquitectura.py tests/shared/test_unidad4_s25_s30.py tests/shared/test_unidad4_trazabilidad.py
```

## Declaración de uso de IA

En este proyecto las herramientas de asistencia con inteligencia artificial se utilizaron únicamente como apoyo en la redacción y estructuración de archivos `README.md` y documentación técnica en Markdown del repositorio para agilizar el proceso. No se emplearon en la redacción de los documentos formales en formato Word (`.docx`) ni sustituyeron las decisiones de diseño e ingeniería del equipo.
