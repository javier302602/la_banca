# Revisión por pares y reproducibilidad · Sesión 30 (PI4)

**Fecha:** 13 de diciembre de 2026  
**Equipo:** Grupo 6 — La Banca  
**Revisor:** Javier Orneta y Checya Rosas (verificación cruzada sobre paquete PI4 e integración CI preparada por Estrada Irazabal)  
**Versión revisada:** `v2.7.0`

| Verificación (Guía S30 §7) | Sí/No | Evidencia o incidencia observada |
| --- | :---: | --- |
| El `README` permite instalar e iniciar desde carpeta limpia | Sí | Comprobado al clonar limpio `la_banca`, recrear `.venv`, instalar `requirements-dev.txt` y ejecutar `pytest` en `Python 3.14.8` con `0` fallos. |
| Existe un flujo real con resultado visible de GUI a BD | Sí | Flujo `CU-05 → CU-08` trazado en [trazabilidad.csv](trazabilidad.csv) y verificado en `tests/e2e/test_flujo_completo.py`. |
| El dato permanece tras reinicio / nueva conexión | Sí | Verificado contra MongoDB `rs0` en `tests/e2e/` y respaldos GPG en `tests/despliegue/test_respaldo_restauracion.py` (ejecución automatizada en job `integracion-mongo` de CI). |
| Una solicitud inválida se rechaza y no persiste | Sí | `TC-02` (`422`), `T4` (`409` idempotencia) y `T5` (`503` sin detalles internos) verificados en `tests/shared/test_unidad4_s25_s30.py`. |
| Los nombres coinciden entre GUI, API y BD | Sí | Mapeo documentado en `app/shared/db/mapeo.py` y verificado en `docs/unidad4/sesion_29/02_contratos_y_validacion_3_niveles.csv`. |
| No existen claves reales ni datos sensibles | Sí | `.env` fuera de git; `.env.example` verificado por `test_env_example_completo`; `verificar_produccion.py` oculta claves. |

## Observación detectada y corrección aplicada

- **Hallazgo inicial:** El repositorio no contaba con workflow de pruebas continuas en GitHub Actions ni cobertura `$jsonSchema` sobre las 9 colecciones auxiliares (`sessions`, `system_parameters`, `reactions`, `live_locations`, `videocall_*`, `counters`).
- **Corrección registrada en `v2.7.0`:** Se implementaron los 9 validadores faltantes en `app/shared/db/mongo.py` (alcanzando 19/19), se agregaron guardas AST en `tests/shared/test_arquitectura.py` y se creó [.github/workflows/ci.yml](../../../.github/workflows/ci.yml).
