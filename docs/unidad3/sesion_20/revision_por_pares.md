# Registro de revisión por pares · Sesión 20

**Fecha** · 28 de noviembre de 2026  
**Revisor** · grupo  
**Material revisado** · Prototipo responsivo ([index.html](index.html), [style.css](style.css), [app.js](app.js)), 6 capturas en [capturas](capturas), matrices CSV, [ADR-020.md](ADR-020.md) y [lamina_responsividad_s20.pdf](lamina_responsividad_s20.pdf).

| Pregunta de la guía S20 | Estado | Resultado observado | Mejora aplicada |
|---|---|---|---|
| ¿Permanece accesible la acción principal? | Sí | En `320–767 px`, `+ Publicar un aviso` aparece arriba a `100 %` de ancho (`44 px` de alto); desde `768 px` se alinea junto al título `Ahora`. | Se enlazó también la opción `Publicar` del menú móvil al formulario desplegable llevando el foco al primer campo. |
| ¿Se conserva el detalle completo del aviso? | Sí | El panel *Detalle* permanece visible en todos los anchos (en paralelo a `1280 px` y apilado bajo la bandeja en `≤ 1023 px`) sin depender de `hover`. | Se incluyeron las acciones diferenciadas (`Responder` / `Reportar` vs. `Cerrar publicación` con confirmación de título). |
| ¿No existe desplazamiento lateral injustificado? | Sí | En Chromium CDP (`320`, `360`, `390`, `768` y `1280 CSS px`) se comprobó `scrollWidth == clientWidth` (`overflowX = false`). | Se añadió el punto de cambio en `520 px` para apilar `.stats` en `1` columna bajo `520 px` y evitar compresión en `320 px`. |
| ¿Se puede usar teclado y menú? | Sí | *Skip-link*, foco visible `:focus-visible`, menú móvil con `aria-controls="nav"`, `aria-expanded` dinámico y cierre con `Escape`. | Se garantizó altura `≥ 44 px` en controles principales y `36 px` en enlaces del pie (`≥ 24×24 px` de WCAG 2.5.8). |
| ¿Las variantes comparten términos y estados? | Sí | Vocabulario idéntico a S17–S19 (*Ahora*, *Repaso de derivadas*, *Tu publicación*, *Cerrar publicación* vs. *Cerrar sesión*, *Términos* y *Ayuda*). | Se deja constancia de que las pruebas se ejecutaron en Chromium emulado; la prueba en teléfonos físicos queda para verificación posterior (`RNF-COM-01`). |
