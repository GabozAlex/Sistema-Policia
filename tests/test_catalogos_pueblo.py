import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic


def esperar_error(tipo, valor, detalle):
    try:
        logic.agregar_catalogo(tipo, valor, detalle)
    except ValueError:
        return
    raise AssertionError(f"Se aceptó catálogo inválido: {tipo} {valor!r} {detalle!r}")


def main():
    tmp = tempfile.mkdtemp(prefix="test_catalogos_pueblo_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        municipio = logic.valores_catalogo("municipio")[0]
        esperar_error("pueblo", "Sector Sin Municipio", "")
        esperar_error("pueblo", "Sector Invalido", "Municipio inexistente")

        logic.agregar_catalogo("pueblo", "Sector Nuevo", municipio.lower())
        registros = [r for r in logic.cargar_catalogo("pueblo")
                     if r["valor"] == "Sector Nuevo"]
        assert registros == [{"valor": "Sector Nuevo", "detalle": municipio}], registros

        logic.agregar_catalogo("municipio", "Municipio Temporal")
        assert "Municipio Temporal" in logic.valores_catalogo("municipio")

        semilla = {r["valor"]: r["detalle"] for r in logic.cargar_catalogo("pueblo")}
        for valor, detalle in logic.PUEBLOS_OFICIALES:
            assert semilla.get(valor) == detalle, (valor, detalle, semilla.get(valor))
        assert semilla["Los Millanes (Gómez)"] == "Gómez"
        assert semilla["Los Millanes (Marcano)"] == "Marcano"
        assert semilla["Chacachacare (Macanao)"] == "Península de Macanao"
        assert semilla["Chacachacare (Tubores)"] == "Tubores"
        assert semilla["Las Guevaras"] == "Antonio Díaz"
        assert "Los Millanes" not in semilla and "Chacachacare" not in semilla
        print("catálogo de pueblos con municipio OK")
    finally:
        logic.DB_FILE = original
        logic._TABLAS_INICIALIZADAS = False
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
