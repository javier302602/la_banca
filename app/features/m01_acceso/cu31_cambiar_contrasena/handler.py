"""CU-31 — Cambiar la contraseña desde el perfil (v2.6, SC-26; en la v1.9 era V2 por LIM-10).

RF: RF-AUT-52 a RF-AUT-55
- Pide la contraseña actual; la nueva cumple RN-30 y debe ser distinta.
- 5 contraseñas actuales incorrectas en 15 min bloquean el cambio hasta que pase la ventana (como RN-39).
- Al cambiarla se cierran las demás sesiones y la actual sigue abierta.
- Se avisa por correo; si el aviso no sale, el cambio ya está hecho: solo se registra en el log.
"""
import logging

from app.shared.clock import formato_fecha_hora
from app.shared.domain.contracts import (
    IClock,
    ICredencialesCuentaRepository,
    IEmailSender,
    IIntentosCambioRepository,
    IPasswordHasher,
)
from app.shared.domain.entities import INTENTOS_FALLIDOS_BLOQUEO
from app.shared.domain.errors import DemasiadosIntentos, ErrorValidacion, NoAutenticado

from .request import CambiarContrasenaRequest, MensajeResponse

log = logging.getLogger("la_banca.cu31")

MSG_ACTUAL_INCORRECTA = "La contraseña actual no es correcta"
MSG_IGUAL = "La nueva contraseña debe ser distinta de la actual"
MSG_DEMASIADOS = "Demasiados intentos con la contraseña actual. Vuelve a intentarlo en 15 min"
MSG_CAMBIADA = "Contraseña actualizada. Cerramos tus otras sesiones"
ASUNTO_AVISO = "Cambiaste tu contraseña de La Banca"
CUERPO_AVISO = ("Hola, {nickname}:\n\nLa contraseña de tu cuenta de La Banca se cambió el {fecha} (hora de Lima). "
                "Cerramos tus otras sesiones.\n\nSi no fuiste tú, usa «Olvidé mi contraseña» en la página de inicio de "
                "sesión para recuperar tu cuenta.\n\n— La Banca")


class CambiarContrasenaHandler:
    def __init__(self, cuentas: ICredencialesCuentaRepository, intentos: IIntentosCambioRepository,
                 hasher: IPasswordHasher, correo: IEmailSender, clock: IClock) -> None:
        self._cuentas = cuentas
        self._intentos = intentos  # fallos(id, ahora) -> int · sumar_fallo(id, ahora)
        self._hasher = hasher
        self._correo = correo
        self._clock = clock

    async def handle(self, estudiante_id: str, sesion_id: str, body: CambiarContrasenaRequest) -> MensajeResponse:
        ahora = self._clock.ahora()
        if await self._intentos.fallos(estudiante_id, ahora) >= INTENTOS_FALLIDOS_BLOQUEO:
            raise DemasiadosIntentos(MSG_DEMASIADOS)
        estudiante = await self._cuentas.buscar_por_id(estudiante_id)
        if estudiante is None:
            raise NoAutenticado("Inicia sesión para continuar")
        if not await self._hasher.verificar_async(body.actual, estudiante.password_hash):
            await self._intentos.sumar_fallo(estudiante_id, ahora)
            raise ErrorValidacion(MSG_ACTUAL_INCORRECTA, codigo="contrasena_actual_incorrecta", campo="actual")
        if body.nueva == body.actual:
            raise ErrorValidacion(MSG_IGUAL, codigo="contrasena_igual", campo="nueva")
        await self._cuentas.actualizar_contrasena(estudiante_id, await self._hasher.hash_async(body.nueva))
        await self._cuentas.cerrar_sesiones_de(estudiante_id, ahora, excepto=sesion_id)
        try:
            await self._correo.enviar_aviso(estudiante.correo_institucional, ASUNTO_AVISO,
                                            CUERPO_AVISO.format(nickname=estudiante.nickname, fecha=formato_fecha_hora(ahora)))
        except Exception:
            log.exception("No se pudo enviar el aviso de cambio de contraseña")
        return MensajeResponse(mensaje=MSG_CAMBIADA)

