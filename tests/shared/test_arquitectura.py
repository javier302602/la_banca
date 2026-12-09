"""v2.4 (ADR-024): los módulos m01..m09 no tienen dependencias cíclicas entre sí.

Se lee cada `import` de app/features con `ast` (sin ejecutar nada) y se arma el grafo mXX → mYY. Un módulo
puede usar otro (p. ej. m03 usa las reacciones de m02), pero nunca en los dos sentidos ni en un ciclo largo."""
import ast
import re
from collections import defaultdict
from pathlib import Path

FEATURES = Path(__file__).resolve().parents[2] / "app" / "features"


def grafo() -> dict[str, set[str]]:
    aristas: dict[str, set[str]] = defaultdict(set)
    for archivo in FEATURES.rglob("*.py"):
        origen = archivo.relative_to(FEATURES).parts[0]
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.ImportFrom) and nodo.module:
                nombres = [nodo.module]
            elif isinstance(nodo, ast.Import):
                nombres = [a.name for a in nodo.names]
            else:
                continue
            for nombre in nombres:
                destino = re.match(r"app\.features\.(m\d\d_\w+)", nombre)
                if destino and destino.group(1) != origen:
                    aristas[origen].add(destino.group(1))
    return aristas


def ciclos(aristas: dict[str, set[str]]) -> list[list[str]]:
    encontrados, estado = [], {}

    def visitar(nodo, camino):
        estado[nodo] = "abierto"
        for siguiente in sorted(aristas.get(nodo, ())):
            if estado.get(siguiente) == "abierto":
                encontrados.append(camino[camino.index(siguiente):] + [siguiente])
            elif siguiente not in estado:
                visitar(siguiente, camino + [siguiente])
        estado[nodo] = "cerrado"

    for nodo in sorted(aristas):
        if nodo not in estado:
            visitar(nodo, [nodo])
    return encontrados


def test_hay_nueve_modulos():
    assert sorted(p.name[:3] for p in FEATURES.iterdir() if re.match(r"m\d\d_", p.name)) == [f"m0{i}" for i in range(1, 10)]


def test_cero_dependencias_ciclicas_entre_m01_y_m09():
    assert ciclos(grafo()) == []


def test_el_detector_encuentra_un_ciclo():
    assert ciclos({"m02": {"m03"}, "m03": {"m02"}}) == [["m02", "m03", "m02"]]
