"""Unidad III · Bloque 6: docs/unidad3/trazabilidad_implementacion.csv (regla → código → prueba) no apunta a nada
que no exista: cada archivo de código existe y cada prueba citada está definida en su archivo."""
import csv
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CSV = RAIZ / "docs/unidad3/trazabilidad_implementacion.csv"


def _filas():
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _partes(celda: str) -> list[str]:
    return [p.strip() for p in celda.split(";") if p.strip()]


def test_columnas_e_ids_unicos():
    filas = _filas()
    assert list(filas[0]) == ["id", "regla", "origen", "archivo_codigo", "prueba"]
    ids = [f["id"] for f in filas]
    assert len(ids) == len(set(ids))
    assert all(f["regla"] and f["origen"] and f["archivo_codigo"] and f["prueba"] for f in filas)


def test_cubre_las_sesiones_escenarios_y_puntos_de_interaccion():
    ids = " ".join(f["id"] for f in _filas())
    for esperado in ["S17-", "S18-", "S19-E-01", "S19-E-02", "S20-TP-01", "S20-TP-02", "S20-TP-03", "S20-TP-04",
                     "S20-TP-05", "S20-TP-06", "S21-TP-01", "S21-TP-04", "S21-TP-05", "S21-TP-06", "S21-TP-07",
                     "S21-TP-08", "S21-TP-09", "S21-TP-10", "S22-", "V24-"]:
        assert esperado in ids, esperado
    pruebas = " ".join(f["prueba"] for f in _filas())
    for punto in ("p01", "p02", "p03", "p05_p06"):
        assert f"test_{punto}_" in pruebas, punto
    assert "P-04" in " ".join(f["origen"] for f in _filas())


def test_archivos_de_codigo_existen():
    faltan = [(f["id"], a) for f in _filas() for a in _partes(f["archivo_codigo"]) if not (RAIZ / a).is_file()]
    assert not faltan, faltan


def test_pruebas_citadas_existen():
    faltan = []
    for fila in _filas():
        for prueba in _partes(fila["prueba"]):
            archivo, _, nombre = prueba.partition("::")
            ruta = RAIZ / archivo
            if not ruta.is_file() or not re.search(rf"^def {re.escape(nombre)}\(", ruta.read_text(encoding="utf-8"), re.M):
                faltan.append((fila["id"], prueba))
    assert not faltan, faltan
