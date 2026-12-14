# Sesión 30 · Práctica Integradora 4 (PI4) — Prueba de concepto transversal

**Sistema:** La Banca (`v2.7.0`) · **Unidad IV** · **Decisión:** [ADR-030](ADR-030.md)

## 1. Propósito y alcance demostrado

La Banca demuestra una ejecución completa **de extremo a extremo en todas las capas aplicables**: GUI HTML/JS (`web/templates/` + `web/static/js/`) → Presentación FastAPI (`endpoint.py` + `request.py` DTOs) → Aplicación (`handler.py`) → Dominio (`entities.py`, `reglas.py`, `contracts.py`) → Datos e infraestructura (`repository.py`, `mapeo.py`, MongoDB 7 `rs0` con 19 esquemas `$jsonSchema` y MinIO/S3).

## 2. Recorrido observable del flujo principal (`CU-05 → CU-08`)

1. **GUI (`web/templates/m02_publicaciones/crear_publicacion.html` + `publicar.js`):** captura `tipo`, `titulo`, `descripcion` y adjuntos opcionales, ejecutando validación previa en navegador.
2. **Presentación (`cu05/endpoint.py` + `request.py`):** valida `CrearPublicacionRequest`, lee la sesión autenticada (`get_sesion_actual`) y la cabecera opcional `Idempotency-Key`, y delega en `CrearPublicacionHandler.ejecutar()`.
3. **Aplicación (`cu05/handler.py`):** consulta `IIdempotenciaStore`, ejecuta `IFiltroModeracion.verificar()` (Capa 1), valida firmas binarias de archivos, verifica huellas retiradas SHA-256 y anti-duplicados, y solicita creación atómica con cupo (`crear_si_hay_cupo`).
4. **Dominio (`entities.py`, `reglas.py`):** asigna vigencia fija de 24 h (`DURACION_PUBLICACION`), estado `ACTIVE` o `EN_REVISION` y código correlativo `LB-n`.
5. **Persistencia (`cu05/repository.py`, `mongo.py`, `mapeo.py`):** ejecuta transacción ACID (`en_transaccion`) incrementando `counters` y escribiendo el documento validado por `$jsonSchema` en `publications`.
6. **Respuesta y recuperación (`cu08_consultar_feed`):** retorna `201 Created` (`200` + `Idempotent-Replayed: true` en reintento idéntico) y la consulta `GET /api/feed` / `/feed` recupera el aviso persistido excluyendo autores bloqueados (`user_blocks`) y ocultando publicaciones `EN_REVISION`.

## 3. Ejecución reproducible desde carpeta limpia

```bash
# Opción A: Con Docker Compose (MongoDB rs0 + MinIO + App + Caddy + Mailpit + Tareas)
cp .env.example .env.docker
ARCHIVO_ENV=.env.docker docker compose --env-file .env.docker up -d --build

# Opción B: Pruebas automatizadas en local (sin Mongo/Docker externo)
python -m venv .venv
.\.venv\Scripts\pytest.exe -v   # Linux/macOS: .venv/bin/pytest -v
```

La integración continua en [.github/workflows/ci.yml](../../../.github/workflows/ci.yml) automatiza en cada `push`/`pull_request` tanto las pruebas unitarias/arquitectónicas (`pytest -v`) como las pruebas de integración real contra **MongoDB 7 Replica Set (`rs0`)** (`pytest -m e2e --ignore=tests/e2e/navegador -v`).

## 4. Distinción explícita: diseñado, implementado, ejecutado y verificado

| Nivel | Estado real en `v2.7.0` | Evidencia exacta |
| --- | --- | --- |
| **Diseñado** | Completo | `SRS v2.1`, `docs/unidad3/` (`ADR-017..024`), `docs/unidad4/` (`ADR-025..030`). |
| **Implementado** | Completo | `31` casos de uso (`m01`–`m09`), `19/19` `$jsonSchema`, `ContenedorDependencias`, `Idempotency-Key`, RFC 9457, `ci.yml`. |
| **Ejecutado localmente** | Suite unitaria, arquitectura, trazabilidad, contratos e i18n | `pytest` ejecutado localmente en `.venv` (incluyendo `test_arquitectura.py`, `test_unidad4_s25_s30.py`, `test_unidad4_trazabilidad.py`). |
| **Ejecutado contra MongoDB real / navegador** | Preparado en CI y suite `tests/e2e/` | Workflow `.github/workflows/ci.yml` (`integracion-mongo`) cuando corre en GitHub Actions o localmente con Docker Desktop encendido. |

## 5. Respuestas a las preguntas de sustentación individual (Guía S30 §12)

1. **¿Cuál requisito obliga a almacenar el dato y qué consulta lo recupera?** `RF-PUB-05`/`RF-FED-01`: `CrearPublicacionRepository.crear_si_hay_cupo` persiste en `publications` dentro de transacción ACID y `MongoConsultarFeedRepository.listar_feed` consulta con el índice compuesto `ix_publications_feed` filtrando `status="ACTIVE"` y `expiresAt > ahora`.
2. **¿Dónde se valida el título si un cliente evita HTML?** En el backend en dos capas: `CrearPublicacionRequest._titulo` (`Pydantic`, `1..80` caracteres normalizados), `FiltroAutomatico.verificar` (Capa 1), más la restricción física `$jsonSchema` (`minLength: 1`, `maxLength: 80`) en MongoDB.
3. **¿Qué falla si se modifica el DTO sin actualizar el contrato HTTP?** Falla la validación automática de contratos/esquemas OpenAPI (`PublicacionResponse`), las aserciones de `test_s26_*` y `test_s29_*` y el frontend `app.js` que consume los campos declarados.
4. **¿Cómo se ha verificado la persistencia más allá de una variable en memoria?** Mediante las pruebas de integración `tests/e2e/test_flujo_completo.py`, `test_v24_moderacion.py` y `test_respaldo_restauracion.py` contra un Replica Set MongoDB 7 real (ejecutadas también en el job `integracion-mongo` de CI).
5. **¿Por qué el diseño es suficiente y qué faltaría para operar 24/7 en producción universitaria?** Cubre autenticación institucional, moderación en 3 capas, HTTPS/Caddy, backups GPG y monitoreo `/api/salud`; para operación institucional formal faltaría definir métricas Prometheus/alertas externas, política de retención aprobada y prueba cronometrada presencial completa en campo.

## Artefactos

- [recorrido_e2e_pi4.mmd](recorrido_e2e_pi4.mmd) ([imagen PNG](recorrido_e2e_pi4.png))
- [trazabilidad.csv](trazabilidad.csv)
- [pruebas_pi4.csv](pruebas_pi4.csv)
- [checklist.csv](checklist.csv)
- [revision_por_pares.md](revision_por_pares.md)
- [ADR-030.md](ADR-030.md)
