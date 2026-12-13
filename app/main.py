"""Punto de entrada: crea la app FastAPI e incluye el router de cada slice y job."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.features.m01_acceso.cu01_registrar_cuenta.endpoint import router as cu01_registrar_cuenta
from app.features.m01_acceso.cu02_iniciar_sesion.endpoint import router as cu02_iniciar_sesion
from app.features.m01_acceso.cu03_cerrar_sesion.endpoint import router as cu03_cerrar_sesion
from app.features.m01_acceso.cu04_editar_nickname.endpoint import router as cu04_editar_nickname
from app.features.m01_acceso.cu31_cambiar_contrasena.endpoint import router as cu31_cambiar_contrasena
from app.features.m01_acceso.cu16_consultar_terminos.endpoint import router as cu16_consultar_terminos
from app.features.m01_acceso.cu17_activar_cuenta.endpoint import router as cu17_activar_cuenta
from app.features.m01_acceso.cu18_recuperar_contrasena.endpoint import router as cu18_recuperar_contrasena
from app.features.m02_publicaciones.cu05_crear_publicacion.endpoint import router as cu05_crear_publicacion
from app.features.m02_publicaciones.cu06_ver_mis_publicaciones.endpoint import router as cu06_ver_mis_publicaciones
from app.features.m02_publicaciones.cu07_cerrar_publicacion.endpoint import router as cu07_cerrar_publicacion
from app.features.m03_feed.cu08_consultar_feed.endpoint import router as cu08_consultar_feed
from app.features.m03_feed.cu09_ver_detalle_publicacion.endpoint import router as cu09_ver_detalle_publicacion
from app.features.m02_publicaciones.cu21_reaccionar_publicacion.endpoint import router as cu21_reaccionar_publicacion
from app.features.m02_publicaciones.cu29_editar_publicacion.endpoint import router as cu29_editar_publicacion
from app.features.m04_chat.cu10_responder_publicacion.endpoint import router as cu10_responder_publicacion
from app.features.m04_chat.cu11_enviar_mensaje.endpoint import router as cu11_enviar_mensaje
from app.features.m04_chat.cu12_ver_mis_chats.endpoint import router as cu12_ver_mis_chats
from app.features.m04_chat.cu22_compartir_ubicacion.endpoint import router as cu22_compartir_ubicacion
from app.features.m08_videollamada.cu23_videollamada.endpoint import router as cu23_videollamada
from app.features.m08_videollamada.cu24_reportar_videollamada.endpoint import router as cu24_reportar_videollamada
from app.features.m09_admin.cu25_panel_reportes.endpoint import router as cu25_panel_reportes
from app.features.m09_admin.cu26_moderar_reporte.endpoint import router as cu26_moderar_reporte
from app.features.m09_admin.cu27_historial_moderacion.endpoint import router as cu27_historial_moderacion
from app.features.m05_reportes.cu13_reportar_publicacion.endpoint import router as cu13_reportar_publicacion
from app.features.m05_reportes.cu14_reportar_chat.endpoint import router as cu14_reportar_chat
from app.features.m06_configuracion.cu15_configurar_parametros.endpoint import router as cu15_configurar_parametros
from app.features.m07_perfiles.cu19_editar_perfil.endpoint import router as cu19_editar_perfil
from app.features.m07_perfiles.cu20_ver_perfil.endpoint import router as cu20_ver_perfil
from app.features.m07_perfiles.cu30_bloquear_usuario.endpoint import router as cu30_bloquear_usuario
from app.jobs.ea03_limpiar_chats_expirados.endpoint import router as ea03_limpiar_chats_expirados
from app.jobs.ea05_depurar_contenido_reportado.endpoint import router as ea05_depurar_contenido_reportado
from app.jobs.ea07_eliminar_cuentas_no_activadas.endpoint import router as ea07_eliminar_cuentas_no_activadas
from app.jobs.arranque import programar_al_arrancar
from app.salud import router as salud
from app.shared.security.session import sesion_de_pagina_de_error
from app.shared.config.provider import nivel_log, verificar_entorno
from app.shared.contenedor import obtener_contenedor
from app.shared.version import VERSION
from app.shared.db.migraciones import aplicar_al_arrancar as aplicar_migraciones_al_arrancar
from app.shared.db.mongo import asegurar_indices_una_vez
from app.shared.domain.errors import ErrorDominio
from app.pruebas.reloj import router as reloj_de_pruebas
from app.shared.web.aspectos import cabeceras_seguridad, limitar_solicitudes, registrar_solicitud
from app.shared.web.https import forzar_https
from app.shared.web.i18n import t, traducir_api
from app.shared.web.idioma import idioma_de_la_solicitud, router as idioma
from app.shared.web.plantillas import plantillas
from app.shared.web.problem_details import respuesta_error
from app.shared.web.validacion import mensaje_en_espanol

logging.basicConfig(level=nivel_log())
verificar_entorno()  # valida selectores en todos los ambientes y exige proveedores reales en ENTORNO=produccion
RAIZ = Path(__file__).resolve().parent.parent
log = logging.getLogger("la_banca.app")


@asynccontextmanager
async def lifespan(aplicacion: FastAPI):
    aplicacion.state.contenedor = obtener_contenedor()
    await asegurar_indices_una_vez()
    await aplicar_migraciones_al_arrancar()  # SRS v2.0: scripts/migraciones/NNN_*.py pendientes, en orden
    programar_al_arrancar()  # RNF-FIA-02: plazos vencidos durante una caída, sin esperar al cron
    yield


app = FastAPI(title="La Banca", version=VERSION, lifespan=lifespan)
app.state.contenedor = obtener_contenedor()
# Aspectos transversales (AOP, ADR-024). El último registrado envuelve a los demás: el log mide todo y el
# límite de solicitudes corre ya con el idioma fijado (su mensaje se traduce).
app.middleware("http")(limitar_solicitudes)  # v2.4: anti-spam con conteo en Mongo
app.middleware("http")(idioma_de_la_solicitud)  # S22: es-PE / en-US según la cookie banca_idioma
app.middleware("http")(cabeceras_seguridad)  # v2.4: CSP, X-Frame-Options, nosniff, Referrer-Policy
app.middleware("http")(forzar_https)  # RNF-SEG-03: HTTP → HTTPS y HSTS en producción
app.middleware("http")(registrar_solicitud)  # v2.4: log estructurado con request_id


@app.exception_handler(ErrorDominio)
async def manejar_error_dominio(request: Request, error: ErrorDominio) -> JSONResponse:
    return respuesta_error(request, error.status, traducir_api(error.mensaje), error.codigo, error.extra)


@app.exception_handler(PyMongoError)
async def manejar_error_bd(request: Request, _: PyMongoError) -> JSONResponse:
    """RNF-SEG: falla sin exponer URIs, colecciones ni trazas de infraestructura al cliente."""
    log.error("Fallo de persistencia en %s %s", request.method, request.url.path)
    mensaje = traducir_api("Servicio temporalmente no disponible. Intenta de nuevo en unos momentos")
    return respuesta_error(request, 503, mensaje, "servicio_no_disponible")


ERRORES_HTTP = {404: "no_encontrado", 405: "metodo_no_permitido"}  # RNF-USA-05: textos en el catálogo i18n
PREFIJOS_SIN_PAGINA = ("/api/", "/jobs/", "/static/")


@app.exception_handler(StarletteHTTPException)
async def manejar_http(request: Request, error: StarletteHTTPException):
    """404 y 405 en español: página HTML al navegar, JSON en /api, /jobs y /static. Otros códigos se conservan."""
    if error.status_code not in ERRORES_HTTP:
        return JSONResponse({"detail": error.detail}, status_code=error.status_code, headers=error.headers)
    codigo, mensaje = ERRORES_HTTP[error.status_code], t(f"error.{error.status_code}.mensaje")
    if request.url.path.startswith(PREFIJOS_SIN_PAGINA) or request.url.path in ("/api", "/jobs"):
        return JSONResponse({"detail": mensaje, "codigo": codigo}, status_code=error.status_code, headers=error.headers)
    sesion = await sesion_de_pagina_de_error(request)
    return plantillas.TemplateResponse(
        request, "error.html", {"sesion": sesion, "codigo": error.status_code},
        status_code=error.status_code, headers={**(error.headers or {}), "Cache-Control": "no-store"})


@app.exception_handler(RequestValidationError)
@app.exception_handler(ValidationError)
async def manejar_validacion(request: Request, error: RequestValidationError | ValidationError) -> JSONResponse:
    """422 con el mensaje del SRS en español; en en-US, traducido si está en el catálogo (S22)."""
    inicio = 1 if isinstance(error, RequestValidationError) else 0
    errores = []
    for e in error.errors():
        errores.append({"campo": ".".join(str(p) for p in e.get("loc", [])[inicio:]),
                        "mensaje": traducir_api(mensaje_en_espanol(e))})
    detalle = errores[0]["mensaje"] if errores else "Datos inválidos"
    return respuesta_error(request, 422, detalle, "validacion", {"errores": errores})


for router in [
    cu01_registrar_cuenta, cu02_iniciar_sesion, cu03_cerrar_sesion, cu04_editar_nickname, cu31_cambiar_contrasena,
    cu16_consultar_terminos, cu17_activar_cuenta, cu18_recuperar_contrasena,
    cu05_crear_publicacion, cu06_ver_mis_publicaciones, cu07_cerrar_publicacion, cu21_reaccionar_publicacion,
    cu29_editar_publicacion,
    cu08_consultar_feed, cu09_ver_detalle_publicacion,
    cu10_responder_publicacion, cu11_enviar_mensaje, cu12_ver_mis_chats, cu22_compartir_ubicacion,
    cu13_reportar_publicacion, cu14_reportar_chat, cu15_configurar_parametros,
    cu19_editar_perfil, cu20_ver_perfil, cu30_bloquear_usuario, cu23_videollamada, cu24_reportar_videollamada,
    cu25_panel_reportes, cu26_moderar_reporte, cu27_historial_moderacion,
    ea03_limpiar_chats_expirados, ea05_depurar_contenido_reportado, ea07_eliminar_cuentas_no_activadas,
    idioma,  # S22: selector de idioma de la cabecera
    reloj_de_pruebas,  # RNF-MAN-02: solo responde con ENTORNO=pruebas
    salud,
]:
    app.include_router(router)

app.mount("/static", StaticFiles(directory=RAIZ / "web" / "static"), name="static")
