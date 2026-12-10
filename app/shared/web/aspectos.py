"""Aspectos transversales (AOP, S4 — SEMANA 02; v2.4, ADR-024). Se registran como middlewares en app/main.py y
envuelven a todos los casos de uso sin tocar su código:

- `registrar_solicitud`: log estructurado (una línea JSON por solicitud) con request_id, que también vuelve en la
  cabecera X-Request-ID para rastrear un error de punta a punta.
- `cabeceras_seguridad`: CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy y Permissions-Policy.
- `limitar_solicitudes`: límite por ventana fija en las acciones que se pueden abusar (registro, login, publicar,
  responder, mensajes, reportes, bloqueos, cambio de contraseña). El conteo se guarda en Mongo (rate_limits, con TTL) para que valga
  con varios workers. LIMITE_SOLICITUDES=off lo apaga (pruebas de punta a punta). Si Mongo falla, deja pasar.
"""
import hashlib
import json
import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from app.shared.config.provider import variable

log = logging.getLogger("la_banca.http")
Siguiente = Callable[[Request], Awaitable[Response]]

# --- 1. Log estructurado con request_id ----------------------------------------------------------------------
_ID_VALIDO = re.compile(r"^[A-Za-z0-9-]{8,64}$")
SIN_LOG = ("/static/", "/api/salud")


async def registrar_solicitud(request: Request, siguiente: Siguiente) -> Response:
    entrante = request.headers.get("x-request-id", "")
    request_id = entrante if _ID_VALIDO.match(entrante) else uuid.uuid4().hex
    request.state.request_id = request_id
    inicio = time.perf_counter()
    estado = 500
    try:
        respuesta = await siguiente(request)
        estado = respuesta.status_code
        respuesta.headers["X-Request-ID"] = request_id
        return respuesta
    finally:
        if not request.url.path.startswith(SIN_LOG):
            log.info(json.dumps({"request_id": request_id, "metodo": request.method, "ruta": request.url.path,
                                 "estado": estado, "ms": round((time.perf_counter() - inicio) * 1000, 1)}))


# --- 2. Cabeceras de seguridad HTTP ----------------------------------------------------------------------------
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",                 # sin scripts en línea (el del tema está en /static/js/tema.js)
    "style-src 'self'",
    "img-src 'self' data: blob:",        # blob: vistas previas de imágenes antes de subirlas
    "media-src 'self' blob:",            # video y audio (vista previa y grabación)
    "connect-src 'self' ws: wss:",       # fetch y el WebSocket de la videollamada
    "font-src 'self' data:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])
CABECERAS = {
    "Content-Security-Policy": CSP,
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(self), microphone=(self), geolocation=(self)",  # videollamada y GPS
}


async def cabeceras_seguridad(request: Request, siguiente: Siguiente) -> Response:
    respuesta = await siguiente(request)
    for nombre, valor in CABECERAS.items():
        respuesta.headers.setdefault(nombre, valor)
    return respuesta


# --- 3. Límite de solicitudes (anti-spam) ------------------------------------------------------------------------
# (método, ruta, regla, máximo, ventana en segundos, por: "ip" o "sesion")
REGLAS = [
    ("POST", re.compile(r"^/api/cuentas$"), "registro", 30, 3600, "ip"),
    ("POST", re.compile(r"^/api/sesiones$"), "login", 60, 600, "ip"),
    ("POST", re.compile(r"^/api/(contrasena/recuperar|cuentas/activacion/reenviar)$"), "correos", 20, 3600, "ip"),
    ("POST", re.compile(r"^/api/publicaciones$"), "publicar", 10, 3600, "sesion"),
    ("PATCH", re.compile(r"^/api/publicaciones/[^/]+$"), "editar", 20, 3600, "sesion"),
    ("POST", re.compile(r"^/api/publicaciones/[^/]+/respuestas$"), "responder", 30, 3600, "sesion"),
    ("POST", re.compile(r"^/api/chats/[^/]+/mensajes$"), "mensajes", 30, 60, "sesion"),
    ("POST", re.compile(r"^/api/((publicaciones|chats)/[^/]+/reportes|videollamada/reportes)$"), "reportes", 20, 3600,
     "sesion"),
    ("PUT", re.compile(r"^/api/bloqueos/[^/]+$"), "bloqueos", 30, 3600, "sesion"),
    ("PUT", re.compile(r"^/api/cuentas/me/contrasena$"), "contrasena", 10, 900, "sesion"),  # v2.6 (CU-31)
]
MSG_LIMITE = "Hiciste demasiadas solicitudes seguidas. Espera un momento y vuelve a intentarlo"


def regla_para(metodo: str, ruta: str):
    return next((r for r in REGLAS if r[0] == metodo and r[1].match(ruta)), None)


def _sujeto(request: Request, por: str) -> str:
    from app.shared.security.session import COOKIE_SESION

    cookie = request.cookies.get(COOKIE_SESION) if por == "sesion" else None
    if cookie:
        return "s:" + hashlib.sha256(cookie.encode()).hexdigest()[:32]
    return "ip:" + (request.client.host if request.client else "desconocida")


async def limitar_solicitudes(request: Request, siguiente: Siguiente) -> Response:
    regla = regla_para(request.method, request.url.path)
    if regla is None or (variable("LIMITE_SOLICITUDES") or "").strip().lower() == "off":
        return await siguiente(request)
    _, _, nombre, maximo, ventana, por = regla
    try:
        from app.shared.clock import get_clock
        from app.shared.db.mongo import base_de_datos
        from app.shared.db.social import MongoContadores

        ahora = get_clock().ahora()
        total = await MongoContadores(base_de_datos()).sumar(nombre, _sujeto(request, por), ventana, ahora)
    except Exception:  # sin Mongo no se bloquea a nadie: el límite es una protección extra
        log.warning("No se pudo contar la solicitud para el límite «%s»", nombre)
        return await siguiente(request)
    if total > maximo:
        from app.shared.web.i18n import traducir_api

        espera = ventana - int(ahora.timestamp()) % ventana
        return JSONResponse({"detail": traducir_api(MSG_LIMITE), "codigo": "limite_solicitudes"}, status_code=429,
                            headers={"Retry-After": str(espera)})
    return await siguiente(request)
