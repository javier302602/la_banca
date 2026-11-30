"""scripts/crear_cuentas_prueba.py: solo funciona con ENTORNO=desarrollo. En producción (o sin ENTORNO) termina con
error antes de tocar la base de datos."""
import pytest

from scripts import crear_cuentas_prueba


@pytest.mark.parametrize("entorno", ["produccion", "pruebas", "", "Desarrollo"])
def test_fuera_de_desarrollo_no_crea_cuentas(monkeypatch, capsys, entorno):
    monkeypatch.setenv("ENTORNO", entorno)

    async def no_debe_llamarse(*_):
        raise AssertionError("no debe tocar la base de datos")

    monkeypatch.setattr(crear_cuentas_prueba, "crear_o_reponer", no_debe_llamarse)
    assert crear_cuentas_prueba.main() == 1
    assert "solo funciona con ENTORNO=desarrollo" in capsys.readouterr().err
