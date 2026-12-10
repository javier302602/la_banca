"""CU-31 — Cambiar la contraseña desde el perfil (v2.6, SC-26)."""
import asyncio
from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.features.m01_acceso.cu31_cambiar_contrasena.handler import (ASUNTO_AVISO, MSG_CAMBIADA,
                                                                    CambiarContrasenaHandler)
from app.features.m01_acceso.cu31_cambiar_contrasena.request import CambiarContrasenaRequest
from app.shared.domain.entities import EstadoSesion, Sesion
from app.shared.domain.errors import DemasiadosIntentos, ErrorValidacion
from tests.fakes import (FakeAccountRepository, FakeClock, FakeEmailSender, FakePasswordHasher,
                         SecureTokenService, estudiante)

HASHER, TOKENS = FakePasswordHasher(), SecureTokenService()


class FakeIntentos:
    """Ventana fija de 15 min, como MongoIntentosCambio."""

    def __init__(self) -> None:
        self.conteo: dict[tuple[str, int], int] = {}

    def _k(self, i, ahora):
        return i, int(ahora.timestamp()) // 900

    async def fallos(self, i, ahora):
        return self.conteo.get(self._k(i, ahora), 0)

    async def sumar_fallo(self, i, ahora):
        k = self._k(i, ahora)
        self.conteo[k] = self.conteo.get(k, 0) + 1


def _escenario():
    repo, reloj, correo = FakeAccountRepository(), FakeClock(), FakeEmailSender()
    cid = asyncio.run(repo.crear(estudiante(password_hash=HASHER.hash("actual123"))))
    ahora = reloj.ahora()
    sesiones = [asyncio.run(repo.crear_sesion(Sesion("", cid, TOKENS.generar()[1], ahora, ahora,
                                                     ahora + timedelta(hours=12)))) for _ in range(3)]
    h = CambiarContrasenaHandler(repo, FakeIntentos(), HASHER, correo, reloj)
    return h, repo, reloj, correo, cid, sesiones


def _cambiar(h, cid, sesion, actual="actual123", nueva="nueva1234", confirmacion=None):
    body = CambiarContrasenaRequest(actual=actual, nueva=nueva, confirmacion=confirmacion or nueva)
    return asyncio.run(h.handle(cid, sesion, body))


def test_cambia_cierra_las_otras_sesiones_y_avisa_por_correo():
    h, repo, _, correo, cid, sesiones = _escenario()
    assert _cambiar(h, cid, sesiones[0]).mensaje == MSG_CAMBIADA
    assert HASHER.verificar("nueva1234", repo.cuentas[cid].password_hash)
    assert repo.sesiones[sesiones[0]].estado is EstadoSesion.ACTIVE           # la actual sigue abierta
    assert all(repo.sesiones[s].estado is EstadoSesion.CLOSED for s in sesiones[1:])
    aviso = correo.enviados[-1]
    assert aviso.asunto == ASUNTO_AVISO and "Olvidé mi contraseña" in aviso.cuerpo


def test_rechaza_si_la_actual_es_incorrecta():
    h, repo, _, _, cid, sesiones = _escenario()
    with pytest.raises(ErrorValidacion, match="La contraseña actual no es correcta"):
        _cambiar(h, cid, sesiones[0], actual="otra1234")
    assert HASHER.verificar("actual123", repo.cuentas[cid].password_hash)
    assert all(repo.sesiones[s].estado is EstadoSesion.ACTIVE for s in sesiones)


@pytest.mark.parametrize("nueva, error", [
    ("corta1", "de 8 a 64 caracteres"), ("solo-letras", "al menos un dígito"), ("12345678", "al menos una letra"),
    ("a1" * 33, "de 8 a 64 caracteres")])
def test_la_nueva_cumple_rn30(nueva, error):
    with pytest.raises(ValidationError, match=error):
        CambiarContrasenaRequest(actual="actual123", nueva=nueva, confirmacion=nueva)


def test_la_confirmacion_debe_coincidir():
    with pytest.raises(ValidationError, match="Las contraseñas no coinciden"):
        CambiarContrasenaRequest(actual="actual123", nueva="nueva1234", confirmacion="nueva12345")


def test_la_nueva_debe_ser_distinta():
    h, _, _, _, cid, sesiones = _escenario()
    with pytest.raises(ErrorValidacion, match="distinta de la actual"):
        _cambiar(h, cid, sesiones[0], nueva="actual123")


def test_cinco_fallos_bloquean_hasta_que_pasa_la_ventana():
    h, repo, reloj, _, cid, sesiones = _escenario()
    for _ in range(5):
        with pytest.raises(ErrorValidacion):
            _cambiar(h, cid, sesiones[0], actual="otra1234")
    with pytest.raises(DemasiadosIntentos):
        _cambiar(h, cid, sesiones[0])                    # ni la correcta pasa mientras dure el bloqueo
    reloj.avanzar(minutes=15)
    assert _cambiar(h, cid, sesiones[0]).mensaje == MSG_CAMBIADA


def test_si_el_aviso_no_sale_el_cambio_queda_hecho(caplog):
    h, repo, _, correo, cid, sesiones = _escenario()

    async def falla(*_):
        raise ConnectionError("smtp caído")

    correo.enviar_aviso = falla
    with caplog.at_level("ERROR", logger="la_banca.cu31"):
        assert _cambiar(h, cid, sesiones[0]).mensaje == MSG_CAMBIADA
    assert HASHER.verificar("nueva1234", repo.cuentas[cid].password_hash)
    assert "aviso de cambio de contraseña" in caplog.text
