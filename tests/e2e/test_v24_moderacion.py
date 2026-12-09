"""v2.4 (ADR-024) contra MongoDB real: moderación en 3 capas, reglas de red social, aspectos AOP e integridad.

Cubre: bloqueo preventivo (insultos graves, amenazas, enlaces) en publicaciones, chat, nickname y perfil;
cuarentena EN_REVISION por términos ambiguos y por 3 reportes; bloqueo entre usuarios; edición breve
«Editado»; anti-duplicados; huella SHA-256 de archivos retirados; norma y apelación en las sanciones;
auditoría de consultas; cabeceras de seguridad, request_id y límite de solicitudes en Mongo; $jsonSchema.
"""
import io
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from PIL import Image
from pymongo.errors import WriteError

from app.shared.config import moderacion
from tests.e2e.test_flujo_completo import cliente, registrar_y_activar


@pytest.fixture(scope="module")
def db(base_e2e_limpia):
    return base_e2e_limpia


def _png(color=(200, 30, 30)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(buf, format="PNG")
    return buf.getvalue()


def _publicar(c, titulo, descripcion="Detalle del aviso", tipo="OFREZCO", **extra):
    return c.post("/api/publicaciones", json={"tipo": tipo, "titulo": titulo, "descripcion": descripcion, **extra})


@pytest.fixture(scope="module")
def personas(db):
    moderacion._patrones.cache_clear()
    clientes = {n: cliente() for n in ("mod_ana", "mod_beto", "mod_caro", "mod_dani", "mod_jefa")}
    for nick, c in clientes.items():
        c.__enter__()
        registrar_y_activar(c, f"{nick}@unas.edu.pe", nick)
    yield clientes
    for c in clientes.values():
        c.__exit__(None, None, None)


def test_capa1_bloqueo_preventivo_con_la_norma(db, personas):
    ana = personas["mod_ana"]
    for texto, norma in (("Eres un conchatumadre", "N-01"), ("Te voy a matar mañana", "N-02"),
                         ("Mira https://grabify.link/abc", "N-04"), ("Entra a http://10.0.0.5/premio", "N-04")):
        r = _publicar(ana, "Aviso", texto)
        assert r.status_code == 422 and r.json()["codigo"] == "contenido_bloqueado", texto
        assert r.json()["norma"] == norma and norma in r.json()["detail"]
    assert db.publications.count_documents({"authorNickname": "mod_ana"}) == 0  # no se guardó nada
    # chat, nickname y perfil
    pid = _publicar(personas["mod_beto"], "Presto calculadora").json()["id"]
    r = ana.post(f"/api/publicaciones/{pid}/respuestas", data={"texto": "hdp"})
    assert r.status_code == 422 and r.json()["codigo"] == "contenido_bloqueado"
    assert ana.patch("/api/cuentas/me/nickname", json={"nickname": "idiota_99"}).status_code == 422
    assert ana.patch("/api/cuentas/me/perfil", json={"biografia": "soy un malparido", "avatar": None}).status_code == 422
    # un texto normal con un enlace institucional pasa
    assert _publicar(ana, "Charla", "Inscripción en https://www.unas.edu.pe/eventos").status_code == 201


def test_capa2_cuarentena_por_termino_ambiguo(db, personas):
    ana, beto = personas["mod_ana"], personas["mod_beto"]
    r = _publicar(ana, "Se busca tarado para Cálculo", "Broma entre amigos")
    assert r.status_code == 201 and r.json()["estado"] == "EN_REVISION"
    pid = r.json()["id"]
    assert pid not in [i["id"] for i in beto.get("/api/feed").json()["items"]]   # no sale en el feed
    assert beto.get(f"/api/publicaciones/{pid}").status_code == 410                # ni en el detalle ajeno
    propia = ana.get(f"/api/publicaciones/{pid}").json()                           # su autor sí la ve
    assert propia["estado"] == "EN_REVISION"
    assert next(p for p in ana.get("/api/publicaciones/mias").json()["items"] if p["id"] == pid)["estado"] == "EN_REVISION"
    reporte = db.reports.find_one({"targetId": ObjectId(pid), "automatic": True})
    assert reporte and "tarado" in reporte["observation"]
    # el chat con un término ambiguo se entrega y queda reportado
    pid2 = _publicar(beto, "Vendo apuntes").json()["id"]
    chat = ana.post(f"/api/publicaciones/{pid2}/respuestas", data={"texto": "huevón, ¿cuánto?"})
    assert chat.status_code == 201
    assert db.reports.count_documents({"targetId": ObjectId(chat.json()["chat_id"]), "automatic": True}) == 1


def test_cuarentena_por_tres_reportes_y_descartar_la_devuelve(db, personas, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "mod_jefa@unas.edu.pe")
    dani = personas["mod_dani"]
    pid = _publicar(dani, "Clases de guitarra").json()["id"]
    for i, nick in enumerate(("mod_ana", "mod_beto", "mod_caro")):
        assert personas[nick].post(f"/api/publicaciones/{pid}/reportes", json={"codigo_motivo": "SPAM"}).status_code == 201
        estado = db.publications.find_one({"_id": ObjectId(pid)})["status"]
        assert estado == ("EN_REVISION" if i == 2 else "ACTIVE")
    jefa = personas["mod_jefa"]
    reporte = next(r for r in jefa.get("/api/admin/reportes").json()["reportes"] if r["objeto_id"] == pid)
    r = jefa.post(f"/api/admin/reportes/contenido/{reporte['id']}/acciones", json={"accion": "DESCARTAR"})
    assert r.status_code == 200
    assert db.publications.find_one({"_id": ObjectId(pid)})["status"] == "ACTIVE"
    # auditoría: la consulta del panel queda registrada, pero no sale en el historial de acciones
    assert db.admin_actions.count_documents({"action": "CONSULTAR"}) >= 1
    assert all(a["accion"] != "CONSULTAR" for a in jefa.get("/api/admin/historial").json()["acciones"])


def test_sancion_cita_la_norma_y_archivo_retirado_no_se_vuelve_a_subir(db, personas, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "mod_jefa@unas.edu.pe")
    monkeypatch.setenv("CANAL_APELACION", "apelaciones@unas.edu.pe")
    caro, jefa = personas["mod_caro"], personas["mod_jefa"]
    imagen = _png()
    r = caro.post("/api/publicaciones", data={"tipo": "OFREZCO", "titulo": "Polos", "descripcion": "Talla M"},
                  files={"imagenes": ("p.png", imagen, "image/png")})
    pid = r.json()["id"]
    assert personas["mod_ana"].post(f"/api/publicaciones/{pid}/reportes", json={"codigo_motivo": "FRAUD"}).status_code == 201
    reporte = next(r for r in jefa.get("/api/admin/reportes").json()["reportes"] if r["objeto_id"] == pid)
    r = jefa.post(f"/api/admin/reportes/contenido/{reporte['id']}/acciones",
                  json={"accion": "ELIMINAR_CONTENIDO", "norma": "N-05"})
    assert r.status_code == 200 and r.json()["acciones"][-1]["rule"] == "N-05"
    aviso = db.accounts.find_one({"nickname": "mod_caro"})["pendingWarning"]
    assert "N-05" in aviso and "apelaciones@unas.edu.pe" in aviso
    otra = caro.post("/api/publicaciones", data={"tipo": "OFREZCO", "titulo": "Polos otra vez", "descripcion": "Talla M"},
                     files={"imagenes": ("copia.png", imagen, "image/png")})
    assert otra.status_code == 422 and otra.json()["codigo"] == "archivo_bloqueado"


def test_bloqueo_entre_usuarios(db, personas):
    ana, beto = personas["mod_ana"], personas["mod_beto"]
    pid = _publicar(beto, "Busco grupo de estudio", tipo="NECESITO").json()["id"]
    assert ana.put("/api/bloqueos/mod_beto").status_code == 204
    assert ana.put("/api/bloqueos/mod_ana").status_code == 422          # a sí misma no
    assert ana.put("/api/bloqueos/no_existe").status_code == 404
    assert [b["nickname"] for b in ana.get("/api/bloqueos").json()["items"]] == ["mod_beto"]
    assert ana.get("/api/perfiles/mod_beto").json()["bloqueado"] is True
    assert pid not in [i["id"] for i in ana.get("/api/feed").json()["items"]]
    assert ana.get(f"/api/publicaciones/{pid}").status_code == 410
    # en los dos sentidos: beto tampoco puede responderle a ana
    pid_ana = _publicar(ana, "Presto libro de química").json()["id"]
    r = beto.post(f"/api/publicaciones/{pid_ana}/respuestas", data={"texto": "Hola"})
    assert r.status_code == 403 and r.json()["codigo"] == "usuario_bloqueado"
    assert ana.delete("/api/bloqueos/mod_beto").status_code == 204
    assert pid in [i["id"] for i in ana.get("/api/feed").json()["items"]]


def test_edicion_breve_anti_duplicados_y_mensaje_repetido(db, personas):
    dani, ana = personas["mod_dani"], personas["mod_dani"],
    dani, ana = personas["mod_dani"], personas["mod_ana"]
    pid = _publicar(dani, "Vendo mochila", "Color azul").json()["id"]
    assert _publicar(dani, "VENDO MOCHILA", "color azul").status_code == 409  # el mismo aviso vigente
    r = dani.patch(f"/api/publicaciones/{pid}", json={"titulo": "Vendo mochila negra", "descripcion": "Color negro"})
    assert r.status_code == 200 and r.json()["editado"] is True
    item = next(i for i in ana.get("/api/feed").json()["items"] if i["id"] == pid)
    assert item["editado"] is True and item["titulo"] == "Vendo mochila negra"
    assert ana.patch(f"/api/publicaciones/{pid}", json={"titulo": "x", "descripcion": "y"}).status_code == 404  # ajena
    db.publications.update_one({"_id": ObjectId(pid)},
                               {"$set": {"createdAt": datetime.now(timezone.utc) - timedelta(minutes=20)}})
    r = dani.patch(f"/api/publicaciones/{pid}", json={"titulo": "Otra", "descripcion": "Otra"})
    assert r.status_code == 409 and r.json()["codigo"] == "edicion_fuera_de_plazo"
    chat = ana.post(f"/api/publicaciones/{pid}/respuestas", data={"texto": "¿Sigue disponible?"}).json()["chat_id"]
    codigos = [ana.post(f"/api/chats/{chat}/mensajes", data={"texto": "¿precio?"}).status_code for _ in range(3)]
    assert codigos == [201, 201, 409]


def test_aspectos_cabeceras_request_id_y_limite(db, personas, monkeypatch):
    ana = personas["mod_ana"]
    r = ana.get("/feed")
    assert "script-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY" and r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "strict-origin-when-cross-origin" and len(r.headers["x-request-id"]) == 32
    assert ana.get("/api/salud", headers={"X-Request-ID": "prueba-123456"}).headers["x-request-id"] == "prueba-123456"
    monkeypatch.setenv("LIMITE_SOLICITUDES", "on")
    codigos = [ana.put("/api/bloqueos/nadie_aqui").status_code for _ in range(31)]  # regla «bloqueos»: 30 por hora
    assert codigos[:30] == [404] * 30 and codigos[30] == 429
    assert db.rate_limits.count_documents({"_id": {"$regex": "^bloqueos:"}}) == 1  # el conteo vive en Mongo


def test_jsonschema_en_las_colecciones_nuevas(db, personas):
    validadas = {c["name"] for c in db.list_collections() if c.get("options", {}).get("validator")}
    assert {"publications", "chats", "messages", "reports", "admin_actions", "user_blocks",
            "blocked_media_hashes", "rate_limits"} <= validadas
    with pytest.raises(WriteError):
        db.publications.insert_one({"authorId": ObjectId(), "authorNickname": "x", "type": "OFREZCO", "title": "t" * 81,
                                    "description": "d", "createdAt": datetime.now(timezone.utc),
                                    "expiresAt": datetime.now(timezone.utc), "status": "ACTIVE"})
    with pytest.raises(WriteError):
        db.admin_actions.insert_one({"action": "BORRAR_TODO", "adminId": "x", "at": datetime.now(timezone.utc)})
    with pytest.raises(WriteError):
        db.blocked_media_hashes.insert_one({"_id": "no-es-un-hash", "createdAt": datetime.now(timezone.utc)})


def test_indices_ttl_de_todas_las_colecciones_que_caducan(db, personas):
    """v2.4: cada colección con datos temporales tiene su índice TTL (Mongo los borra solo)."""
    treinta_dias = 30 * 24 * 3600
    esperados = {
        "login_attempts": {"ttl_login_attempts_locked": 0, "ttl_login_attempts_cleanup": 900},
        "publications": {"ttl_publications_retencion": treinta_dias},
        "reactions": {"ttl_reactions_retencion": treinta_dias},
        "live_locations": {"ttl_live_locations": 0},
        "videocall_queue": {"ttl_videocall_queue": 0},
        "videocall_signals": {"ttl_videocall_signals": 0},
        "videocall_rooms": {"ttl_videocall_rooms": 0},
        "rate_limits": {"ttl_rate_limits": 0},
    }
    for coleccion, indices in esperados.items():
        reales = {i["name"]: i.get("expireAfterSeconds") for i in db[coleccion].list_indexes()}
        for nombre, segundos in indices.items():
            assert reales.get(nombre) == segundos, (coleccion, nombre, reales)


def test_jsonschema_rechaza_bloqueos_y_contadores_mal_formados(db, personas):
    with pytest.raises(WriteError):
        db.user_blocks.insert_one({"blockerId": "no-es-un-id", "createdAt": datetime.now(timezone.utc)})
    with pytest.raises(WriteError):
        db.rate_limits.insert_one({"_id": "x", "count": "muchas"})
    with pytest.raises(WriteError):
        db.reports.insert_one({"status": "INVENTADO"})
