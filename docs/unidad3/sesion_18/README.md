# La Banca — Entregable Sesión 18

Diseño centrado en tareas, estados de interfaz, prevención de errores y accesibilidad del flujo **Publicar** de **La Banca** (FIIS–UNAS · IS040603, Unidad III).

## Contenido del paquete
- [01_ficha_de_interaccion.pdf](01_ficha_de_interaccion.pdf): perfiles de usuario (A/B) y tareas críticas.
- [02_matriz_estados_gui.csv](02_matriz_estados_gui.csv): estados de interfaz (vacío, editando, inválido, enviando, fallo, límite alcanzado, éxito y consulta).
- [03_mensajes_y_prevencion.csv](03_mensajes_y_prevencion.csv): mensajes exactos de validación (`RF-PUB-03` título `1–80`, `RF-PUB-04` descripción `1–500`), prevención de descarte y cupo de 3 publicaciones.
- [03_wireframes_estados.pdf](03_wireframes_estados.pdf): wireframes de estados del flujo (se conserva el nombre original por referencia en `06_revision_por_pares.md` y paridad con `docs/unidad3/sesion_18/`).
- [04_checklist_accesibilidad.csv](04_checklist_accesibilidad.csv): verificación inicial de accesibilidad WCAG.
- [05_trazabilidad_gui.csv](05_trazabilidad_gui.csv): matriz de trazabilidad del flujo de publicación.
- [06_revision_por_pares.md](06_revision_por_pares.md): revisión por pares.
- [ADR-018.md](ADR-018.md): decisión de estados, validación y prevención de errores.

## Alineación con `la_banca` (v2.2)
Las reglas de S18 (validación `1–80`/`1–500`, código correlativo `LB-001`, conservación de borrador, advertencia de cupo y confirmación de cierre) están implementadas y verificadas en `tests/e2e/navegador/test_unidad3_publicar.py`.
