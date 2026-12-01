# Recorrido de tareas T1–T3 con ejecución automatizada · 2026-12-01
Ejecutado con Chromium automatizado (`1280 × 900`), con las mismas tareas de la ficha, sobre `prototipo_original/` (S21) y `prototipo_corregido/`. **No es una prueba con participantes**: no mide comprensión, dudas ni tiempos humanos. Los tiempos (centésimas de segundo) son de ejecución del script y no son comparables con los de una persona; la métrica útil es el número de acciones y si se cumple el criterio.

| Tarea | Prototipo original | Prototipo corregido |
| --- | --- | --- |
| T1 Publicar un aviso (con un envío vacío antes) | **Cumple.** 7 acciones. Enviar vacío muestra 3 errores (`6–80`/`10–500`), pero el foco queda en el botón; "Ver publicación" abre el listado, no el aviso | **Cumple.** 7 acciones. Enviar vacío muestra 3 errores alineados al SRS (`1–80`/`1–500`) y el foco pasa al primer campo con error (`kind`); "Ver publicación" abre el detalle del aviso creado |
| T2 Vigencia, tiempo restante y vencimiento | **No cumple.** 1 acción. Muestra la vigencia de 24 h y "18 h 20 min", pero no fecha ni hora de vencimiento | **Cumple.** 1 acción. Muestra "Vigencia 24 h desde su creación", "18 h 20 min" y "Vence 1 dic. 2026, 4:20 a. m." |
| T3 Cambiar el idioma | **No cumple.** 0 acciones. No existe control de idioma; el documento queda en `lang="es"` | **Cumple.** 1 acción. `lang="en-US"`, "Time left 18 hr 20 min", "Expires Dec 1, 2026, 4:20 AM" y control de adjunto en inglés |
| T1 solo con teclado | Cumple (Tab, Espacio y Enter) | Cumple (Tab, Espacio y Enter; menú móvil operable con `Escape`) |
| Errores de JavaScript | Ninguno | Ninguno |

**Relación con los hallazgos:** T2 original → H-04; T3 original → H-01; foco tras el error → H-05; rangos `1–80`/`1–500` → H-06; "Ver publicación" al listado → H-11.

**Límites:** el script conoce la interfaz, por lo que no detecta confusiones de lectura, vocabulario poco claro ni dudas de una persona. Esos datos salen de la prueba con participantes (`02_prueba_usabilidad.csv`).
