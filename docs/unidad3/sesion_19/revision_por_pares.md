# Registro de revisión · Sesión 19

**Fecha** · 28 de noviembre de 2026  
**Revisor** · grupo  
**Material revisado** · [inventario_contenidos.csv](inventario_contenidos.csv), [mapa_sitio.mmd](mapa_sitio.mmd), [rutas_navegacion.csv](rutas_navegacion.csv), [escenarios.csv](escenarios.csv), [flujo_registro.mmd](flujo_registro.mmd), [puntos_interaccion.csv](puntos_interaccion.csv), [wireflow.mmd](wireflow.mmd), [trazabilidad_gui.csv](trazabilidad_gui.csv), [ADR-019.md](ADR-019.md) y [lamina_arquitectura_y_wireflow_s19.pdf](lamina_arquitectura_y_wireflow_s19.pdf).

| Criterio verificable | Estado | Observación / hallazgo | Cambio registrado |
|---|---|---|---|
| El usuario encuentra Publicar y Seguimiento sin ayuda | C | La barra principal expone «Ahora», «Publicar», «Mis publicaciones» y «Mis chats» en primer nivel; el pie conserva «Ayuda» y «Términos» en el mismo orden. | Se integró el enlace directo «Ir a Mis publicaciones» cuando el cupo llega a `3 de 3`. |
| El mapa es consistente con roles, tareas y alcance v1.9 | C | Se excluyeron `/admin` y `/videollamada` (`LIM-03`, `LIM-04`, `PA-34`) y se mantuvo la activación por enlace (`RN-02`) en coherencia con S17 y S18. | Se desambiguó «Cerrar publicación» frente a «Cerrar sesión» y se incorporó el cierre desde el Detalle propio (`#15`). |
| Cada decisión tiene rutas explícitas y sin callejones | C | Todos los rombos del flujo `F-01` (`¿Sesión activa?`, `¿Cupo < 3?`, `¿Cancelar?`, `¿Datos válidos?`, `¿Servidor confirma?`) cuentan con ramas `Sí / No` rotuladas. | Se añadió comprobación de borrador antes de descartar cambios al pulsar «Cancelar». |
| El flujo contempla validación, fallo técnico y retorno | C | Los errores muestran mensaje específico junto al campo y conservan los valores ingresados; ante fallo de red se ofrece «Reintentar publicación». | Se agregó tarjeta de contexto en «Responder» (`#3`) y «Reportar» (`#19`), y retorno seguro `≥ 24×24 px` en todas las vistas. |
| Existe trazabilidad verificable con pruebas | P | Los requisitos `RF-*`, `RNF-USA-*` y `WCAG 2.2` quedan trazados a pantallas `GUI-00`–`08`, puntos `P-01`–`P-06` y capturas. | **Pendiente:** ejecutar *tree testing* y *first-click test* con estudiantes externos (S22); esta revisión corresponde a inspección y recorrido cognitivo. |

**Evidencia** · Láminas `1 / 4` a `4 / 4` de [lamina_arquitectura_y_wireflow_s19.pdf](lamina_arquitectura_y_wireflow_s19.pdf), contrastadas con la especificación v1.9 y el registro heurístico [01_nielsen_gestalt.md](../../investigacion/01_nielsen_gestalt.md).
