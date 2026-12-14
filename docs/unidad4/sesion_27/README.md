# Sesión 27 · Mantenibilidad, cohesión, complejidad y Clean Code

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-027](ADR-027.md)

## Diagnóstico y refactorización aplicada

Durante la auditoría del código `v2.6.0` se identificaron tres focos reales de deuda estructural en `app/shared/`:

1. **`app/shared/db/mongo.py` (`crear_indices`):** concentraba 75 líneas creando validadores de solo 10 de las 19 colecciones y definiendo ~30 índices en un único bloque. En `v2.7.0` se extrajeron `validadores_esquema()` (19/19 colecciones), `_asegurar_colecciones()`, `_indices_acceso()`, `_indices_publicaciones_y_chat()` y `_indices_tiempo_real_y_moderacion()`, reduciendo `crear_indices()` a 5 líneas de orquestación clara.
2. **`app/shared/domain/contracts.py` y `cu05`/`cu29`/`cu30`/`cu31`:** `IAccountRepository` (27 métodos) e `IAdminRepository` (20 métodos) mostraban interfaces anchas, y los nuevos colaboradores sociales (`MongoBloqueos`, `MongoMediosBloqueados`, `MongoDuplicadosPublicacion`, `MongoIntentosCambio`, `FiltroAutomatico`) carecían de contrato explícito. Se segregaron 12 `@runtime_checkable` `Protocol` cohesivos (`ISP` / `DIP`).
3. **`app/features/m09_admin/cu28_filtro_automatico/handler.py`:** importaba directamente `MongoFiltroRepository` desde `.repository` para anotar su constructor; se reemplazó por `IFiltroReportesRepository`.

## Respuestas a las preguntas de razonamiento (Guía S27)

1. **¿Extraer funciones/contratos mejora siempre la mantenibilidad? ¿Qué costo introduce?** No siempre: separar sin un eje de cambio real dispersa el flujo. Introduce el costo de mantener más símbolos/archivos; por ello en `mongo.py` se agrupó por subdominio funcional (acceso, publicaciones/chat, tiempo real/moderación) y se usaron `Protocol` estructurales que no rompen fakes existentes.
2. **¿Qué diferencia hay entre modificar una regla y refactorizar?** Modificar una regla cambia el comportamiento observable (ej. cambiar `DURACION_PUBLICACION`); refactorizar preserva exactamente el comportamiento externo e índices MongoDB mientras mejora la cohesión interna.
3. **¿Qué métricas aportan evidencia y por qué no basta una cifra aislada?** Líneas por función (`crear_indices`: 75 → 5), cobertura de validadores `$jsonSchema` (`10/19` → `19/19`), ausencia de ciclos (`0`) y tests de paridad/regresión; una métrica aislada (como líneas de código o número de pruebas) puede engañar si las funciones pierden cohesión o no verifican casos borde.

## Artefactos

- [01_diagnostico_mantenibilidad.csv](01_diagnostico_mantenibilidad.csv)
- [diagrama_componentes.mmd](diagrama_componentes.mmd) ([imagen PNG](diagrama_componentes.png))
- [matriz_antes_despues.csv](matriz_antes_despues.csv)
- [trazabilidad.csv](trazabilidad.csv)
- [revision_por_pares.md](revision_por_pares.md)
- [ADR-027.md](ADR-027.md)
