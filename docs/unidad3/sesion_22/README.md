# Entrega S22 · La Banca (usabilidad y localización)

- `prototipo_original/`: La Banca S21 sin cambios (línea base de la inspección).
- `prototipo_corregido/`: abrir `index.html`. Incluye selector `es-PE` / `en-US`, validaciones alineadas al SRS v1.9 y `la_banca` (`1–80` / `1–500`), control de adjunto localizado, contraste AA verificado en modo claro y oscuro, y correcciones `H-01` a `H-12`.
- `01_hallazgos_heuristicos.csv`: inspección heurística (12 hallazgos `H-01` a `H-12` con severidad y estado).
- `02_prueba_usabilidad.csv` y `ficha_tareas_prueba.md`: registro de tareas T1–T3 (separando explícitamente recorridos automatizados y participantes humanos `P01`/`P02`).
- `03_localizacion.csv`: verificación de `es-PE` y `en-US` con `Intl` y justificación de no aplicabilidad de moneda (`PEN`).
- `04_trazabilidad.csv`: cadena requisito → problema → decisión → componente → prueba → evidencia.
- `05_revisor_pares.csv`: lista de verificación de revisión por pares según la rúbrica S22.
- `06_pruebas_tareas_automatizadas.csv`, `pruebas_automaticas.md` y `pruebas_tareas_automatizadas.md`: verificación automatizada con Chromium sobre ambos prototipos (no sustituyen participantes humanos).
- `ADR-023.md`: decisión de estrategia de usabilidad y localización y su aplicación en la app real (v2.3.0). Es ADR-023 porque el ADR-022 del repositorio es el mapa del sitio v2.1.
- `evidencias/`: capturas `antes_*` y `despues_*` (`es-PE`, `en-US` y móvil `375 px`).
