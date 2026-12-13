"""Pruebas de arquitectura y calidad de la Unidad IV (S25–S29)."""
import asyncio
import logging

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import ConnectionFailure

from app.features.m01_acceso.cu01_registrar_cuenta.handler import RegistrarCuentaHandler
from app.features.m01_acceso.cu01_registrar_cuenta.request import RegistrarCuentaRequest
from app.features.m01_acceso.cu31_cambiar_contrasena.handler import CambiarContrasenaHandler
from app.features.m01_acceso.cu31_cambiar_contrasena.repository import MongoCambiarContrasenaRepository, MongoIntentosCambio
from app.features.m01_acceso.cu31_cambiar_contrasena.request import CambiarContrasenaRequest
from app.features.m02_publicaciones.cu05_crear_publicacion import endpoint as cu05_ep
from app.features.m02_publicaciones.cu05_crear_publicacion.handler import CrearPublicacionHandler
from app.features.m02_publicaciones.cu05_crear_publicacion.request import CrearPublicacionRequest
from app.features.m02_publicaciones.cu05_crear_publicacion.repository import MongoDuplicadosPublicacion
from app.features.m02_publicaciones.cu29_editar_publicacion.repository import MongoEditarPublicacionRepository
from app.features.m09_admin.cu28_filtro_automatico.handler import FiltroAutomatico, verificar
from app.features.m09_admin.cu28_filtro_automatico.repository import MongoFiltroRepository
from app.main import app
from app.shared.config.moderacion import BLOQUEAR, REVISAR, Veredicto
from app.shared.config.provider import ConfiguracionInvalida, nivel_log, verificar_entorno
from app.shared.contenedor import ContenedorDependencias, crear_contenedor
from app.shared.db.mapeo import parametro_a_doc
from app.shared.db.mongo import validadores_esquema
from app.shared.db.perfiles import MongoPerfilesPublicosRepository
from app.shared.db.social import MongoBloqueos, MongoIdempotenciaStore, MongoMediosBloqueados
from app.shared.domain.contracts import (
    IBloqueoRepository,
    ICredencialesCuentaRepository,
    IDuplicadosPublicacionRepository,
    IEdicionPublicacionRepository,
    IFiltroModeracion,
    IFiltroReportesRepository,
    IIdempotenciaStore,
    IIntentosCambioRepository,
    IMediosBloqueadosRepository,
    IPerfilPublicoRepository,
)
from app.shared.domain.entities import ClaveParametro, EstadoPublicacion, Sesion, TipoPublicacion
from app.shared.domain.errors import CorreoNoEnviado, ErrorValidacion
from app.shared.email.sender import ConsoleEmailSender, crear_email_sender
from app.shared.security.session import SesionActual, get_sesion_actual
from app.shared.storage.image_storage import MemoryImageStorage, crear_image_storage
from scripts import verificar_produccion as vp
from tests.fakes import (
    FakeAccountRepository,
    FakeClock,
    FakeConfig,
    FakeEmailSender,
    FakeIdempotenciaStore,
    FakeImageStorage,
    FakePasswordHasher,
    FakePublicationRepository,
    SecureTokenService,
    estudiante,
)
from tests.scripts.test_verificar_produccion import BUENO


# --- S25: Configuración, variabilidad, fail-fast y separación de ambientes -------------------------------
def test_s25_dev_y_pruebas_permiten_adaptadores_locales():
    verificar_entorno({"ENTORNO": "desarrollo", "IMAGE_STORAGE": "memoria", "EMAIL_SENDER": "consola", "NIVEL_LOG": "debug"})
    verificar_entorno({"ENTORNO": "pruebas", "IMAGE_STORAGE": "memoria", "EMAIL_SENDER": "consola", "NIVEL_LOG": "info"})
    assert nivel_log({"NIVEL_LOG": "warning"}) == logging.WARNING


def test_s25_rechaza_nivel_debug_en_produccion():
    env = {"ENTORNO": "produccion", "IMAGE_STORAGE": "s3", "EMAIL_SENDER": "smtp", "NIVEL_LOG": "debug",
           "TERMINOS_VERSION": "2.0", "TERMINOS_FECHA": "2026-12-10", "CANAL_ARCO": "arco@unas.edu.pe"}
    with pytest.raises(ConfiguracionInvalida, match="NIVEL_LOG=debug no está permitido en producción"):
        verificar_entorno(env)
    errores, _ = vp.revisar({**BUENO, "NIVEL_LOG": "debug"})
    assert any(e.startswith("NIVEL_LOG:") for e in errores)


@pytest.mark.parametrize("campo,valor", [
    ("ENTORNO", "staging"),
    ("IMAGE_STORAGE", "minio"),
    ("EMAIL_SENDER", "gmail"),
    ("SMTP_TLS", "tls13"),
    ("NIVEL_LOG", "trace"),
])
def test_s25_sin_fallback_silencioso_ante_config_invalida(campo, valor):
    with pytest.raises(ConfiguracionInvalida):
        verificar_entorno({"ENTORNO": "desarrollo", campo: valor})
    if campo == "NIVEL_LOG":
        with pytest.raises(ConfiguracionInvalida):
            nivel_log({"NIVEL_LOG": valor})


def test_s25_fabricas_rechazan_selector_invalido():
    with pytest.raises(ConfiguracionInvalida, match="IMAGE_STORAGE=disco"):
        crear_image_storage({"IMAGE_STORAGE": "disco"})
    with pytest.raises(ConfiguracionInvalida, match="EMAIL_SENDER=ses"):
        crear_email_sender({"EMAIL_SENDER": "ses"})
    assert isinstance(crear_image_storage({"IMAGE_STORAGE": "memoria"}), MemoryImageStorage)
    assert isinstance(crear_email_sender({"EMAIL_SENDER": "consola"}), ConsoleEmailSender)


# --- S26: Contratos HTTP, RFC 9457, idempotencia y fallo 503 sin filtración ---------------------------
def _setup_publicaciones(repo=None, idem=None, fallo_bd=False):
    repo = repo or FakePublicationRepository()
    idem = idem or FakeIdempotenciaStore()

    if fallo_bd:
        class _RepoCaido(FakePublicationRepository):
            async def crear_si_hay_cupo(self, publicacion, maximo, ahora):
                raise ConnectionFailure("mongodb://admin:secreto_interno@10.0.0.5:27017/la_banca_db")
        repo = _RepoCaido()

    def _get_handler():
        return CrearPublicacionHandler(
            publicaciones=repo, config=FakeConfig(), clock=FakeClock(),
            imagenes=FakeImageStorage(), idempotencia=idem,
        )

    app.dependency_overrides[get_sesion_actual] = lambda: SesionActual("s1", "u1", "ana_07")
    app.dependency_overrides[cu05_ep.get_handler] = _get_handler
    return repo, idem


def test_s26_t1_t2_t3_t4_contrato_publicacion_e_idempotencia():
    repo, _ = _setup_publicaciones()
    payload = {"tipo": "NECESITO", "titulo": "Apuntes de Diseño", "descripcion": "Busco apuntes de la Unidad IV"}
    try:
        cliente = TestClient(app)
        # T2: entrada inválida -> 422 sin persistir
        invalido = cliente.post("/api/publicaciones", json={**payload, "titulo": "   "})
        assert invalido.status_code == 422 and len(repo.publicaciones) == 0

        # T1: registro nuevo -> 201 + LB-001
        cab = {"Idempotency-Key": "clave-pub-001"}
        primero = cliente.post("/api/publicaciones", json=payload, headers=cab)
        assert primero.status_code == 201 and primero.json()["codigo"] == "LB-001"

        # T3: reintento idéntico -> 200, mismo id y sin duplicar en persistencia
        reintento = cliente.post("/api/publicaciones", json=payload, headers=cab)
        assert reintento.status_code == 200
        assert reintento.headers.get("Idempotent-Replayed") == "true"
        assert reintento.json()["id"] == primero.json()["id"]
        assert len(repo.publicaciones) == 1

        # T4: misma clave con otros datos -> 409 conflicto sin sobrescribir
        conflicto = cliente.post("/api/publicaciones", json={**payload, "titulo": "Otro título"}, headers=cab)
        assert conflicto.status_code == 409 and conflicto.json()["codigo"] == "idempotencia_conflicto"
        assert len(repo.publicaciones) == 1
    finally:
        app.dependency_overrides.clear()


def test_s26_t5_fallo_bd_503_sin_filtracion_y_problem_json():
    _setup_publicaciones(fallo_bd=True)
    payload = {"tipo": "OFREZCO", "titulo": "Calculadora", "descripcion": "Disponible hoy en biblioteca"}
    try:
        cliente = TestClient(app)
        # Formato JSON estándar compatible con frontend
        r_json = cliente.post("/api/publicaciones", json=payload)
        assert r_json.status_code == 503
        assert r_json.json()["codigo"] == "servicio_no_disponible"
        assert "secreto_interno" not in r_json.text and "10.0.0.5" not in r_json.text

        # Negociación RFC 9457 Problem Details
        r_prob = cliente.post("/api/publicaciones", json=payload, headers={"Accept": "application/problem+json"})
        assert r_prob.status_code == 503
        assert r_prob.headers["content-type"].startswith("application/problem+json")
        cuerpo = r_prob.json()
        assert cuerpo["status"] == 503 and cuerpo["instance"] == "/api/publicaciones"
        assert cuerpo["type"].endswith("/servicio_no_disponible") and "title" in cuerpo
        assert "secreto_interno" not in r_prob.text
    finally:
        app.dependency_overrides.clear()


# --- S27: Cohesión y cumplimiento estructural de contratos segregados (ISP / DIP) ----------------------
def test_s27_implementaciones_y_fakes_cumplen_contratos_segregados():
    class _FakeDb:
        def __getattr__(self, item):
            return self

    db = _FakeDb()
    assert isinstance(MongoCambiarContrasenaRepository(db), ICredencialesCuentaRepository)
    assert isinstance(MongoIntentosCambio(db), IIntentosCambioRepository)
    assert isinstance(MongoEditarPublicacionRepository(db), IEdicionPublicacionRepository)
    assert isinstance(MongoPerfilesPublicosRepository(db), IPerfilPublicoRepository)
    assert isinstance(MongoDuplicadosPublicacion(db), IDuplicadosPublicacionRepository)
    assert isinstance(MongoBloqueos(db), IBloqueoRepository)
    assert isinstance(MongoMediosBloqueados(db), IMediosBloqueadosRepository)
    assert isinstance(MongoIdempotenciaStore(db), IIdempotenciaStore)
    assert isinstance(MongoFiltroRepository(db), IFiltroReportesRepository)
    assert isinstance(FiltroAutomatico(MongoFiltroRepository(db), FakeConfig(), FakeClock()), IFiltroModeracion)
    assert isinstance(FakeIdempotenciaStore(), IIdempotenciaStore)


def test_s27_validador_system_parameters_compatible_con_mapeo():
    esquema = validadores_esquema()["system_parameters"]["$jsonSchema"]
    props = esquema["properties"]
    assert "object" in props["allowedRange"]["bsonType"]
    for parametro in FakeConfig().obtener_todos().values():
        doc = parametro_a_doc(parametro)
        assert set(esquema["required"]).issubset(doc.keys())
        assert isinstance(doc["allowedRange"], dict)
        assert isinstance(doc["value"], (int, str, float, bool))


# --- S28: Patrones GoF (Strategy, Adapter, Factory/Contenedor) ----------------------------------------
def test_s28_contenedor_dependencias_aislado_e_intercambiable():
    c1 = crear_contenedor(entorno={"IMAGE_STORAGE": "memoria", "EMAIL_SENDER": "consola"})
    c2 = crear_contenedor(imagenes=FakeImageStorage(), correo=FakeEmailSender(), clock=FakeClock())
    assert isinstance(c1, ContenedorDependencias)
    assert c1.obtener_imagenes() is not c2.obtener_imagenes()
    antes = c1.obtener_imagenes()
    c1.reiniciar()
    assert c1.obtener_imagenes() is not antes


def test_s28_strategy_moderacion_sustituible_en_caso_de_uso():
    class _EstrategiaEstricta:
        def verificar(self, *textos: str | None, campo: str | None = None):
            raise ErrorValidacion("Bloqueo estricto de prueba", codigo="contenido_bloqueado", norma="N-01")

        async def revisar_publicacion(self, p, veredicto=None):
            return []

        async def revisar_mensaje(self, chat_id, m, veredicto=None):
            return []

    class _EstrategiaCuarentena:
        def __init__(self):
            self.revisadas = []

        def verificar(self, *textos: str | None, campo: str | None = None):
            return Veredicto(REVISAR, ["término_prueba"], "N-01")

        async def revisar_publicacion(self, p, veredicto=None):
            self.revisadas.append(p.id)
            return ["término_prueba"]

        async def revisar_mensaje(self, chat_id, m, veredicto=None):
            return []

    repo = FakePublicationRepository()
    req = CrearPublicacionRequest(tipo="OFREZCO", titulo="Texto normal", descripcion="Descripción válida de prueba")

    h_bloqueo = CrearPublicacionHandler(repo, FakeConfig(), FakeClock(), filtro=_EstrategiaEstricta())
    with pytest.raises(ErrorValidacion):
        asyncio.run(h_bloqueo.handle("u1", "ana_07", req))
    assert len(repo.publicaciones) == 0

    estrategia = _EstrategiaCuarentena()
    h_cuarentena = CrearPublicacionHandler(repo, FakeConfig(), FakeClock(), filtro=estrategia)
    res = asyncio.run(h_cuarentena.handle("u1", "ana_07", req))
    assert res.estado == EstadoPublicacion.EN_REVISION.value and estrategia.revisadas == [res.id]


def test_s28_t07_fallo_de_notificador_conserva_cambio_de_contrasena_o_revierte_registro():
    class _CorreoCaido(FakeEmailSender):
        async def enviar_activacion(self, correo: str, nickname: str, codigo: str) -> None:
            raise OSError("SMTP temporalmente caído")

        async def enviar_aviso(self, correo: str, asunto: str, cuerpo: str) -> None:
            raise OSError("SMTP temporalmente caído")

    class _SinIntentos:
        async def fallos(self, estudiante_id, ahora): return 0
        async def sumar_fallo(self, estudiante_id, ahora): return None

    # CU-31 conserva el cambio de contraseña si falla el aviso
    cuentas, reloj, hasher = FakeAccountRepository(), FakeClock(), FakePasswordHasher()
    uid = asyncio.run(cuentas.crear(estudiante(password_hash=hasher.hash("clave123"))))
    h_cambio = CambiarContrasenaHandler(cuentas, _SinIntentos(), hasher, _CorreoCaido(), reloj)
    res = asyncio.run(h_cambio.handle(uid, "s_actual", CambiarContrasenaRequest(
        actual="clave123", nueva="nueva123", confirmacion="nueva123")))
    assert "Contraseña actualizada" in res.mensaje
    assert hasher.verificar("nueva123", asyncio.run(cuentas.buscar_por_id(uid)).password_hash)

    # CU-01 revierte la cuenta pendiente si falla el envío del código de activación
    h_reg = RegistrarCuentaHandler(cuentas, hasher, SecureTokenService(), _CorreoCaido(), FakeConfig(), reloj, "2.0")
    with pytest.raises(CorreoNoEnviado):
        asyncio.run(h_reg.handle(RegistrarCuentaRequest(
            correo="nuevo@unas.edu.pe", nickname="nuevo_u", contrasena="clave123", confirmacion="clave123", acepta_terminos=True)))
    assert asyncio.run(cuentas.buscar_por_correo("nuevo@unas.edu.pe")) is None


# --- S29: Paquetes, validación y aislamiento de DTOs ---------------------------------------------------
def test_s29_dto_respuesta_no_filtra_campos_internos():
    repo = FakePublicationRepository()
    h = CrearPublicacionHandler(repo, FakeConfig(), FakeClock())
    dto = asyncio.run(h.handle("u1", "ana_07", CrearPublicacionRequest(
        tipo="ACTIVIDAD", titulo="Taller Git", descripcion="Viernes 4pm en FIIS")))
    claves = set(dto.model_dump())
    assert "_id" not in claves and "password_hash" not in claves and "token_hash" not in claves and "correo" not in claves
