# La Banca - Entregable Sesion 21

## Objetivo
Prototipo de alta fidelidad y componentes GUI para el flujo Ahora -> Detalle -> Publicar, en continuidad con S19 y S20.

## Ejecutar
1. Descomprimir el paquete.
2. Abrir `prototipo/index.html` en Chrome, Edge o Firefox.
3. Probar el flujo desde Ahora: seleccionar una tarjeta, abrir el detalle y crear una publicacion.
4. Para responsive, usar DevTools con 320, 360, 390, 768 y 1280 CSS px.

## Interacciones incluidas
- Seleccion de tarjetas y filtro por tipo.
- Vista independiente de detalle.
- Formulario con validacion de tipo, titulo y descripcion.
- Ruta cancelar y confirmacion de publicacion.
- Mensajes de feedback, menu movil, tema oscuro y foco de teclado.
- Datos de demostracion locales.

## Estructura
- `prototipo/`: HTML, CSS y JavaScript del prototipo.
- `documentacion/tokens.csv`: tokens visuales en CSV separado por punto y coma.
- `documentacion/componentes.csv`: inventario de componentes y estados.
- `documentacion/pruebas.csv`: matriz de pruebas.
- `documentacion/ADR-021.md`: decision del sistema visual.
- `documentacion/requisitos-y-wireflow.md`: requisitos y flujo.
- `evidencias/Capturas/Pantallas/`: cinco evidencias funcionales EV-01 a EV-05.
- `evidencias/Capturas/Responsive/Desktop_1280/`: tres pantallas en escritorio.
- `evidencias/Capturas/Responsive/Tablet_768/`: tres pantallas en tablet.
- `evidencias/Capturas/Responsive/Movil_390/`: tres pantallas en movil.

## Relacion con S19 y S20
S19 aporta inventario, rutas y wireflow. S20 aporta el prototipo responsivo y el sistema visual. S21 evoluciona esos insumos sin reemplazarlos.

## Limites
Los datos se mantienen en memoria del navegador. No hay conexion a FastAPI, MongoDB, autenticacion ni chat real. El adjunto es solo un control visual.
