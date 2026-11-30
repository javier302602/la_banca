"""Crea (o repone) 2 cuentas de PRUEBA activas, con nombre y carrera, para revisar la app en local.

    admin.prueba@unas.edu.pe       @admin_prueba       → agrégala a ADMIN_EMAILS para ver el panel /admin
    estudiante.prueba@unas.edu.pe  @estudiante_prueba

Solo funciona con ENTORNO=desarrollo (nunca en producción). Es repetible: si la cuenta ya existe, la deja ACTIVA,
le repone la contraseña y le quita advertencias, suspensiones o baneos.

Uso (dentro del contenedor de la app):
    docker compose exec app python -m scripts.crear_cuentas_prueba
Contraseña: la de CUENTAS_PRUEBA_CONTRASENA o, si no está, «Prueba1234». No la uses con datos reales.
"""
import asyncio
import os
import sys
from datetime import datetime, timezone

CONTRASENA_POR_OMISION = "Prueba1234"
CUENTAS = [  # (usuario del correo, nickname, nombre)
    ("admin.prueba", "admin_prueba", "Admin de Prueba"),
    ("estudiante.prueba", "estudiante_prueba", "Estudiante de Prueba"),
]
CARRERA_PREFERIDA = "Ingeniería en Informática y Sistemas"


async def crear_o_reponer(correo: str, nickname: str, nombre: str, carrera: str, contrasena: str) -> str:
    from app.shared.config.provider import variable
    from app.shared.db.mapeo import estudiante_a_doc
    from app.shared.db.mongo import asegurar_indices_una_vez, base_de_datos
    from app.shared.domain.entities import AceptacionTerminos, EnlaceUnUso, EstadoCuenta, Estudiante
    from app.shared.security.hashing import BcryptPasswordHasher

    await asegurar_indices_una_vez()
    db = base_de_datos()
    ahora = datetime.now(timezone.utc)
    hash_ = await asyncio.to_thread(BcryptPasswordHasher().hash, contrasena)
    if await db.accounts.find_one({"email": correo}):
        await db.accounts.update_one({"email": correo}, {"$set": {
            "passwordHash": hash_, "status": EstadoCuenta.ACTIVA.value, "fullName": nombre, "career": carrera,
            "banned": False, "suspendedUntil": None, "pendingWarning": None}})
        return "repuesta"
    cuenta = Estudiante("", correo, hash_, nickname, EstadoCuenta.ACTIVA, ahora,
                        AceptacionTerminos(variable("TERMINOS_VERSION", "pendiente"), ahora),
                        activacion=EnlaceUnUso(None, None, [ahora]), fecha_activacion=ahora,
                        nombre=nombre, carrera=carrera)
    await db.accounts.insert_one(estudiante_a_doc(cuenta))
    return "creada"


def main() -> int:
    from app.shared.config.carreras import carreras
    from app.shared.config.moderacion import es_admin
    from app.shared.config.provider import get_config, variable
    from app.shared.domain.entities import ClaveParametro
    from app.shared.domain.reglas import validar_contrasena

    if variable("ENTORNO", "") != "desarrollo":
        print("Este script solo funciona con ENTORNO=desarrollo.", file=sys.stderr)
        return 1
    try:
        contrasena = validar_contrasena(os.environ.get("CUENTAS_PRUEBA_CONTRASENA") or CONTRASENA_POR_OMISION)
    except ValueError as error:
        print(f"Contraseña no válida: {error}", file=sys.stderr)
        return 1
    dominio = get_config().texto(ClaveParametro.DOMINIO_INSTITUCIONAL)
    lista = carreras()
    carrera = CARRERA_PREFERIDA if CARRERA_PREFERIDA in lista else lista[0]
    for usuario, nickname, nombre in CUENTAS:
        correo = f"{usuario}@{dominio}"
        resultado = asyncio.run(crear_o_reponer(correo, nickname, nombre, carrera, contrasena))
        rol = "admin" if es_admin(correo) else "estudiante"
        print(f"{correo:<36} @{nickname:<18} ACTIVA  {rol:<10} ({resultado})")
    if not es_admin(f"admin.prueba@{dominio}"):
        print(f"Aviso: agrega admin.prueba@{dominio} a ADMIN_EMAILS y reinicia la app para ver /admin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
