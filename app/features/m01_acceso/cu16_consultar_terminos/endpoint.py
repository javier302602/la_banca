"""CU-16 — Consultar términos de uso y política de privacidad. Controlador MVC (APIRouter)."""
from fastapi import APIRouter, Depends, Request

from app.shared.config.moderacion import NORMAS, canal_apelacion
from app.shared.config.provider import variable
from app.shared.domain.entities import UMBRAL_CUARENTENA, VENTANA_EDICION
from app.shared.security.session import SesionActual, get_sesion_opcional
from app.shared.web.plantillas import render

from .handler import ConsultarTerminosHandler
from .repository import leer_terminos
from .request import TerminosResponse

router = APIRouter(tags=["M01 Acceso"])


def get_handler() -> ConsultarTerminosHandler:
    return ConsultarTerminosHandler(variable("TERMINOS_VERSION"), variable("TERMINOS_FECHA"), leer_terminos,
                                    variable("CANAL_ARCO"))


@router.get("/api/terminos", response_model=TerminosResponse, status_code=200)
async def consultar_terminos(handler: ConsultarTerminosHandler = Depends(get_handler)) -> TerminosResponse:
    return await handler.handle()


@router.get("/ayuda", include_in_schema=False)
async def pagina_ayuda(request: Request, sesion: SesionActual | None = Depends(get_sesion_opcional)):
    """Ayuda (WCAG 3.2.6 ayuda consistente, Nielsen H10): enlazada desde el pie de todas las páginas."""
    return render(request, "m01_acceso/ayuda.html", sesion)


@router.get("/normas", include_in_schema=False)
async def pagina_normas(request: Request, sesion: SesionActual | None = Depends(get_sesion_opcional)):
    """Normas de la Comunidad (v2.4, ADR-024): qué no se permite, cómo se modera, sanciones y apelación."""
    return render(request, "m01_acceso/normas.html", sesion, normas=list(NORMAS), canal_apelacion=canal_apelacion(),
                  umbral=UMBRAL_CUARENTENA, minutos_edicion=int(VENTANA_EDICION.total_seconds() // 60))


@router.get("/terminos", include_in_schema=False)
async def pagina_terminos(request: Request, sesion: SesionActual | None = Depends(get_sesion_opcional),
                          handler: ConsultarTerminosHandler = Depends(get_handler)):
    return render(request, "m01_acceso/terminos.html", sesion, terminos=await handler.handle())
