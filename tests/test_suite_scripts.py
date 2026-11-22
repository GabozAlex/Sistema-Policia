import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVOS = sorted(
    ruta for ruta in (ROOT / "tests").glob("test_*.py")
    if ruta.name != "test_suite_scripts.py"
)


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=lambda ruta: ruta.stem)
def test_script_regresion(archivo):
    entorno = os.environ.copy()
    entorno["DB_MODE"] = "test"
    resultado = subprocess.run(
        [sys.executable, str(archivo)],
        cwd=ROOT,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=240,
    )
    assert resultado.returncode == 0, (
        f"{archivo.name} falló\n"
        f"stdout:\n{resultado.stdout}\n"
        f"stderr:\n{resultado.stderr}"
    )
