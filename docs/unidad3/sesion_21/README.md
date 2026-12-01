# La Banca — Entregable Sesión 21

## Objetivo
Prototipo de alta fidelidad y biblioteca visual mínima para el flujo **Ahora → Detalle → Publicar**, en continuidad con las Sesiones 19 y 20.

## Cómo ejecutar
1. Abrir `prototipo/index.html` en Chrome, Edge o Firefox (sin servidor ni dependencias externas).
2. Recorrer el flujo principal desde **Ahora**: seleccionar una tarjeta, consultar el detalle y publicar un aviso.
3. Verificar la adaptación responsiva en DevTools a `320`, `360`, `390`, `768` y `1280` CSS px.

## Interacciones incluidas
- Selección de tarjetas y filtro por tipo (`Necesito`, `Ofrezco`, `Actividad`).
- Vista independiente de detalle y panel lateral en escritorio.
- Formulario de publicación con validación de tipo, título y descripción.
- Ruta cancelar y pantalla de confirmación de publicación.
- Mensajes de feedback, menú móvil, tema oscuro y navegación por teclado.
- Datos de demostración locales en memoria.

## Estructura del entregable
- `prototipo/`: `index.html`, `styles.css` y `app.js` (conservado intacto como línea base `prototipo_original/` para la auditoría de la Sesión 22).
- `documentacion/tokens.csv`: tokens visuales y verificación de contraste WCAG (CSV estándar separado por coma).
- `documentacion/componentes.csv`: inventario de componentes, variantes, estados y evidencias.
- `documentacion/pruebas.csv`: matriz de pruebas `TP-01` a `TP-10` con resultado observado, evidencia y estado.
- `documentacion/matriz_trazabilidad.csv`: trazabilidad `RQ-UX-01..06` → SRS/S19 → componente → pantalla → prueba → evidencia.
- `documentacion/requisitos-y-wireflow.md`: requisitos de interacción y flujo principal/alternativo.
- `documentacion/ADR-021.md`: decisión del sistema visual y notas de alineación con S20 y `la_banca` v2.2.
- `documentacion/ADR-019-referencia.md` y `documentacion/ADR-020-referencia.md`: copias de referencia con enlaces relativos corregidos.
- `documentacion/revision_pares.csv` y `documentacion/revision_por_pares.md`: revisión por pares según la rúbrica de S21.
- `evidencias/Capturas/Pantallas/`: cinco evidencias funcionales `EV-01` a `EV-05`.
- `evidencias/Capturas/Responsive/`: nueve capturas en `Desktop_1280/`, `Tablet_768/` y `Movil_390/`.

## Relación con S19, S20, S22 y el repositorio `la_banca`
S19 aporta inventario, rutas y wireflow; S20 aporta el prototipo responsivo y la paleta base; S21 concreta las tres pantallas en alta fidelidad; S22 toma `prototipo/` sin cambios como línea base para la evaluación heurística, correcciones de accesibilidad y localización (`es-PE`/`en-US`). En el repositorio `la_banca` v2.2, las decisiones de S21 se integraron manteniendo `16 px` de texto base y cortes `520/768/1024 px`.

## Límites
Los datos viven solo en memoria del navegador. No hay conexión a FastAPI, MongoDB, autenticación ni mensajería real. El selector de adjunto es únicamente un control visual de demostración.
