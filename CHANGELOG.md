# Changelog

Todos los cambios relevantes de La Banca se documentan en este archivo.

El formato sigue [Keep a Changelog 1.1.0](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa
[Semantic Versioning 2.0.0](https://semver.org/lang/es/). La versión vigente está en el archivo `VERSION`.

## [Unreleased]

## [2.7.0] - 2026-12-13

Cierre técnico y documental de la Unidad IV (S25–S30): configuración fail-fast, contratos segregados, RFC 9457, idempotencia HTTP, 19 validadores `$jsonSchema`, contenedor de dependencias y CI.

### Added

- Validación *fail-fast* de selectores técnicos (`ENTORNO`, `IMAGE_STORAGE`, `EMAIL_SENDER`, `SMTP_TLS`, `NIVEL_LOG`) en todos los ambientes mediante `verificar_entorno()` y fábricas explícitas `crear_image_storage()` / `crear_email_sender()`, bloqueando además `NIVEL_LOG=debug` en producción (`S25`).
- `app/shared/contenedor.py` (`ContenedorDependencias`, `crear_contenedor`, `obtener_contenedor`, `reiniciar_contenedor`) gestionado en `app.state.contenedor` en lugar de variables globales mutables esparcidas (`S28`).
- Contratos `@runtime_checkable` `Protocol` segregados en `app/shared/domain/contracts.py` (`ISesionRepository`, `IIntentoAccesoRepository`, `ICredencialesCuentaRepository`, `IPerfilPublicoRepository`, `IEdicionPublicacionRepository`, `IBloqueoRepository`, `IMediosBloqueadosRepository`, `IDuplicadosPublicacionRepository`, `IIntentosCambioRepository`, `IFiltroReportesRepository`, `IFiltroModeracion`, `IIdempotenciaStore`).
- Soporte de cabecera `Idempotency-Key` en `POST /api/publicaciones` (`MongoIdempotenciaStore` con TTL de 24 h en `rate_limits`, HTTP `200` + `Idempotent-Replayed: true` en reintento idéntico, `409 idempotencia_conflicto` si cambia el payload) y soporte negociado de RFC 9457 (`Accept: application/problem+json` vía `app/shared/web/problem_details.py`) más manejo seguro `503` ante `PyMongoError` (`S26`).
- Validadores `$jsonSchema` en las 9 colecciones restantes en `app/shared/db/mongo.py` (`sessions`, `system_parameters`, `reactions`, `live_locations`, `videocall_queue`, `videocall_signals`, `videocall_rooms`, `videocall_reports`, `counters`), completando 19 de 19 colecciones (`S12`).
- Guardas AST de pureza de capas y cobertura de esquemas en `tests/shared/test_arquitectura.py`, suite de pruebas `tests/shared/test_unidad4_s25_s30.py`, trazabilidad `tests/shared/test_unidad4_trazabilidad.py`, entregables `docs/unidad4/sesion_25`..`sesion_30` y workflow `.github/workflows/ci.yml` (`S29`–`S30`).

### Changed

- Refactorización cohesiva de `crear_indices()` en `app/shared/db/mongo.py` dividiéndola en `_asegurar_colecciones`, `_indices_acceso`, `_indices_publicaciones_y_chat` y `_indices_tiempo_real_y_moderacion` (`S27`).
- Tipado explícito hacia contratos `Protocol` en los handlers de `cu05`, `cu28`, `cu29`, `cu30` y `cu31`, eliminando la importación de repositorio desde `cu28_filtro_automatico/handler.py`.

## [2.6.0] - 2026-12-10

Cambio de contraseña en el perfil, /perfil en dos columnas en escritorio y RN-47 sin excepciones.

### Added

- CU-31 «Cambiar la contraseña» (`PUT /api/cuentas/me/contrasena`), en la sección «Seguridad» de /perfil:
  contraseña actual, nueva y confirmación (RN-30). Rechaza la actual incorrecta y una nueva igual a la actual.
  Al cambiarla cierra las demás sesiones (la actual sigue abierta) y avisa por correo; si el aviso no sale, el cambio
  queda hecho y el error va al log. En la v1.9 era V2 (LIM-10).
- Límite de intentos: 5 contraseñas actuales incorrectas en 15 min bloquean el cambio hasta que pase la ventana
  (`rate_limits`), más una regla general de 10 solicitudes cada 15 min por sesión.
- `tests/e2e/navegador/test_perfil_v26.py`: diseño a 360, 768, 1024 y 1280 px, cambio de contraseña con dos
  sesiones y bloqueo por intentos. axe y la prueba de legibilidad recorren cada sección del perfil.
- `scripts/tomar_capturas.py --paginas`: capturas nuevas 15-perfil (también a 1280 px), 20-perfil-foto y
  21-perfil-seguridad, en claro y oscuro.
- Gestión de cambios 1.3: SC-26 a SC-28.

### Changed

- /perfil desde 1024 px: dos columnas, con una tarjeta fija (avatar, @nickname, «Ver mi perfil público» y menú de
  secciones: Cuenta, Foto y biografía, Videollamada, Seguridad y Bloqueados) y la sección elegida a la derecha;
  ancho máximo de 1100 px y campos en dos columnas desde 768 px. En celular sigue en una columna.
- Los enlaces a «Completa tu perfil» (videollamada) y «Editar perfil» abren directamente su sección.

### Fixed

- RN-47: «Olvidé mi contraseña» responde siempre el mismo mensaje, aunque el correo no salga; el error queda solo
  en el log (en la v2.5.0 respondía 503 y podía revelar que la cuenta existe).

## [2.5.0] - 2026-12-10

Correo real con Gmail, guía para publicar en un servidor propio y especificación de requisitos v2.0.

### Added

- Envío real con Gmail (`EMAIL_SENDER=smtp`, `smtp.gmail.com:587`, STARTTLS y contraseña de aplicación): asunto
  claro, código de activación grande y texto en español (`Content-Language: es-PE`).
- `scripts/probar_correo.py`: manda un correo de prueba y muestra la configuración SMTP sin la clave.
- `despliegue/PRODUCCION.md`: pasos numerados para Linux (clonar en el último tag, `.env.produccion`, levantar,
  actualizar, respaldos y logs) y dos formas de publicar: (A) dominio propio con Caddy y HTTPS; (B) sin dominio, con
  un Quick Tunnel de Cloudflare (perfil `tunel`). TURN (coturn) como perfil opcional `turn` con sus puertos.
- `CLOUDFLARED_COMANDO` en `.env`: Quick Tunnel por omisión o túnel con nombre (`tunnel --no-autoupdate run`).
- `docs/La_Banca_Especificacion_de_Requisitos_v2.0.docx`: SRS v2.0 a partir de la v1.9, con los requisitos
  actualizados según lo implementado, las secciones 4.7 PER, 4.8 VID y 4.9 ADM y el Anexo E (requisito v1.9 → v2.0
  → SC → versión: 51 nuevos, 36 modificados y 4 retirados).
- `docs/gestion_cambios` 1.2: SC-23 a SC-25 y cifras hasta la v2.5.0.

### Changed

- Si el servidor de correo no acepta el envío, la app no se cae: responde 503 con «No se pudo enviar el correo,
  intenta de nuevo» (en-US: «We couldn't send the email. Please try again.») y lo registra en el log. En el registro,
  la cuenta no queda creada y se puede intentar de nuevo. Gmail admite unos 500 correos al día.
- `scripts/verificar_produccion.py` reconoce la forma B (túnel sin dominio) y avisa del límite diario de Gmail.

### Fixed

- gunicorn 26 ya no intenta abrir su socket de control en el home del usuario sin privilegios
  (`control_socket_disable = True`).

## [2.4.1] - 2026-12-10

Legibilidad en modo claro y oscuro.

### Fixed

- Ningún texto baja de 13 px: `--lb-fuente-tamano-xs` pasa de 12 a 13 px (horas, estado de los mensajes) y las
  insignias de Bootstrap (0,75 em = 12 px) usan ese token (etiquetas de tipo y «Tu publicación»).

### Added

- `tests/e2e/navegador/test_legibilidad.py`: en todas las páginas, en modo claro y oscuro y a 360 y 1280 px,
  comprueba que campos, selects, textareas y botones tengan contraste ≥ 4,5:1 sobre su fondo real, que los
  placeholders también lo tengan y que ningún texto visible mida menos de 13 px; incluye un caso de control del detector.
- Entregable 3 y adenda de los Entregables 1 y 2 en `docs/entregables/`, con el enlace al prototipo interactivo (S22).

## [2.4.0] - 2026-12-08

Moderación en 3 capas, reglas de red social y aspectos transversales (ADR-024), según el plan de correcciones.

### Added
- **Capa 1, bloqueo preventivo:** insultos graves, odio, amenazas y enlaces maliciosos no se publican.
  Responde 422 `contenido_bloqueado` con la norma. Se aplica a publicaciones, respuestas, chat, chat de la
  videollamada, registro, nickname y perfil.
- **Capa 2, cuarentena:** con un término ambiguo, o con 3 reportes de personas distintas, la publicación queda
  `EN_REVISION`: no sale en el feed y se abre un reporte automático. Al descartar el reporte, la publicación
  vuelve a estar activa.
- **Capa 3, bloqueo entre usuarios (CU-30):** `GET/PUT/DELETE /api/bloqueos`. Sin feed, detalle, chat ni
  videollamada entre las dos personas. La lista está en «Mi perfil».
- **Normas de la Comunidad** N-01 a N-08 en `/normas` y en la sección 7 de los términos. Cada sanción cita la
  norma y cómo apelar en 7 días (`CANAL_APELACION`). Los archivos retirados se bloquean por SHA-256.
- **Edición breve (CU-29):** `PATCH /api/publicaciones/{id}` durante 15 minutos, con el filtro y la marca
  «Editado».
- Anti-duplicados de avisos vigentes, rechazo del 3.er mensaje idéntico en 1 minuto y **límite de
  solicitudes** por IP o sesión, guardado en MongoDB (429 con `Retry-After`, `LIMITE_SOLICITUDES`).
- **Búsqueda** `?q=` en el feed (título y descripción, sin mayúsculas ni tildes), combinable con el tipo y
  guardada en la URL.
- Migas de pan, vista previa del video y recordatorio de normas en Publicar. `/ayuda` pasa a 12 temas.
- Middlewares de `app/shared/web/aspectos.py`: registro JSON con `X-Request-ID`, cabeceras de seguridad
  (CSP sin `unsafe-inline` ni `unsafe-eval`) y límite de solicitudes.
- Validadores `$jsonSchema` en 8 colecciones, colecciones `user_blocks`, `blocked_media_hashes` y `rate_limits`.
- Mensajes de moderación traducidos a en-US con plantillas en `_api`.
- Pruebas: `tests/features/test_v24_unitarias.py`, `tests/shared/test_arquitectura.py` (0 ciclos entre m01 y
  m09), `tests/web/test_i18n_moderacion.py`, `tests/e2e/test_v24_moderacion.py` (incluye TTL) y
  `tests/e2e/navegador/test_v24_bloque2.py`. Filas V24-01 a V24-16 en la trazabilidad. ADR-024.

### Changed
- `config/palabras_ofensivas.json` se separa en `bloquear`, `amenazas`, `revisar` y `enlaces_bloqueados`.
- El script del tema pasa a `web/static/js/tema.js` (la CSP no permite scripts en línea).
- WCAG 2.2 AA se prueba de 320 a 1280 px en claro y oscuro. Las capturas de `docs/investigacion/capturas`
  suman /normas, /ayuda y la búsqueda (19 páginas).
- La reacción (m02) usa su propio repositorio y deja de depender de m03.

### Fixed
- «Mi perfil»: si la carga de los datos llegaba después de que la persona empezara a escribir, borraba lo escrito
  y guardar fallaba con 422. Ahora la carga no pisa los campos editados (prueba
  `test_perfil_no_pisa_lo_escrito_si_la_carga_llega_tarde`; se vio en Firefox en la suite completa).

## [2.3.0] - 2026-12-08

Unidad III, sesión 22: usabilidad e idioma (`docs/unidad3/sesion_22/`, ADR-023). Hallazgos H-01 a H-12 revisados
en la app real.

### Added
- Selector de idioma **es-PE / en-US** en la cabecera. La elección se guarda en la cookie `banca_idioma`
  (`POST /idioma`) y `<html lang>` la sigue. Textos en `web/i18n/en-US.json` (mismas claves que es-PE).
- Detalle de la publicación con «hace…», tiempo restante y **fecha y hora de vencimiento**
  («Vence 1 dic. 2026, 9:59 a. m.»), calculados con `Intl` desde `fecha_creacion` y `fecha_expiracion` en
  America/Lima. La API del detalle devuelve ahora `fecha_creacion`.
- Publicar: marca * y rango visible en los campos obligatorios; botón «Ver publicación» que abre el aviso creado.
- Mis publicaciones muestra el vencimiento de cada aviso.
- Errores de la API traducidos a en-US cuando el mensaje está en el catálogo (`_api`).
- Documentos de la Unidad III sincronizados por Victor Estrada (commit b0c15bb): `docs/unidad3/sesion_22/`
  (hallazgos H-01 a H-12, prueba de usabilidad P01/P02, localización, revisión por pares y prototipo corregido),
  completitud documental de la S21 y `README.md` de S17 y S18.
- Pruebas `tests/web/test_s22_idioma.py` y `tests/e2e/navegador/test_unidad3_s22.py`; filas S22-01 a S22-10 en
  `docs/unidad3/trazabilidad_implementacion.csv`.

### Changed
- Duraciones y plurales con `Intl.NumberFormat` e `Intl.PluralRules` (subclaves `one`/`other` en el catálogo).
- Mensajes de largo con el formato de la S22 sin cambiar la RN-08: «El campo «Título» debe tener entre 1 y 80
  caracteres.» y «El campo «Descripción» debe tener entre 1 y 500 caracteres.».
- Numeración de ADR: el de la S22 queda como **ADR-023** (`sesion_22/ADR-023.md`) y el mapa del sitio v2.1 sigue
  siendo **ADR-022** (`docs/unidad3/ADR-022.md`); se revierte la renumeración inversa del commit b0c15bb.
- Con sesión, entre 768 y 1399 px la barra usa dos filas (marca, idioma y tema arriba; menú abajo) para que el
  selector quepa sin desplazamiento horizontal.

### Fixed
- Pruebas intermitentes: P-02 compara fechas como `datetime` (no como texto) y las pruebas de contraste con cambio de
  tema emulan `prefers-reduced-motion` para medir el color final y no uno de la transición.

## [2.2.0] - 2026-11-30

Unidad III (sesiones 17 a 21): reglas de UX de `docs/unidad3/` (ADR-017 a ADR-021) aplicadas sobre la v2.1, sin
quitar funciones. El ADR-022 documenta el mapa del sitio v2.1 y las desviaciones.

### Added
- **S17 · Portada (ADR-017):** titular «Entre clases también hay planes», una acción principal y una secundaria,
  ejemplos informativos con el mismo formato y las dos reglas de 24 horas juntas.
- **S18 · Publicar (ADR-018):** mensajes exactos de validación, código de referencia global `LB-001`, estados
  «Publicando tu aviso…», fallo con «Reintentar publicación» y confirmación; aviso antes de descartar un borrador y
  cierre de publicaciones con confirmación por título.
- **S19 · Navegación (ADR-019, ADR-022):** menú «Mi perfil», retornos explícitos, filtro en la URL, «Cerrar
  publicación» desde el detalle, tarjeta de contexto en Reportar (sin marcar el chat como leído) y páginas de
  error con la barra de sesión.
- **S20 · Responsividad (ADR-020):** cortes en 520, 768 y 1024 px; resumen de Ahora; botón «Menú» de 44×44 con
  Escape; bandeja y detalle en paralelo desde 1024 px (misma plantilla parcial del detalle); controles de 44 px,
  pie de 36 px, salto al contenido y `:focus-visible`.
- **Pruebas:** escenarios E-01 y E-02, puntos P-01 a P-06, pruebas TP de las sesiones 20 y 21 y
  `docs/unidad3/trazabilidad_implementacion.csv` (regla → código → prueba).

### Changed
- **S21 · Sistema visual (ADR-021):** colores, radios (8 y 12 px) e Inter de `tokens.csv`; botón principal morado
  sólido (sin degradado); foco ámbar; estados de `componentes.csv`. El modo oscuro mantiene el fondo `#0b0b0f`.
  Contraste AA verificado en ambos modos.
- El ícono de «Necesito» pasa a una lupa (`bi-search`) y los autores se muestran como `@nickname`.

## [2.1.0] - 2026-11-29

Fases 1 a 5 de mejoras.

### Added
- **Cuentas:** activación con código de 6 dígitos enviado al correo @unas.edu.pe (vence en 10 min, 5 intentos).
- **Publicaciones:** video opcional, reacciones, tarjetas con «Expira en» y extracto.
- **Multimedia:** foto con la cámara, audios y música en el chat (MP3, WAV, OGG, M4A, AAC, FLAC), notas de voz y
  ubicación GPS en tiempo real por WebSocket.
- **Videollamada aleatoria** entre estudiantes (WebRTC; cola y señales en MongoDB), con nombre y carrera visibles y
  reporte; carreras en `config/carreras.json`.
- **Panel de administradores** (`ADMIN_EMAILS`): todos los reportes, eliminar contenido, advertir, suspender,
  banear, historial y filtro automático de palabras (`config/palabras_ofensivas.json`).

### Changed
- Las publicaciones vencidas se ocultan y MongoDB las borra a los 30 días (TTL); sus archivos, a los 29.
- EA-05 ya no borra reportes pendientes: solo los revisados por un administrador.
- Estilo oscuro (fondo `#0b0b0f`), títulos grandes y botón principal en degradado.
- Bootstrap e íconos servidos desde `web/static/vendor` (sin CDN).
- README corto; el detalle avanzado pasa a `docs/OPERACION.md`.

## [2.0.0] - 2026-11-10

Cambio de alcance de SRS v1.9 a v2.0: ver `docs/cambios_v2.md` (solicitud de cambio).

### Added
- Archivo `VERSION`; la versión se muestra en el pie de todas las páginas y en `GET /api/salud`.
- `GET /api/salud`: estado del servicio y de la base de datos para monitores y healthchecks (503 si la base no
  responde).
- **Fase 1 — Rediseño visual:** portada para visitantes con lema y llamada a la acción; paleta con color
  primario (#4f3cc9) y de acento (#c2410c); tarjetas con sombra y bordes redondeados; iconos de Bootstrap Icons
  1.11.3 en el menú, los títulos, las acciones y los tipos de publicación; ilustraciones originales en los estados
  vacíos; tipos de publicación elegidos en mosaicos.
- **Modo claro y oscuro:** interruptor en la barra (`role="switch"`) que respeta `prefers-color-scheme` y recuerda
  la elección en el navegador; todos los colores salen de los tokens, con un juego por modo.
- `tokens.json` con los conjuntos `global`, `claro` y `oscuro`, los temas Claro y Oscuro y sombras `boxShadow`.
- Capturas por página, ancho (360, 768 y 1024 px) y modo (96 en la versión final: 16 páginas × 3 × 2).

- **Fase 2 — Perfiles:** página pública `/perfiles/{nickname}` con foto o avatar, biografía (≤ 160 caracteres)
  y fecha de ingreso; el correo no se muestra a nadie. `/perfil` permite subir una foto (JPG/PNG/WebP ≤ 2 MB,
  recortada a cuadrado de hasta 512 px, re-codificada en WebP y sin EXIF), quitarla, y elegir uno de 12 avatares
  originales agrupados como «Hombre», «Mujer» y «Neutros» solo para presentarlos; sin elección, iniciales sobre un
  color. No se infiere ni se guarda el género. La foto o el avatar aparecen en el feed, el detalle (con enlace al
  perfil), la lista de chats y la cabecera del chat.
- API: `GET/PATCH /api/cuentas/me/perfil`, `PUT/DELETE /api/cuentas/me/foto`, `GET /api/perfiles/{nickname}` y
  `GET /api/perfiles/{nickname}/foto` (con sesión, `nosniff`). Los DTO del feed, el detalle y los chats incluyen
  `apariencia_autor` / `apariencia_contraparte`.
- Tokens `--lb-color-avatar-1…6` (claro y oscuro) para el fondo de las iniciales.
- **Fase 3 — Imágenes en publicaciones:** hasta 3 imágenes JPG/PNG/WebP de hasta 5 MB por publicación,
  validadas por contenido, re-codificadas sin EXIF y comprimidas en el navegador si superan 4 MB; vista previa con
  botón para quitar cada una; miniatura y cantidad en el feed; galería con miniaturas en el detalle.
- Al reportar una publicación, sus imágenes se copian al área de retención (EA-05 las borra al vencer el plazo).
- EA-03 borra además las imágenes de las publicaciones vencidas o cerradas.
- **Fase 4 — Chat estilo Messenger:** burbujas agrupadas por autor con la foto o el avatar de la otra persona
  junto al último mensaje de cada grupo; hora y estado «Enviado» / «Visto» (según su `lastReadAt`); selector de
  32 emojis Unicode (sin librerías) y paquete propio de 20 stickers SVG con nombre accesible; documentos PDF,
  DOCX, XLSX, PPTX y TXT de hasta 10 MB validados por contenido (se rechazan ejecutables, Office con macros y Office
  antiguo), descargados como adjunto con `nosniff` solo por los dos participantes y mostrados como tarjeta con
  icono, nombre y tamaño.
- Los reportes de chat conservan los documentos y los stickers; EA-03 borra los documentos de los chats expirados.
- **Fase 5 — Despliegue portable:** `docker-compose.yml` con la app (gunicorn + workers de uvicorn), MongoDB 7
  como replica set con volumen, MinIO (bucket privado creado al arrancar), Caddy con HTTPS automático, un servicio
  `tareas` que ejecuta EA-03/EA-05/EA-07 y, en el perfil `dev`, Mailpit; perfil `prod` para dominio y SMTP reales
  y perfil opcional `tunel` (Cloudflare Tunnel). `Dockerfile`, `.env.example` completo y comentado,
  `docs/DESPLIEGUE.md` paso a paso (incluye Cloudflare Tunnel y Tailscale), `scripts/crear_usuario.py` y
  `scripts/verificar_despliegue.py`.
- `SMTP_TLS` (`starttls`, `ssl` o `ninguno`; `ninguno` no se permite en producción).
- **Fase 6 — Migración de datos:** `scripts/backup.sh` (mongodump comprimido + copia del bucket de MinIO +
  manifiesto, en un paquete fechado con rotación de 7 días) y `scripts/restore.sh` (reemplaza base y bucket; acepta
  también los volcados de la v1). Migraciones versionadas en `scripts/migraciones/NNN_descripcion.py`, idempotentes,
  aplicadas al arrancar con bloqueo entre procesos y registradas en `schema_migrations`; `scripts/migrar.py`.
  Migración `001_v1_a_v2`. Prueba completa con Docker: respaldo en un contenedor, restauración en otro limpio y
  restauración de un respaldo real de la v1.
- **Fase 7 — Pruebas finales:** `scripts/seed_demo.py` (4 cuentas con avatar, publicaciones con imágenes y chats con
  emojis, stickers y documentos), recorrido completo en el navegador contra el compose levantado desde cero
  (`tests/despliegue/test_recorrido_compose.py`, capturas en `docs/demo/`), 96 capturas de diseño regeneradas
  (16 páginas, incluida la del perfil público) y auditoría de cumplimiento actualizada para la v2.0.0.

### Changed
- Política de privacidad: el estado «visto» y los documentos del chat (publicar una versión nueva de los términos).
- La app aplica las migraciones pendientes al arrancar (también en Vercel: `scripts/migraciones` se incluye).
- `docker-compose.yml`: `ARCHIVO_ENV` permite levantar una segunda instancia con otro archivo de variables.
- `.env.example` reescrito para el despliegue con Docker Compose (valores de dev, notas `[PROD]` en su propia línea).
- S3 con endpoint propio usa direcciones por ruta (`STORAGE_ESTILO_DIRECCION` lo puede forzar).
- El validador `$jsonSchema` de `accounts` incluye `bio` (≤ 160), `avatar` (del catálogo) y `photo`.
- `GET /api/chats/{id}` devuelve `visto_hasta`; los mensajes incluyen `sticker`, `sticker_url` y `documento`.
- El chat expone al otro participante cuándo se leyó su mensaje (la política de privacidad lo informa).
- `POST /api/publicaciones` acepta también `multipart/form-data` (campo `imagenes`); el JSON de v1 sigue
  funcionando igual.
- Términos y política de privacidad: declaran la foto, el avatar, la biografía y la fecha de ingreso como datos
  tratados y que los demás los ven (RN-31). **Hay que subir `TERMINOS_VERSION`** al desplegar.
- `/` sin sesión muestra la portada (antes redirigía al inicio de sesión).
- En tableta (768–1023 px) el menú con sesión muestra solo textos y «Cerrar sesión» como icono, para que quepa.
- axe-core con wcag22aa se ejecuta en modo claro y oscuro.

## [1.0.0] - 2026-11-10

MVP según el SRS v1.9 (136 RF, 50 RN y 38 RNF; ver `docs/auditoria_cumplimiento.md`). Tag `v1.0.0`.

### Added
- **Acceso y cuenta:** registro con correo institucional y activación por enlace, inicio y cierre de sesión con
  sesiones simultáneas, bloqueo tras 5 intentos fallidos (ventana móvil de 15 min), recuperación de contraseña por
  enlace, edición del nickname, términos y política de privacidad versionados.
- **Publicaciones:** tipos Necesito / Ofrezco / Actividad, duración fija de 24 h, máximo de activas configurable,
  cierre manual.
- **Feed «Ahora»:** bloques de 20 con cursor, filtro por tipo, actualización automática, detalle.
- **Chat 1 a 1:** primer mensaje al responder, texto o imagen (JPG/PNG/WebP ≤ 5 MB, sin EXIF), expiración tras
  24 h sin mensajes con aviso previo, indicador de no leídos.
- **Reportes:** de publicaciones y chats, con instantánea conservada 7 días y purga automática.
- **Configuración técnica** por variables de entorno con rangos validados; reloj de pruebas (`ENTORNO=pruebas`).
- **Automatismos:** EA-03, EA-05 y EA-07 por cron y al arrancar; purga de sesiones con retención de 30 días.
- **Interfaz:** mobile-first (360/768/1024), WCAG 2.2 AA verificado con axe-core, catálogo de textos es-PE con
  fechas en America/Lima, ayuda consistente, tokens de diseño exportables a Figma.
- **Operación:** respaldo con `mongodump` y workflow diario cifrado, prueba de carga con Locust, pruebas e2e en
  Chromium, Firefox y WebKit.

[Unreleased]: https://example.invalid/la-banca/compare/v2.6.0...HEAD
[2.6.0]: https://example.invalid/la-banca/compare/v2.5.0...v2.6.0
[2.5.0]: https://example.invalid/la-banca/compare/v2.4.1...v2.5.0
[2.4.1]: https://example.invalid/la-banca/compare/v2.4.0...v2.4.1
[2.4.0]: https://example.invalid/la-banca/compare/v2.3.0...v2.4.0
[2.3.0]: https://example.invalid/la-banca/compare/v2.2.0...v2.3.0
[2.2.0]: https://example.invalid/la-banca/compare/v2.1.0...v2.2.0
[2.1.0]: https://example.invalid/la-banca/compare/v2.0.0...v2.1.0
[2.0.0]: https://example.invalid/la-banca/compare/v1.0.0...v2.0.0
[1.0.0]: https://example.invalid/la-banca/releases/tag/v1.0.0
