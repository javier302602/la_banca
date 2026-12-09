"""v2.4 (ADR-024): pruebas unitarias de la moderación en 3 capas, la edición breve, el bloqueo entre usuarios,
las sanciones con norma y las reglas de límite de solicitudes. Sin Mongo: fakes en memoria."""
import asyncio
from datetime import timedelta

import pytest

from app.features.m02_publicaciones.cu29_editar_publicacion.handler import EditarPublicacionHandler
from app.features.m02_publicaciones.cu29_editar_publicacion.request import EditarPublicacionRequest
from app.features.m07_perfiles.cu30_bloquear_usuario.handler import BloquearUsuarioHandler
from app.features.m09_admin.cu26_moderar_reporte.handler import con_norma, texto_apelacion
from app.features.m09_admin.cu28_filtro_automatico.handler import verificar
from app.shared.config.moderacion import (BLOQUEAR, LIMPIO, NORMAS, REVISAR, clasificar, datos_sensibles,
                                          enlaces_maliciosos, mensaje_bloqueo, norma, validar_texto_publico)
from app.shared.domain.entities import EstadoPublicacion, Publicacion, TipoPublicacion
from app.shared.domain.errors import Conflicto, ErrorValidacion, NoEncontrado
from app.shared.domain.reglas import huella
from app.shared.web.aspectos import regla_para
from tests.fakes import FakeClock


# ---- Capa 1 y 2: clasificar -------------------------------------------------------------------------------
@pytest.mark.parametrize("texto,nivel,codigo", [
    ("Vendo apuntes de cálculo", LIMPIO, None),
    ("eres un idiota", REVISAR, "N-01"),                       # término ambiguo: cuarentena
    ("eres un malparido", BLOQUEAR, "N-01"),                   # insulto grave
    ("te voy a matar mañana", BLOQUEAR, "N-02"),               # amenaza
    ("mira esto https://grabify.link/abc", BLOQUEAR, "N-04"),  # enlace malicioso
    ("eres un 1d10t4", REVISAR, "N-01"),                       # números en lugar de letras
    ("m.a.l.p.a.r.i.d.o", BLOQUEAR, "N-01"),                   # signos dentro de la palabra
])
def test_clasificar(texto, nivel, codigo):
    v = clasificar(texto)
    assert (v.nivel, v.norma) == (nivel, codigo)


def test_palabra_completa_no_marca_otras():
    assert clasificar("Clases de estupidología no existen, pero sí de idiomas").nivel == LIMPIO


@pytest.mark.parametrize("enlace", ["http://192.168.0.1/x", "https://xn--pple-43d.com", "https://user@banco.com",
                                    "javascript:alert(1)", "iplogger.org/abc"])
def test_enlaces_maliciosos(enlace):
    assert enlaces_maliciosos(f"entra a {enlace}")


def test_enlace_normal_no_es_malicioso():
    assert enlaces_maliciosos("material en https://www.unas.edu.pe/biblioteca") == []


def test_datos_sensibles_avisa_telefono_y_dni():
    assert datos_sensibles("llámame al 987 654 321") and datos_sensibles("mi DNI es 12345678")
    assert datos_sensibles("Aula 204, a las 10") == []


def test_verificar_bloquea_con_codigo_y_norma():
    with pytest.raises(ErrorValidacion) as e:
        verificar("te voy a matar")
    assert e.value.codigo == "contenido_bloqueado" and e.value.extra["norma"] == "N-02"
    assert verificar("eres un idiota").nivel == REVISAR  # lo ambiguo pasa (a cuarentena)


def test_texto_publico_rechaza_cualquier_termino_de_las_listas():
    assert validar_texto_publico("ana_rios", "Nickname") == "ana_rios"
    with pytest.raises(ValueError, match="«Nickname» no cumple la norma N-01"):
        validar_texto_publico("el_idiota", "Nickname")  # «_» cuenta como espacio


def test_mensajes_citan_la_norma_y_la_apelacion(monkeypatch):
    assert norma("N-99") == f"N-07 {NORMAS['N-07']}"  # código desconocido: norma general
    assert "N-02" in mensaje_bloqueo(clasificar("te voy a matar"))
    monkeypatch.setenv("CANAL_APELACION", "apelaciones@unas.edu.pe")
    assert texto_apelacion() == "Si crees que es un error, apela dentro de 7 días escribiendo a apelaciones@unas.edu.pe."
    assert con_norma("Se retiró una publicación tuya.", "N-04").startswith(
        "Se retiró una publicación tuya. Norma infringida: N-04 ")


def test_huella_sha256():
    assert huella(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


# ---- CU-29: edición breve ---------------------------------------------------------------------------------
class RepoEdicion:
    def __init__(self, p):
        self.p, self.ediciones = p, []

    async def buscar_por_id(self, pid):
        return self.p if self.p and pid == self.p.id else None

    async def editar(self, pid, autor, titulo, descripcion, estado, ahora):
        self.ediciones.append((titulo, descripcion, estado))
        return True


class FiltroFalso:
    def __init__(self):
        self.revisadas = []

    def verificar(self, *textos):
        return verificar(*textos)

    async def revisar_publicacion(self, p, veredicto):
        if veredicto.nivel == REVISAR:
            self.revisadas.append(p.id)


def _publicacion(reloj):
    ahora = reloj.ahora()
    return Publicacion("p1", "u1", "ana", TipoPublicacion.OFREZCO, "Apuntes", "Los presto", ahora,
                       ahora + timedelta(hours=24))


def _editar(handler, quien="u1", titulo="Apuntes de física", descripcion="Los presto hoy"):
    return asyncio.run(handler.handle(quien, "p1", EditarPublicacionRequest(titulo=titulo, descripcion=descripcion)))


def test_editar_dentro_de_15_minutos_marca_editado_y_refiltra():
    reloj = FakeClock()
    repo, filtro = RepoEdicion(_publicacion(reloj)), FiltroFalso()
    handler = EditarPublicacionHandler(repo, reloj, filtro)
    reloj.avanzar(minutes=14)
    r = _editar(handler)
    assert r.estado == "ACTIVE" and r.fecha_edicion == reloj.ahora() and repo.p.fecha_edicion == reloj.ahora()
    with pytest.raises(ErrorValidacion):
        _editar(handler, descripcion="te voy a matar")  # lo grave no se guarda
    r = _editar(handler, descripcion="no seas idiota")  # término ambiguo: vuelve a cuarentena
    assert r.estado == EstadoPublicacion.EN_REVISION.value and filtro.revisadas == ["p1"]
    assert len(repo.ediciones) == 2
    with pytest.raises(Conflicto):
        _editar(handler)  # en revisión ya no se edita


def test_editar_fuera_de_plazo_o_ajena():
    reloj = FakeClock()
    handler = EditarPublicacionHandler(RepoEdicion(_publicacion(reloj)), reloj)
    with pytest.raises(NoEncontrado):
        _editar(handler, quien="u2")  # de otra persona: no se revela que existe
    reloj.avanzar(minutes=15)
    with pytest.raises(Conflicto) as e:
        _editar(handler)
    assert e.value.codigo == "edicion_fuera_de_plazo"


# ---- CU-30: bloqueo entre usuarios ------------------------------------------------------------------------
class Persona:
    def __init__(self, id_):
        self.id = id_


class CuentasFalsas:
    async def buscar_activa_por_nickname(self, nickname):
        return {"ana": Persona("u1"), "beto": Persona("u2")}.get(nickname)


class BloqueosFalsos:
    def __init__(self):
        self.pares = set()

    async def bloquear(self, a, b, ahora):
        self.pares.add((a, b))

    async def desbloquear(self, a, b):
        self.pares.discard((a, b))

    async def bloqueados_por(self, a):
        return [{"nickname": "beto", "fecha": None} for x, _ in self.pares if x == a]


def test_bloquear_desbloquear_y_errores():
    bloqueos = BloqueosFalsos()
    h = BloquearUsuarioHandler(CuentasFalsas(), bloqueos, FakeClock())
    asyncio.run(h.bloquear("u1", "beto"))
    assert bloqueos.pares == {("u1", "u2")}
    asyncio.run(h.desbloquear("u1", "beto"))
    assert bloqueos.pares == set()
    with pytest.raises(ErrorValidacion) as e:
        asyncio.run(h.bloquear("u1", "ana"))
    assert e.value.codigo == "bloqueo_propio"
    with pytest.raises(NoEncontrado):
        asyncio.run(h.bloquear("u1", "nadie"))


# ---- Límite de solicitudes (aspecto) ----------------------------------------------------------------------
@pytest.mark.parametrize("metodo,ruta,regla", [
    ("POST", "/api/cuentas", "registro"), ("POST", "/api/sesiones", "login"),
    ("POST", "/api/publicaciones", "publicar"), ("PATCH", "/api/publicaciones/abc", "editar"),
    ("POST", "/api/chats/abc/mensajes", "mensajes"), ("POST", "/api/videollamada/reportes", "reportes"),
    ("PUT", "/api/bloqueos/beto", "bloqueos"), ("GET", "/api/feed", None), ("DELETE", "/api/bloqueos/beto", None),
])
def test_reglas_de_limite(metodo, ruta, regla):
    encontrada = regla_para(metodo, ruta)
    assert (encontrada[2] if encontrada else None) == regla
