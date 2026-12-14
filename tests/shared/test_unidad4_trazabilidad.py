"""Unidad IV (S25–S30): verifica trazabilidad, existencia de entregables y ausencia de plantillas incompletas."""
import csv
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_U4 = RAIZ / "docs" / "unidad4"
CSV = DIR_U4 / "trazabilidad_implementacion.csv"

ARCHIVOS_REQUERIDOS = {
    "README.md",
    "trazabilidad_implementacion.csv",
    "sesion_25/README.md",
    "sesion_25/01_inventario_configuracion.csv",
    "sesion_25/02_ambientes.csv",
    "sesion_25/03_diagrama_variabilidad.mmd",
    "sesion_25/03_diagrama_variabilidad.png",
    "sesion_25/04_pruebas.csv",
    "sesion_25/05_matriz_trazabilidad.csv",
    "sesion_25/06_revision_por_pares.md",
    "sesion_25/ADR-025.md",
    "sesion_26/README.md",
    "sesion_26/contrato_api_openapi.yaml",
    "sesion_26/componentes_s26.mmd",
    "sesion_26/componentes_s26.png",
    "sesion_26/secuencias_s26.mmd",
    "sesion_26/secuencias_s26.png",
    "sesion_26/matriz_errores.csv",
    "sesion_26/matriz_pruebas.csv",
    "sesion_26/matriz_trazabilidad.csv",
    "sesion_26/lista_verificacion.csv",
    "sesion_26/revision_por_pares.md",
    "sesion_26/ADR-026.md",
    "sesion_27/README.md",
    "sesion_27/01_diagnostico_mantenibilidad.csv",
    "sesion_27/diagrama_componentes.mmd",
    "sesion_27/diagrama_componentes.png",
    "sesion_27/matriz_antes_despues.csv",
    "sesion_27/trazabilidad.csv",
    "sesion_27/revision_por_pares.md",
    "sesion_27/ADR-027.md",
    "sesion_28/README.md",
    "sesion_28/01_comparacion_alternativas.csv",
    "sesion_28/diagrama_patrones.mmd",
    "sesion_28/diagrama_patrones.png",
    "sesion_28/02_pruebas_patrones.csv",
    "sesion_28/trazabilidad.csv",
    "sesion_28/revision_por_pares.md",
    "sesion_28/ADR-028.md",
    "sesion_29/README.md",
    "sesion_29/01_diagnostico_responsabilidades.csv",
    "sesion_29/estructura_paquetes.mmd",
    "sesion_29/estructura_paquetes.png",
    "sesion_29/02_contratos_y_validacion_3_niveles.csv",
    "sesion_29/03_pruebas_s29.csv",
    "sesion_29/trazabilidad.csv",
    "sesion_29/revision_por_pares.md",
    "sesion_29/ADR-029.md",
    "sesion_30/README.md",
    "sesion_30/recorrido_e2e_pi4.mmd",
    "sesion_30/recorrido_e2e_pi4.png",
    "sesion_30/trazabilidad.csv",
    "sesion_30/pruebas_pi4.csv",
    "sesion_30/checklist.csv",
    "sesion_30/revision_por_pares.md",
    "sesion_30/ADR-030.md",
}

MARCADORES_INCOMPLETOS = ("________", "[completar]", "[PENDIENTE]", "TODO")


def _filas():
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _partes(celda: str) -> list[str]:
    return [p.strip() for p in celda.split(";") if p.strip()]


def test_archivos_unidad4_existen_y_sin_marcadores():
    faltan = [rel for rel in sorted(ARCHIVOS_REQUERIDOS) if not (DIR_U4 / rel).is_file()]
    assert not faltan, faltan
    vacios = [rel for rel in sorted(ARCHIVOS_REQUERIDOS) if (DIR_U4 / rel).stat().st_size == 0]
    assert not vacios, vacios
    incompletos = []
    for archivo in sorted(DIR_U4.rglob("*")):
        if not archivo.is_file():
            continue
        if archivo.suffix.lower() == ".png":
            assert archivo.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), archivo.name
            continue
        contenido = archivo.read_text(encoding="utf-8")
        for marca in MARCADORES_INCOMPLETOS:
            if marca in contenido:
                incompletos.append((archivo.relative_to(RAIZ).as_posix(), marca))
        if archivo.suffix == ".csv":
            with archivo.open(encoding="utf-8", newline="") as f:
                filas = list(csv.reader(f))
            assert len(filas) >= 2 and all(len(fila) == len(filas[0]) for fila in filas), archivo.name
    assert not incompletos, incompletos


def test_unidad4_trazabilidad_completa():
    filas = _filas()
    assert list(filas[0]) == ["id", "sesion", "requisito", "decision_adr", "archivo_codigo", "prueba"]
    ids = [f["id"] for f in filas]
    assert len(ids) == len(set(ids))
    assert {f["sesion"] for f in filas} == {"S25", "S26", "S27", "S28", "S29", "S30"}

    faltan_adr = [f["decision_adr"] for f in filas if not (RAIZ / f["decision_adr"]).is_file()]
    assert not faltan_adr, faltan_adr

    faltan_codigo = [
        (f["id"], ruta) for f in filas for ruta in _partes(f["archivo_codigo"]) if not (RAIZ / ruta).is_file()
    ]
    assert not faltan_codigo, faltan_codigo

    faltan_pruebas = []
    for fila in filas:
        for prueba in _partes(fila["prueba"]):
            archivo, _, nombre = prueba.partition("::")
            ruta = RAIZ / archivo
            if not ruta.is_file() or not re.search(rf"^def {re.escape(nombre)}\(", ruta.read_text(encoding="utf-8"), re.M):
                faltan_pruebas.append((fila["id"], prueba))
    assert not faltan_pruebas, faltan_pruebas
