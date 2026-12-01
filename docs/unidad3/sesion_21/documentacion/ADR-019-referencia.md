> **Copia de referencia en S21.** Documento original en [../../sesion_19/ADR-019.md](../../sesion_19/ADR-019.md).

# ADR-019 · Arquitectura de información, navegación y rutas de retorno

**Estado** · Propuesto (continuidad de [ADR-017](../../sesion_17/ADR-017.md) y [ADR-018](../../sesion_18/ADR-018.md) sobre la especificación v1.9).

## Contexto

Tras resolver el acceso desde la portada en la Sesión 17 (`ADR-017`) y los estados de validación/recuperación del formulario «Publicar» en la Sesión 18 (`ADR-018`), es necesario organizar la arquitectura de información (IA), la navegación global y el wireflow completo de **La Banca** para que un estudiante con 25 minutos entre clases (Perfil A en móvil a `360 px` o Perfil B en portátil a `1024 px`) encuentre sin ayuda dónde publicar, explorar avisos, responder en chat 1 a 1, administrar sus avisos y consultar ayuda sin perder datos ante errores.

La revisión de la especificación v1.9 y de la evaluación heurística documentada en [01_nielsen_gestalt.md](../../../investigacion/01_nielsen_gestalt.md) evidenció brechas concretas de orientación y navegación que deben quedar resueltas en el mapa y los flujos:
- Indicar de forma clara la sección activa en el menú principal (`#11`) y el contador de mensajes no leídos (`#1`).
- Prevenir el envío fallido al alcanzar el cupo de 3 publicaciones activas (`#2`) enlazando directamente a *Mis publicaciones*.
- Mostrar el contexto del elemento sobre el que se actúa en *Responder* (`#3`) y en *Reportar* (`#19`).
- Permitir cerrar una publicación propia tanto desde *Mis publicaciones* como desde su *Detalle* (`#15`), con confirmación contextual que nombre el título del aviso y se distinga de *Cerrar sesión* (`#16`).
- Conservar la barra de sesión en páginas de error `404`/`405` (`#28`).

## Alternativas consideradas

1. **Agrupar el menú por módulos internos de la SRS (`AUT`, `FED`, `PUB`, `CHT`, `REP`):** Descartada porque expone códigos técnicos ajenos al lenguaje del estudiante y separa tareas continuas como *Ahora → Detalle → Responder*.
2. **Incluir secciones fuera del MVP v1.9 (`/admin`, `/videollamada`):** Descartada para mantener coherencia estricta con las entregas de S17 y S18 y con las exclusiones vigentes de la especificación v1.9 (`LIM-03`, `LIM-04`, `RF-CFG-08`, `RF-REP-11`, `PA-34`).
3. **Navegación de un solo nivel o sin confirmación de borrador al salir:** Descartada porque mezcla avisos de la comunidad con los propios y expone al Perfil A (en móvil) a perder texto redactado al pulsar «Cancelar» o «Volver».

## Decisión y fundamento

1. **Cuatro secciones principales centradas en tareas con sesión:** **Ahora** (`/feed`), **Publicar** (`/publicaciones/nueva`), **Mis publicaciones** (`/publicaciones/mias`) y **Mis chats** (`/chats`, con insignia `N nuevos`), complementadas por utilidades de cuenta en la barra derecha (**Mi perfil** `/perfil` para editar `@nickname` y **Cerrar sesión**) y un bloque previo sin sesión (**Portada** `/`, **Iniciar sesión** `/login`, **Crear cuenta** `/registro`, **Activar por enlace** `/activar` y **Recuperar contraseña** `/recuperar`).
2. **Pie consistente en todas las vistas (WCAG 3.2.6):** Enlaces **Términos de uso y política de privacidad** (`/terminos`) y **Ayuda** (`/ayuda`) en el mismo orden relativo dentro del pie, con retorno a la vista de origen.
3. **Desambiguación explícita de acciones destructivas:** En *Mis publicaciones* y en el *Detalle* de un aviso propio se utiliza **Cerrar publicación** (con confirmación modal/contextual que muestra el título «Repaso de derivadas» y recuerda su irreversibilidad `RF-PUB-08`), diferenciándola claramente de **Cerrar sesión** en la barra superior.
4. **Orientación y retorno seguro sin callejones sin salida:** Todas las vistas secundarias exponen retorno explícito de al menos `24 × 24 px` (`«← Volver al feed»`, `«← Volver a la publicación»`, `«← Mis chats»`, `«← Volver»`), y *Publicar* / *Responder* advierten antes de descartar cambios no guardados y preservan los campos ingresados ante errores de validación o fallos técnicos (`RNF-USA-06`).

## Consecuencias y riesgos

- **Positivas:** Reduce la profundidad de clic a un máximo de 2 pasos para cualquier tarea crítica, evita screens huérfanas y prepara una estructura estable para adaptar escritorio/móvil en S20 y prototipar componentes en S21.
- **Compensaciones y riesgos:** Dejar fuera `/videollamada` y `/admin` mantiene fiel el alcance v1.9, pero requerirá una actualización de IA (v2.0) si el equipo aprueba posteriormente [cambios_v2.md](../../../cambios_v2.md). Asimismo, la activación por enlace (`RN-02`, `PA-30`) difiere del código de 6 dígitos implementado en v2.0.0; aquí se respeta la línea base v1.9 de S17–S18.

## Requisitos y evidencias de validación

- **Diagramas versionados:** [mapa_sitio.mmd](../../sesion_19/mapa_sitio.mmd), [flujo_registro.mmd](../../sesion_19/flujo_registro.mmd) y [wireflow.mmd](../../sesion_19/wireflow.mmd).
- **Matrices y lámina visual:** [inventario_contenidos.csv](../../sesion_19/inventario_contenidos.csv), [rutas_navegacion.csv](../../sesion_19/rutas_navegacion.csv), [escenarios.csv](../../sesion_19/escenarios.csv), [puntos_interaccion.csv](../../sesion_19/puntos_interaccion.csv), [trazabilidad_gui.csv](../../sesion_19/trazabilidad_gui.csv) y [lamina_arquitectura_y_wireflow_s19.pdf](../../sesion_19/lamina_arquitectura_y_wireflow_s19.pdf).
- **Verificación:** Recorrido cognitivo e inspección sobre los requisitos `RF-AUT-08/18/24`, `RF-FED-01/05/10/12/13`, `RF-PUB-01..15`, `RF-CHT-01/02/06/18/21/23`, `RF-REP-01..03` y `RNF-USA-01..08` / `WCAG 2.5.8` / `WCAG 3.2.6`. La prueba formativa con participantes externos (*tree testing* y *first-click test*) queda planificada para la fase de evaluación con usuarios (S22).
