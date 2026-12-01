# La Banca — Entregable Sesión 17

Evaluación heurística (Nielsen), decisiones de Gestalt y rediseño de la portada de **La Banca** (FIIS–UNAS · IS040603, Unidad III).

## Contenido del paquete
- [01_diagnostico_gui.docx](01_diagnostico_gui.docx): diagnóstico por zonas (A/B/C), hallazgos `F-01` a `F-06` con severidad `0–4` y 3 decisiones de Gestalt.
- [02_matriz_heuristicas.csv](02_matriz_heuristicas.csv): evaluación de las 10 heurísticas de Nielsen (`H1`–`H10`) sobre la portada.
- [03_wireframe_gui.pdf](03_wireframe_gui.pdf): comparativa visual (portada original, portada rediseñada y continuidad hacia Ahora / Publicar / Confirmar).
- [04_trazabilidad_gui.csv](04_trazabilidad_gui.csv): trazabilidad de requisitos/hallazgos → decisión de interfaz → evidencia.
- [05_revision_por_pares.md](05_revision_por_pares.md): registro de revisión por pares.
- [ADR-017.md](ADR-017.md): decisión arquitectónica de diseño de la portada y continuidad visual.

## Alineación con `la_banca` (v2.2)
Las decisiones `F-01` a `F-06` (titular «Entre clases también hay planes», acción principal única sin duplicar en cabecera, ejemplos informativos uniformes, ícono neutral en «Necesito» y reglas de 24 h agrupadas) están implementadas y verificadas automáticamente en `tests/web/test_unidad3_portada.py`.
