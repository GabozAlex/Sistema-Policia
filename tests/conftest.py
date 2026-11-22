import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("DB_MODE", "test")

BASE_DATOS = (
    ROOT / "src" / "data" / "funcionarios.db",
    ROOT / "src" / "data" / "funcionarios_prueba.db",
)


@pytest.fixture(autouse=True)
def bases_aisladas(tmp_path):
    copias = {}
    for ruta in BASE_DATOS:
        copia = tmp_path / ruta.name
        shutil.copy2(ruta, copia)
        copias[ruta] = copia
        shutil.copy2(copia, ruta)

    import logic

    db_file = logic.DB_FILE
    inicializadas = logic._TABLAS_INICIALIZADAS
    yield
    logic.DB_FILE = db_file
    logic._TABLAS_INICIALIZADAS = inicializadas
    for ruta, copia in copias.items():
        shutil.copy2(copia, ruta)
