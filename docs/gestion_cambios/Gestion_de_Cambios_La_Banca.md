# Gestión de cambios de requisitos · La Banca

Universidad Nacional Agraria de la Selva · Facultad de Ingeniería en Informática y Sistemas

Línea base: SRS v1.9 (28/10/2026) · Sistema actual: v2.7.0 · Diciembre de 2026

## 1. Control de versiones del documento

**Tabla 1.** *Versiones de este documento*

| Versión | Fecha | Descripción | Autor |
| --- | --- | --- | --- |
| 1.0 | 08/12/2026 | Primera versión: línea base SRS v1.9 y cambios hasta el software v2.3.0. | Equipo La Banca |
| 1.1 | 09/12/2026 | SC-19 a SC-22 (software v2.4.0): moderación en 3 capas, bloqueo entre usuarios, edición breve, límites y búsqueda. | Equipo La Banca |
| 1.2 | 10/12/2026 | SC-23 a SC-25 (software v2.4.1 y v2.5.0) y especificación de requisitos v2.0 con su Anexo E (sección 6). | Equipo La Banca |
| 1.3 | 10/12/2026 | SC-26 a SC-28 (software v2.6.0): cambio de contraseña en el perfil, perfil en dos columnas y RN-47 sin excepciones. | Equipo La Banca |
| 1.4 | 10/12/2026 | Especificación de requisitos v2.1 (sección 6). | Equipo La Banca |
| 1.5 | 13/12/2026 | SC-29 (software v2.7.0, Unidad IV S25–S30): configuración fail-fast, contratos ISP/RFC 9457, idempotencia HTTP, 19 validadores $jsonSchema, contenedor de dependencias, CI y ADR-025 a ADR-030. | Equipo La Banca |

## 2. Línea base

La línea base es la Especificación de requisitos v1.9 (docs/La_Banca_Especificacion_de_Requisitos_2026_v1_9.docx), registrada el 28/10/2026 en su control de versiones. El software v1.0.0 (tag v1.0.0, 09/11/2026) implementa esa especificación sin cambios de alcance.

La v1.9 define un MVP web para estudiantes de la UNAS: publicaciones de 24 horas (Necesito, Ofrezco, Actividad), un feed «Ahora», chat 1 a 1 con texto o una imagen, y reportes que se borran solos a los 7 días. La cuenta se activa con un enlace al correo institucional y la interfaz está solo en español.

**Tabla 2.** *Cifras de la especificación v1.9*

| Elemento | Cantidad | Detalle |
| --- | --- | --- |
| Requisitos funcionales (RF) | 136 | AUT 49, PUB 16, FED 18, CHT 26, REP 17, CFG 10 (122 esenciales y 14 deseables) |
| Reglas de negocio (RN) | 50 | RN-01 a RN-50 |
| Requisitos no funcionales (RNF) | 38 | ISO/IEC 25010 y Ley N.° 29733 |
| Casos de uso / comportamientos automáticos | 18 / 7 | CU-01 a CU-18; EA-01 a EA-07 |
| Limitaciones (LIM) / puntos de decisión (PA) | 15 / 37 | LIM-01 a LIM-15; PA-01 a PA-37 |
| Criterios de aceptación | 177 | 139 de RF y 38 de RNF |

*Nota. Tomado de la tabla «Contenido y cifras» de la v1.9.*

La misma v1.9 dejó fuera del MVP, entre otros: el emparejamiento aleatorio o random cam (V2, PA-34), el panel de moderación y las sanciones (D6), el audio, el vídeo y los archivos generales en el chat (N5), la pantalla de administración (N12) y la ubicación dentro del campus (Futuro). Varios de esos puntos entraron después, como se ve en la sección 3.

## 3. Registro de solicitudes de cambio

Cada cambio se registró así: solicitud, análisis de los requisitos v1.9 que toca, decisión, implementación en un commit con sus pruebas y anotación en el CHANGELOG. Las fechas son las de los commits. El origen «Equipo» indica que la propuesta salió del grupo; «Sesión de clase» indica que el cambio aplica lo trabajado en esa sesión de la Unidad III. Los cambios de la v2.0.0 están detallados en docs/cambios_v2.md; su aprobación formal figura como pendiente en ese archivo (§5). Por eso los cambios de origen «Equipo» (SC-01 a SC-12 y SC-19 a SC-28) dicen «Equipo Grupo 6, pendiente» en la columna «Aprobado por»; los de origen «Sesión de clase» (SC-13 a SC-18) los aprobó el docente con la guía de la sesión.

**Tabla 3.** *Registro de solicitudes de cambio*

| ID | Fecha | Origen | Cambio | Requisitos v1.9 afectados | Impacto (código, pruebas, documentos) | Decisión | Aprobado por | Versión · commit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SC-01 | 10/11/2026 | Equipo | Rediseño visual: portada pública, modo claro y oscuro, íconos y estados vacíos. | RNF-USA-02, RNF-USA-04 | Plantillas y CSS; axe en claro y oscuro; cambios_v2.md §1. | Implementado | Equipo Grupo 6, pendiente | v2.0.0 · 629db23 |
| SC-02 | 10/11/2026 | Equipo | Perfiles con foto, avatar elegido o iniciales y biografía (CU-19, CU-20). | RN-04, RN-31, RNF-PRI-01, RNF-PRI-04 | m07_perfiles y migración 001; pruebas de perfiles; nueva versión de términos. | Implementado | Equipo Grupo 6, pendiente | v2.0.0 · 940411a |
| SC-03 | 10/11/2026 | Equipo | Hasta 3 imágenes por publicación, con galería en el detalle. | RF-PUB-01, RF-FED-05, RF-REP-06, RN-24 | CU-05, CU-13 y EA-03; test_imagenes_publicacion; cambios_v2.md §3. | Implementado | Equipo Grupo 6, pendiente | v2.0.0 · d473d4d |
| SC-04 | 10/11/2026 | Equipo | Chat con emojis, stickers, documentos (PDF, DOCX, XLSX, PPTX, TXT) y estado «visto». | RN-19, RF-CHT-10, RF-CHT-21, RF-REP-17, LIM-05 | documentos.py y CU-11; test_chat_v2; cambios_v2.md §4. | Implementado | Equipo Grupo 6, pendiente | v2.0.0 · 54b5666 |
| SC-05 | 10/11/2026 | Equipo | Despliegue propio con Docker Compose, respaldos y migraciones versionadas. | RNF-DIS-01, RNF-SEG-03, RNF-MAN-01, RNF-PRI-02, PA-37 | Dockerfile, compose y scripts; tests/despliegue; DESPLIEGUE.md. | Implementado | Equipo Grupo 6, pendiente | v2.0.0 · cbe01fd, e875e9b |
| SC-06 | 23/11/2026 | Equipo | Activación con código de 6 dígitos (vence en 10 min, 5 intentos) en lugar del enlace. | RN-02, RN-40, RN-41, RN-42, RN-49, RF-AUT-28, 29, 31, 32, 33, 46, CU-17, PA-30, LIM-02 | CU-01 y CU-17; pruebas de activación; plantilla /activar. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 8673ab9 |
| SC-07 | 24/11/2026 | Equipo | Publicaciones con video opcional y reacciones (CU-21); las vencidas se ocultan y la base las borra a los 30 días. | RF-PUB-01, RF-FED-05 | CU-05, CU-08 y CU-21; test_fase2_publicaciones. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · f86c335 |
| SC-08 | 24/11/2026 | Equipo | Audio y multimedia en el chat: foto con la cámara, audios y música, notas de voz. | N5, RN-19, RF-CHT-10, LIM-05 | medios.py y audios.py; test_fase3_multimedia. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 1c1bb23, 142a7ec |
| SC-09 | 24/11/2026 | Equipo | Ubicación GPS en tiempo real dentro del chat, con permiso y opción de dejar de compartir (CU-22). | Sección 2.2 (ubicación: Futuro), RN-31 | CU-22 y WebSocket; test_fase3_multimedia_gps. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 1c1bb23 |
| SC-10 | 25/11/2026 | Equipo | Videollamada aleatoria (random cam) con nombre y carrera visibles y reporte (CU-23, CU-24). | PA-34, sección 2.2 (V2), RN-04, RNF-PRI-01, RN-31 | m08_videollamada y carreras.json; test_fase4_videollamada; ADR-022. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 142a7ec |
| SC-11 | 25/11/2026 | Equipo | Panel de administradores: reportes, advertir, suspender, banear, historial y filtro de palabras (CU-25 a CU-28). EA-05 ya no borra reportes pendientes. | LIM-03, LIM-04, RF-REP-11, RF-CFG-08, RN-26, RN-37, EA-05 | m09_admin y ADMIN_EMAILS; test_fase5_admin; OPERACION.md. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 0af7145 |
| SC-12 | 25/11/2026 | Equipo | Estilo oscuro (fondo #0b0b0f), títulos grandes y Bootstrap servido desde static. | RNF-USA-04 | CSS y plantillas; axe y pruebas de tema. | Implementado | Equipo Grupo 6, pendiente | v2.1.0 · 142a7ec, 1a9fd68 |
| SC-13 | 30/11/2026 | Sesión de clase S17 | Portada: titular, una acción principal y otra secundaria, ejemplos y las dos reglas de 24 h. | Ninguno (pantalla nueva de SC-01) | portada.html; test_unidad3_portada; ADR-017. | Implementado según ADR-017 | Docente (guía de la sesión S17), 28/11/2026 | v2.2.0 · a374233 |
| SC-14 | 30/11/2026 | Sesión de clase S18 | Publicar: mensajes exactos, código LB-001, estados de envío y fallo, cierre con el título. | RF-PUB-08, RF-PUB-13, RNF-USA-03 | CU-05 a CU-07; test_unidad3_publicar; ADR-018. | Implementado según ADR-018 | Docente (guía de la sesión S18), 28/11/2026 | v2.2.0 · 7ada556 |
| SC-15 | 30/11/2026 | Sesión de clase S19 | Navegación: Mi perfil, retornos, filtro en la URL y mapa del sitio v2.1. | RF-FED-16, RF-FED-17 | base.html y feed.js; test_unidad3_navegacion; ADR-019 y ADR-022. | Implementado según ADR-019 | Docente (guía de la sesión S19), 28/11/2026 | v2.2.0 · b0d4ac5 |
| SC-16 | 30/11/2026 | Sesión de clase S20 | Responsividad 520/768/1024 px, maestro–detalle y controles de 44 px. | RNF-USA-02, RNF-USA-08 | app.css; test_unidad3_responsivo; ADR-020. | Implementado según ADR-020 | Docente (guía de la sesión S20), 28/11/2026 | v2.2.0 · 635a480 |
| SC-17 | 30/11/2026 | Sesión de clase S21 | Sistema visual: tokens, botón morado sólido y contraste AA en ambos temas. | RNF-USA-04 | tokens.css; test_tokens; ADR-021. | Implementado según ADR-021 | Docente (guía de la sesión S21), 29/11/2026 | v2.2.0 · 7e2d0dd |
| SC-18 | 08/12/2026 | Sesión de clase S22 | Idioma es-PE / en-US, fechas y plurales con Intl, vencimiento visible y hallazgos H-01 a H-12. | RNF-USA-05, RNF-USA-01, RNF-USA-03 (RN-08 y RN-34 se mantienen) | i18n.py, en-US.json y app.js; test_s22_idioma y test_unidad3_s22; ADR-023. | Implementado según ADR-023 | Docente (guía de la sesión S22), 01/12/2026 | v2.3.0 · b0c15bb, 5836ddf |
| SC-19 | 08/12/2026 | Equipo (plan de correcciones) | Moderación en 3 capas: bloqueo preventivo, cuarentena EN_REVISION y Normas de la Comunidad N-01 a N-08; cada sanción cita la norma y cómo apelar. | RN-26 y RN-37 (cuarentena revisada por un administrador; el autor ve su publicación en revisión) | moderacion.py, cu26, cu28 y normas.html; $jsonSchema y TTL; test_v24_moderacion y test_v24_unitarias; ADR-024. | Implementado según ADR-024 | Equipo Grupo 6, pendiente | v2.4.0 · e79d704, b1e011b |
| SC-20 | 08/12/2026 | Equipo (plan de correcciones) | Bloqueo entre usuarios (CU-30): sin feed, detalle, chat ni videollamada entre las dos personas. | Sección 2.2 (V2: bloquear usuarios) | m07 cu30 y social.py; test_bloqueo_entre_usuarios; ADR-024. | Implementado según ADR-024 | Equipo Grupo 6, pendiente | v2.4.0 · e79d704 |
| SC-21 | 08/12/2026 | Equipo (plan de correcciones) | Edición de la publicación durante 15 min (CU-29), anti-duplicados, mensajes repetidos y límite de solicitudes. | Sección 2.2 (V2: editar publicación); RF-PUB-11 se mantiene (no extiende ni reactiva) | cu29 y aspectos.py; test_v24_unitarias y test_v24_moderacion; ADR-024. | Implementado según ADR-024 | Equipo Grupo 6, pendiente | v2.4.0 · e79d704 |
| SC-22 | 08/12/2026 | Equipo (plan de correcciones) | Búsqueda de texto en el feed, migas de pan, vista previa del video, ayuda ampliada y mensajes de moderación en en-US. | PA-34 y sección 2.2 (V2: búsqueda por texto), RF-FED-16, RF-FED-17, RNF-USA-05 | cu08, feed.js e i18n.py; test_v24_bloque2 y test_i18n_moderacion; ADR-024. | Implementado según ADR-024 | Equipo Grupo 6, pendiente | v2.4.0 · 0d66728 |
| SC-23 | 10/12/2026 | Equipo (plan de correcciones) | Texto mínimo de 13 px y prueba de legibilidad en modo claro y oscuro. | RNF-USA-04 | tokens.css y app.css; test_legibilidad.py. | Implementado | Equipo Grupo 6, pendiente | v2.4.1 · 659976f |
| SC-24 | 10/12/2026 | Equipo | Correo real con Gmail: asunto claro, código grande, texto en español y aviso «No se pudo enviar el correo, intenta de nuevo» si el envío falla. | RF-AUT-28, RN-02 (nuevo RF-AUT-51) | sender.py, CU-01, CU-17 y CU-18; scripts/probar_correo.py; test_correo y test_correo_no_enviado. | Implementado | Equipo Grupo 6, pendiente | v2.5.0 · f7e53f5 |
| SC-25 | 10/12/2026 | Equipo | Guía de producción con dos formas de publicar (dominio con Caddy o túnel de Cloudflare sin dominio), TURN opcional y verificador del .env. | RNF-SEG-03, RNF-DIS-02 | PRODUCCION.md, docker-compose.yml y verificar_produccion.py; test_verificar_produccion. | Implementado | Equipo Grupo 6, pendiente | v2.5.0 · c41dcac |
| SC-26 | 10/12/2026 | Equipo | Cambiar la contraseña desde el perfil (CU-31): contraseña actual, nueva y confirmación (RN-30); cierra las demás sesiones, avisa por correo y bloquea 15 min tras 5 contraseñas actuales incorrectas. | LIM-10 y sección 2.2 (V2: cambiar contraseña desde la sesión); RN-30 se mantiene | m01 cu31 y regla «contrasena» en aspectos.py; test_handler de cu31 y test_perfil_v26. | Implementado | Equipo Grupo 6, pendiente | v2.6.0 |
| SC-27 | 10/12/2026 | Equipo | /perfil en dos columnas desde 1024 px: tarjeta fija con avatar, @nickname y menú de secciones; ancho máximo de 1100 px y campos en dos columnas. | RNF-USA-02, RNF-USA-04 | editar_nickname.html, perfiles.js y app.css; test_perfil_v26, axe y legibilidad por sección; capturas 15, 20 y 21. | Implementado | Equipo Grupo 6, pendiente | v2.6.0 |
| SC-28 | 10/12/2026 | Equipo | «Olvidé mi contraseña» responde siempre el mismo mensaje, aunque el correo no salga; el error va solo al log. | RN-47 (se cumple sin excepciones; RF-AUT-51 queda solo para el registro) | cu18 handler; test_recuperacion_responde_igual_si_el_correo_no_sale. | Implementado | Equipo Grupo 6, pendiente | v2.6.0 |
| SC-29 | 13/12/2026 | Sesiones de clase S25–S30 (Unidad IV) | Configuración fail-fast en todos los ambientes, ContenedorDependencias en app.state, contratos ISP Protocol, idempotencia HTTP, RFC 9457 negociado, 19 validadores $jsonSchema, guardas AST, entregables ADR-025 a 030 y CI. | RNF-MAN-01, RNF-SEG-03, RNF-FIA-03 | provider.py, contenedor.py, contracts.py, problem_details.py, mongo.py, ci.yml y docs/unidad4/ | Implementado según ADR-025 a ADR-030 | Docente (guías S25–S30) y revisión por pares, 13/12/2026 | v2.7.0 · 8ad6087 |

*Nota. Fechas y commits tomados de git log. El detalle de SC-01 a SC-05 está en docs/cambios_v2.md; el de SC-13 a SC-18, en los ADR de docs/unidad3; el de SC-19 a SC-22, en ADR-024 y en docs/cambios_v2.md §6; el de SC-24 y SC-25, en despliegue/PRODUCCION.md. «Aprobado por»: sin acta de aprobación del equipo, la fecha queda «pendiente»; para las sesiones se usa la fecha del entregable de la sesión (revisión por pares de S17 a S20, ADR-021 y ADR-023).*

## 4. Cuantificación

### 4.1 Requisitos de la v1.9 afectados

Cifras tomadas del Anexo E de la especificación v2.0 (docs/La_Banca_Especificacion_de_Requisitos_v2.0.docx), que relaciona cada requisito de la v1.9 con su forma en la v2.0, su SC y la versión del software.

**Tabla 4.** *Requisitos agregados, modificados y retirados respecto de la v1.9*

| Tipo | Agregados | Modificados | Retirados |
| --- | --- | --- | --- |
| RF | 31 (RF-AUT-51, RF-PUB-17 a 22, RF-FED-20 a 22, RF-CHT-27 a 31, RF-REP-18, RF-CFG-13, RF-PER-01 a 07, RF-VID-01 a 03, RF-ADM-01 a 04) | 15 (RF-AUT-28, 29, 31, 32, 33, 46; RF-PUB-01, 08; RF-FED-05, 16, 17; RF-CHT-10, 21; RF-REP-06, 17) | 2 (RF-REP-11, RF-CFG-08) |
| RN | 4 (RN-51 a RN-54) | 10 (RN-02, 04, 19, 26, 31, 37, 40, 41, 42, 49) | 0 |
| RNF | 4 (RNF-DIS-02, RNF-FIA-04, RNF-MAN-03, RNF-SEG-10) | 5 (RNF-PRI-01, RNF-SEG-03, RNF-USA-01, 04, 05) | 0 |
| LIM y PA | — | 4 (LIM-02, LIM-05, PA-30, PA-34) | 2 (LIM-03, LIM-04) |
| CU y EA | 12 (CU-19 a CU-30) | 2 (CU-17, EA-05) | 0 |
| Total | 51 | 36 | 4 |

### 4.2 Commits y archivos por versión

**Tabla 5.** *Commits y archivos cambiados entre tags*

| Tramo | Fecha del tag | Commits | Archivos | Líneas (+ / −) |
| --- | --- | --- | --- | --- |
| Inicio → v1.0.0 | 09/11/2026 | 41 | 326 | +14552 / −0 |
| v1.0.0 → v2.0.0 | 10/11/2026 | 10 | 319 | +7097 / −571 |
| v2.0.0 → v2.1.0 | 29/11/2026 | 10 | 164 | +5522 / −459 |
| v2.1.0 → v2.2.0 | 30/11/2026 | 9 | 132 | +4890 / −366 |
| v2.2.0 → v2.3.0 | 08/12/2026 | 3 | 81 | +2728 / −188 |
| v2.3.0 → v2.4.0 | 09/12/2026 | 6 | 229 | +2853 / −311 |
| v2.4.0 → v2.4.1 | 10/12/2026 | 4 | 127 | +157 / −14 |
| v2.4.1 → v2.5.0 | 10/12/2026 | 3 | 24 | +415 / −88 |
| v2.5.0 → v2.6.0 | 10/12/2026 | 2 | 55 | +730 / −153 |
| v2.6.0 → v2.7.0 | 13/12/2026 | 2 | 72 | +2014 / −82 |
| v1.0.0 → v2.7.0 (total de cambios) | — | 49 | — | — |

*Nota. Calculado con git rev-list --count y git diff --shortstat entre tags.*

### 4.3 Pruebas antes y después

**Tabla 6.** *Casos de prueba recolectados por pytest*

| Versión | Unitarias | De punta a punta (e2e) |
| --- | --- | --- |
| v1.0.0 | 345 | 110 |
| v2.0.0 | 461 | 142 |
| v2.1.0 | 528 | 161 |
| v2.2.0 | 545 | 278 |
| v2.3.0 | 572 | 302 |
| v2.4.0 | 616 | 336 |
| v2.4.1 | 616 | 345 |
| v2.5.0 | 623 | 351 |
| v2.6.0 | 633 | 366 |
| v2.7.0 | 654 | 366 |

*Nota. pytest --collect-only en cada tag. Los e2e de navegador se cuentan por motor (Chromium, Firefox y WebKit).*

Entre la línea base y la v2.7.0 las pruebas unitarias crecen de 345 a 654 (+89,6 %) y las e2e de 110 a 366. Cada solicitud de la sección 3 tiene al menos un archivo de prueba propio.

## 5. Matriz resumen

**Tabla 7.** *Cambio, requisito de la v1.9, versión y evidencia*

| Cambio | Requisito v1.9 | Versión | Evidencia |
| --- | --- | --- | --- |
| SC-01 Rediseño visual | RNF-USA-04 | v2.0.0 | test_tema.py, test_accesibilidad.py |
| SC-02 Perfiles | RN-04 | v2.0.0 | tests/e2e/test_perfiles.py |
| SC-03 Imágenes en publicaciones | RF-PUB-01 | v2.0.0 | test_imagenes_publicacion.py |
| SC-04 Chat estilo Messenger | RN-19, RF-CHT-10 | v2.0.0 | test_chat_v2.py |
| SC-05 Despliegue propio | RNF-DIS-01 | v2.0.0 | tests/despliegue, DESPLIEGUE.md |
| SC-06 Activación por código | RN-02, PA-30 | v2.1.0 | tests de cu17_activar_cuenta |
| SC-07 Video y reacciones | RF-PUB-01 | v2.1.0 | test_fase2_publicaciones.py |
| SC-08 Audio y multimedia | N5, RN-19 | v2.1.0 | test_fase3_multimedia.py |
| SC-09 GPS en el chat | Sección 2.2 | v2.1.0 | test_fase3_multimedia_gps.py |
| SC-10 Videollamada | PA-34 | v2.1.0 | test_fase4_videollamada.py |
| SC-11 Panel de admins y sanciones | LIM-03, LIM-04, RF-REP-11, RF-CFG-08 | v2.1.0 | test_fase5_admin.py |
| SC-12 Estilo oscuro | RNF-USA-04 | v2.1.0 | test_tema.py |
| SC-13 a SC-17 Unidad III (S17–S21) | RF-PUB-08, RNF-USA-02, RNF-USA-04 | v2.2.0 | ADR-017 a 022, trazabilidad_implementacion.csv |
| SC-18 S22 e i18n | RNF-USA-05 | v2.3.0 | ADR-023, test_s22_idioma.py, test_unidad3_s22.py |
| SC-19 Moderación en 3 capas | RN-26, RN-37 | v2.4.0 | ADR-024, test_v24_moderacion.py, test_v24_unitarias.py |
| SC-20 Bloqueo entre usuarios | Sección 2.2 | v2.4.0 | test_v24_moderacion.py, test_v24_unitarias.py |
| SC-21 Edición breve y límites | Sección 2.2, RF-PUB-11 | v2.4.0 | test_v24_unitarias.py, test_v24_moderacion.py |
| SC-22 Búsqueda y ayuda | PA-34, RF-FED-17 | v2.4.0 | test_v24_bloque2.py, test_i18n_moderacion.py |
| SC-23 Texto mínimo y legibilidad | RNF-USA-04 | v2.4.1 | test_legibilidad.py |
| SC-24 Correo real | RF-AUT-28, RN-02 | v2.5.0 | test_correo.py, test_correo_no_enviado.py, probar_correo.py |
| SC-25 Guía de producción | RNF-SEG-03 | v2.5.0 | test_verificar_produccion.py, PRODUCCION.md |
| SC-26 Cambiar contraseña | LIM-10, sección 2.2 | v2.6.0 | cu31 test_handler.py, test_perfil_v26.py |
| SC-27 Perfil en dos columnas | RNF-USA-02, RNF-USA-04 | v2.6.0 | test_perfil_v26.py, test_wcag22.py, test_legibilidad.py |
| SC-28 RN-47 sin excepciones | RN-47 | v2.6.0 | cu18 test_handler.py |
| SC-29 Unidad IV (S25–S30) | RNF-MAN-01, RNF-SEG-03, RNF-FIA-03 | v2.7.0 | ADR-025 a 030, test_arquitectura.py, test_unidad4_s25_s30.py, test_unidad4_trazabilidad.py, ci.yml |

## 6. Especificación de requisitos v2.0 y v2.1

Los puntos que la versión 1.1 de este documento proponía revisar se aplicaron en docs/La_Banca_Especificacion_de_Requisitos_v2.0.docx (10/12/2026), con la misma estructura de la v1.9: activación por código, moderación con administradores, chat con stickers, audio y documentos, perfiles, videollamada, idioma en-US, alcance 2.2, PA-34 y las secciones nuevas 4.7 PER, 4.8 VID y 4.9 ADM. El Anexo E marca cada requisito como nuevo, modificado o retirado.

La especificación v2.1 (docs/La_Banca_Especificacion_de_Requisitos_v2.1.docx, 10/12/2026) agrega CU-31 con RF-AUT-52 a RF-AUT-55, retira LIM-10 y saca «cambiar contraseña desde la sesión» de la sección 2.2 (SC-26), y precisa que RF-AUT-51 aplica solo al registro y al reenvío del código, porque la recuperación sigue RN-47 (SC-28). Sus filas están marcadas «v2.1» en el Anexo E.

Quedan pendientes para una revisión posterior:

- Criterios de aceptación (sección 7) y matrices de trazabilidad (sección 8) de los requisitos nuevos: hoy se verifican con las pruebas automatizadas de cada SC.
- Aprobación formal del equipo para los cambios de origen «Equipo» (columna «Aprobado por»).
