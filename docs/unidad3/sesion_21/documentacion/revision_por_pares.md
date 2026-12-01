# Revisión por pares — Sesión 21 (La Banca)

- **Proyecto:** La Banca (FIIS–UNAS · IS040603, Unidad III)
- **Objeto revisado:** Paquete de prototipo de alta fidelidad S21 (`prototipo/`, `documentacion/`, `evidencias/`)
- **Referencia:** Guía práctica y rúbrica de la Sesión 21, continuidad con [ADR-019](ADR-019-referencia.md) y [ADR-020](ADR-020-referencia.md)

## 1. Resumen de verificación

| Aspecto | Estado | Hallazgo principal |
| --- | --- | --- |
| Flujo de 3 pantallas (`GUI-01` → `GUI-02` → `GUI-03`) | Cumple | Navegación completa en `prototipo/index.html` y 5 evidencias (`EV-01` a `EV-05`). |
| Biblioteca mínima (tokens + componentes) | Cumple con observaciones | Tokens en claro verificados con WCAG AA; `color-border` (`1.47:1`) solo decorativo y el modo oscuro requiere ajustes en `.eyebrow` y `.skip`. |
| Variantes responsivas (390 / 768 / 1280 px) | Cumple con observaciones | Las 9 capturas responsivas muestran apilado sin scroll horizontal; se documenta la diferencia entre cortes locales (`480`/`800 px`, texto `15 px`) y `ADR-020` / `la_banca` v2.2 (`520`/`768`/`1024 px`, texto `16 px`). |
| Trazabilidad y pruebas (`TP-01`..`TP-10`) | Cumple | Completadas [matriz_trazabilidad.csv](matriz_trazabilidad.csv) y columnas `observado`/`evidencia`/`estado` en [pruebas.csv](pruebas.csv). |
| Reproducibilidad del paquete | Cumple | Se eliminó el doble anidamiento de carpetas, se unificaron los CSV a coma (`,`) y se repararon las rutas relativas de los ADR de referencia. |

## 2. Observaciones trasladadas a Sesión 22 (sin alterar la línea base)

Para preservar intacto `prototipo/` como línea base exacta (`prototipo_original/`) de la auditoría heurística y de usabilidad de la Sesión 22, las siguientes mejoras de implementación se registraron como hallazgos para S22 (y/o se atendieron directamente en `la_banca` v2.2):

1. Ortografía sin tildes en etiquetas del prototipo S21 (`H-07`).
2. Asociación formal de errores (`aria-describedby`, `role="alert"`, `aria-invalid`, `fieldset`/`legend`) y foco al primer campo inválido (`H-05`).
3. Estados dinámicos reales para cupo activo (`1 de 3` → `2 de 3`), tiempo relativo, lista de «Mis publicaciones» e insignia de «Mis chats» (`H-02`, `H-03`, `H-08`, `H-09`, `H-11`).
4. Contraste en modo oscuro para `.eyebrow` (`2.42:1`) y `.skip` (`1.92:1`) (`H-12`).
5. Alinear las longitudes mínimas de validación de título/descripción con el SRS v1.9 (`1–80` y `1–500`) y agregar soporte de localización `es-PE` / `en-US` (`H-01`, `H-04`, `H-06`, `H-10`).

El detalle estructurado por criterio consta en [revision_pares.csv](revision_pares.csv).
