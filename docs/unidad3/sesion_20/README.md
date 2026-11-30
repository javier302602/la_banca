# Sesión 20 · Responsividad y adaptación móvil — La Banca

Entrega académica de la Unidad III (IS040603 · FIIS–UNAS) sobre el flujo crítico **Ahora → Detalle → Responder / Publicar** de **La Banca (SRS v1.9)**, en continuidad con [Sesión 17](../sesion_17), [Sesión 18](../sesion_18) y [Sesión 19](../sesion_19).

## Cómo reproducir el prototipo y las pruebas

1. Abrir [index.html](index.html) directamente en Chrome, Firefox o Edge (sin servidor ni dependencias externas; utiliza datos simulados en memoria).
2. Abrir **DevTools → Barra de dispositivos (Responsive)** y comprobar los anchos **320, 360, 390, 768 y 1280 CSS px**:
   - Verificar que no exista desplazamiento lateral (`document.documentElement.scrollWidth <= document.documentElement.clientWidth`).
   - En `390 px`, pulsar el botón **Menú** y confirmar que `aria-expanded` cambia de `"false"` a `"true"`, y que la tecla `Escape` cierra el menú devolviendo el foco al botón.
3. Probar la interacción con teclado (`Tab`, `Shift+Tab`, `Enter`):
   - Filtrar *Ahora* por **Actividad**, seleccionar **«Repaso de derivadas»** y validar el formulario *Responder*.
   - Seleccionar **«Apuntes limpios de Cálculo I»** (`Tu publicación`) para comprobar que se ocultan *Responder/Reportar* (`RF-FED-12`) y se ofrece **Cerrar publicación** con confirmación del título.
   - Pulsar **+ Publicar un aviso**, probar un envío vacío (conserva datos y enfoca el primer error) y publicar un aviso válido.

## Entregables incluidos

- **Prototipo responsivo:** [index.html](index.html), [style.css](style.css), [app.js](app.js).
- **Capturas verificadas:** [mobile_320.png](capturas/mobile_320.png), [mobile_360.png](capturas/mobile_360.png), [mobile_390.png](capturas/mobile_390.png), [mobile_390_menu.png](capturas/mobile_390_menu.png), [tablet_768.png](capturas/tablet_768.png) y [desktop_1280.png](capturas/desktop_1280.png).
- **Matrices y documentación:** [reglas_grilla_y_breakpoints.csv](reglas_grilla_y_breakpoints.csv), [matriz_pruebas.csv](matriz_pruebas.csv), [matriz_trazabilidad.csv](matriz_trazabilidad.csv), [ADR-020.md](ADR-020.md), [revision_pares.csv](revision_pares.csv), [revision_por_pares.md](revision_por_pares.md).
- **Lámina visual PDF:** [lamina_responsividad_s20.pdf](lamina_responsividad_s20.pdf) (3 páginas).
