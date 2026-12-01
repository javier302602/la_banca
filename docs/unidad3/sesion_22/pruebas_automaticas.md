# Pruebas automáticas del prototipo corregido · 2026-12-01
Ejecutadas con Chromium automatizado sobre `prototipo_corregido/index.html` (actualización de verificación tras alinear validaciones `1–80`/`1–500`, localizar el control de adjunto y corregir contraste en modo oscuro). **No son una prueba con participantes.**

| Prueba | Resultado observado | Cumple |
| --- | --- | --- |
| es-PE: lang y textos | `lang="es-PE"`; "4 resultados"; cupo "1 de 3"; `aria-current="page"` en Ahora | S |
| en-US: lang y textos | `lang="en-US"`; "4 results"; "Time left 23 hr 59 min"; "Expires Dec 1, 2026, 9:59 AM" | S |
| Plural al filtrar por Necesito | "1 resultado" (es-PE) y "1 result" (en-US) | S |
| Formulario vacío (es-PE) | Los 3 errores nombran su campo con rangos SRS (`1 y 80`, `1 y 500`); foco en `kind`; `aria-invalid="true"` | S |
| Cambio de idioma con errores visibles | Los errores se traducen a en-US (`1 to 80`, `1 to 500`) | S |
| Control de adjunto localizado | "Elegir archivo / Ningún archivo seleccionado" (es-PE) y "Choose file / No file chosen" (en-US) | S |
| Etiquetas asociadas y fieldset | Todos los `label for` apuntan a un `id` existente; hay `fieldset` con `legend` | S |
| Publicar solo con teclado | Completado; muestra la confirmación con el título y «Ver publicación» abre el detalle | S |
| Confirmación al cambiar a en-US | Se traduce en vivo | S |
| Cupo tras publicar | "2 de 3" con 5 avisos visibles | S |
| Mis publicaciones | Lista 2 avisos propios con vencimiento | S |
| Insignia de Mis chats | Se oculta tras abrir la sección | S |
| Contraste de texto (claro y oscuro, 1280 px) | **0 fallos** por debajo de 4.5:1 en Ahora y Publicar (incluyendo errores, enlace activo, botón volver, asteriscos `*` y caja de cupo en modo oscuro) | S |
| Desborde horizontal (`320`, `375`, `390`, `768`, `1280` px) | No hay (`scrollWidth <= clientWidth` en Ahora y Publicar) | S |
| Menú móvil (375 px) | `aria-expanded` pasa a `"true"` al abrir y a `"false"` al pulsar `Escape` (devolviendo foco a `#menuBtn`) o al navegar | S |
| Errores de JavaScript en todo el recorrido | Ninguno (`Runtime.exceptionThrown = []`) | S |

**Línea base (`prototipo_original/`, mismo método):** sin selector de idioma, "1 resultados", cupo fijo "1 de 3" con 5 avisos, validación `6–80`/`10–500` no alineada al SRS v1.9, errores sin `role` ni `aria-describedby`, `label for="kind"` sin destino, "Mis publicaciones" vacío, insignia "1 nuevo" persistente y fallos de contraste en tema oscuro (`.eyebrow` `2.42:1`, `.skip` `1.92:1`, entre otros).

**Límites:** no sustituye pruebas con lector de pantalla real, contraste de bordes no textuales o placeholders, ni la comprensión de una persona (cubierta por `02_prueba_usabilidad.csv` y `ficha_tareas_prueba.md`).
