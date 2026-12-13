"""Respuestas de error JSON y soporte negociado para RFC 9457 Problem Details (S26).

Conserva el formato habitual `{"detail", "codigo", ...}` para clientes existentes y entrega
`application/problem+json` cuando la solicitud declara `Accept: application/problem+json`.
"""
from fastapi import Request
from fastapi.responses import JSONResponse

TITULOS_HTTP = {
    400: "Solicitud inválida",
    401: "No autenticado",
    403: "Acceso denegado",
    404: "Recurso no encontrado",
    405: "Método no permitido",
    409: "Conflicto de estado",
    410: "Recurso no disponible",
    422: "Error de validación",
    429: "Demasiadas solicitudes",
    503: "Servicio temporalmente no disponible",
}


def pide_problem_json(request: Request) -> bool:
    return "application/problem+json" in (request.headers.get("accept") or "").lower()


def respuesta_error(
    request: Request,
    status: int,
    detail: str,
    codigo: str,
    extra: dict | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    datos = extra or {}
    if not pide_problem_json(request):
        return JSONResponse({"detail": detail, "codigo": codigo, **datos}, status_code=status, headers=headers)
    cuerpo = {
        "type": f"https://labanca.unas.edu.pe/problemas/{codigo}",
        "title": TITULOS_HTTP.get(status, "Error en la solicitud"),
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "codigo": codigo,
        **datos,
    }
    return JSONResponse(cuerpo, status_code=status, media_type="application/problem+json", headers=headers)
