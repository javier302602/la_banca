# Requisitos, flujo y trazabilidad - Sesion 21

## Base heredada
- S19: inventario, mapa del sitio, escenarios, rutas, flujo de registro, puntos de interaccion y wireflow GUI-00 a GUI-08.
- S20: prototipo responsivo `index.html`, `style.css`, `app.js`, capturas 320/360/390/768/1280 px y ADR-020.
- S21: convertir los insumos anteriores en tres pantallas conectadas de alta fidelidad, variantes desktop/movil, biblioteca visual minima, matriz de pruebas y ADR-021.

## Alcance de pantallas
1. GUI-01 Ahora: listado, filtro, tarjetas, seleccion y resumen de detalle.
2. GUI-02 Detalle: tipo, titulo, autor, descripcion, vigencia y acciones disponibles.
3. GUI-03 Publicar: tipo, titulo, descripcion, adjunto opcional, validacion, cancelar y exito.

## Requisitos de interaccion
- RQ-UX-01: seleccionar una publicacion actualiza el detalle.
- RQ-UX-02: el detalle comunica tipo, autor, descripcion y vigencia.
- RQ-UX-03: el formulario valida entradas y comunica el resultado.
- RQ-UX-04: el flujo puede operarse con teclado y foco visible.
- RQ-UX-05: el diseno se adapta a desktop y movil.
- RQ-UX-06: cancelar no genera una publicacion.

## Flujo principal
Ahora -> seleccionar tarjeta -> consultar detalle -> Publicar -> completar formulario -> validar -> confirmacion -> volver a Ahora y ver la nueva tarjeta.

## Rutas alternativas
- Formulario invalido -> errores junto a campos -> corregir.
- Cancelar -> regresar a Ahora sin crear registro.
- Cupo completo -> informar limite de 3 publicaciones activas.
- Publicacion propia -> ocultar responder/reportar y permitir cierre simulado.

## Limites
Este paquete es un prototipo HTML/CSS/JS con datos locales. No se conecta al backend ni guarda cambios persistentes.
