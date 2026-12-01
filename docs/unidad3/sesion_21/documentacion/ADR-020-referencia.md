> **Copia de referencia en S21.** Documento original en [../../sesion_20/ADR-020.md](../../sesion_20/ADR-020.md).

# ADR-020 · Estrategia de responsividad GUI para «La Banca»

- **Estado:** Propuesto (continuidad de [ADR-017](../../sesion_17/ADR-017.md), [ADR-018](../../sesion_18/ADR-018.md) y [ADR-019](../../sesion_19/ADR-019.md) sobre SRS v1.9).

## Contexto y requisitos (`RQ-UX` y `SRS v1.9`)

En la Sesión 19 se definió el recorrido completo de **La Banca** desde **Ahora** (`/feed`) hacia **Detalle** (`/publicaciones/{id}`), **Responder** (`/publicaciones/{id}/responder`) y **Publicar** (`/publicaciones/nueva`). Sin reglas responsivas adaptadas, mostrar en paralelo la bandeja de publicaciones, el panel de detalle y la barra horizontal de 4 secciones + cuenta produce compresión de texto, desbordamiento lateral a `320–390 CSS px` y colisión en la barra de navegación por debajo de `768 px`.

El diseño debe cumplir `RNF-USA-02` (utilizable desde `360 px` sin desplazamiento horizontal), `RNF-USA-07/08` (etiquetas visibles y operación por teclado), `WCAG 2.2 SC 1.4.10` (*Reflow* a `320 CSS px`), `SC 2.5.8` (objetivos mínimos) y `SC 3.2.6` (ayuda consistente), manteniendo coherencia funcional entre móvil y escritorio.

## Opciones evaluadas

- **Opción A · Reducir escala o ocultar el detalle en móvil:** Descartada porque incumple `RQ-UX-02` (el estudiante en móvil no podría leer la descripción completa ni responder sin perder contexto) y rompe el criterio de no ocultar funcionalidad esencial.
- **Opción B · Separar siempre el detalle en otra pantalla sin vista paralela en escritorio:** Válida en navegación multipágina, pero en pantallas anchas (`≥ 1024 px`) desaprovecha el espacio lateral y obliga al Perfil B a retroceder cada vez que compara dos actividades.
- **Opción C · Arquitectura *mobile-first* con apilamiento progresivo (elegida):** Base en una columna limpia para `320–767 px`, transición intermedia a `768–1023 px` con barra expandida y paneles apilados, y vista maestra–detalle en paralelo desde `1024 px`.

## Decisión y justificación

Se adopta la **Opción C** mediante CSS Grid y Flexbox sobre un único documento HTML semántico (`index.html`), sin duplicar contenido ni depender de eventos `hover`. Las tarjetas de publicación mantienen color + texto por tipo (*Actividad*, *Necesito*, *Ofrezco*) y distinguen `Tu publicación` con acciones de cierre seguro (`RF-PUB-08`, `RF-FED-12`).

## Puntos de cambio elegidos y evidencia de colisión

Los *breakpoints* se definieron observando dónde colisiona el contenido real, no por marcas de teléfonos:
1. **`520 px` (`@media (min-width: 520px)`):** Por debajo de `520 px`, las tres tarjetas de resumen (`.stats`) comprimen los textos «Plazos vigentes» y «24 h aviso · 24 h chat»; debajo de ese umbral se muestran en 1 columna y desde `520 px` pasan a 3 columnas (`repeat(3, minmax(0, 1fr))`).
2. **`768 px` (`@media (min-width: 768px)`):** Por debajo de `768 px`, la barra superior con 4 enlaces, la insignia `1 nuevo`, `@ana_demo` y `Cerrar sesión` se parte en varias líneas; por ello hasta `767 px` se muestra el botón `#menuToggle` (`44×44 px`, `aria-controls="nav"`, `aria-expanded` dinámico y cierre con `Escape`), mientras que desde `768 px` la barra se expande en fila y el botón `+ Publicar un aviso` pasa a la derecha del encabezado.
3. **`1024 px` (`@media (min-width: 1024px)`):** Entre `768` y `1023 px`, dividir la bandeja y el detalle en dos columnas reduce el panel lateral por debajo de `320 px` y comprime el área de respuesta; por ello `.body-grid` permanece apilado hasta `1023 px` y adopta `minmax(0, 1.35fr) minmax(360px, 1fr)` recién a partir de `1024 px`.

## Prioridades de contenido móvil

1. **P1 (arriba de los primeros `600 px`):** Encabezado **Ahora** y botón primario **+ Publicar un aviso** al `100 %` de ancho (`min-height: 44 px`).
2. **P2 (flujo principal):** Filtro por tipo (`Todos / Actividad / Necesito / Ofrezco` + `Ver todos`), lista de avisos y panel de **Detalle** completo debajo.
3. **P3 (apoyo compacto):** Resumen de avisos visibles, cupo (`n de 3`) y recordatorio de plazos de `24 h`, seguido del pie consistente (`Términos` y `Ayuda`).

## Precisión normativa (WCAG 2.2)

- **Reflow (`SC 1.4.10`, AA):** Verificado a `320 CSS px` con `scrollWidth === clientWidth === 320` (`overflowX: false`).
- **Tamaño de objetivos (`SC 2.5.8`, AA vs. `SC 2.5.5`, AAA):** El mínimo normativo de `SC 2.5.8` (AA) es `24 × 24 CSS px` (o excepción por espaciado). En el prototipo todos los controles miden al menos `36 px` de alto (enlaces del pie) y los botones, campos e ítems del menú alcanzan `≥ 44 CSS px` como meta ergonómica del taller (alineada a `SC 2.5.5` AAA), sin afirmar conformidad total WCAG de todo el producto por probar únicamente estos criterios.

## Consecuencias y limitaciones

- **Consecuencias positivas:** Cero desplazamiento horizontal en todo el rango `320–1280 px`, mismo flujo y textos en móvil y escritorio, y componentes listos para estilizar en alta fidelidad en S21.
- **Limitaciones:** El prototipo opera con datos simulados en memoria (`app.js`, sin servidor ni persistencia), y las pruebas se ejecutaron en Chromium DevTools/CDP; queda pendiente validar en navegadores reales de Android/iOS (`RNF-COM-01`).

## Evidencias

- Prototipo ejecutable: [index.html](../../sesion_20/index.html), [style.css](../../sesion_20/style.css), [app.js](../../sesion_20/app.js) y [README.md](../../sesion_20/README.md).
- Capturas verificadas: [mobile_320.png](../../sesion_20/capturas/mobile_320.png), [mobile_360.png](../../sesion_20/capturas/mobile_360.png), [mobile_390.png](../../sesion_20/capturas/mobile_390.png), [mobile_390_menu.png](../../sesion_20/capturas/mobile_390_menu.png), [tablet_768.png](../../sesion_20/capturas/tablet_768.png) y [desktop_1280.png](../../sesion_20/capturas/desktop_1280.png).
- Matrices y lámina: [reglas_grilla_y_breakpoints.csv](../../sesion_20/reglas_grilla_y_breakpoints.csv), [matriz_pruebas.csv](../../sesion_20/matriz_pruebas.csv), [matriz_trazabilidad.csv](../../sesion_20/matriz_trazabilidad.csv) y [lamina_responsividad_s20.pdf](../../sesion_20/lamina_responsividad_s20.pdf).
