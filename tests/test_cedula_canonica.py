import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic


def main():
    assert logic.normalizar_cedula("V-0123") == "V-123"
    assert logic.normalizar_cedula("0123") == "V-123"
    assert logic.normalizar_cedula("V-00000001") == "V-1"
    assert logic.normalizar_cedula("V-0") == "V-0"
    assert logic.normalizar_cedula("V-0000") == "V-0"
    assert logic.normalizar_cedula("sin-digitos") == ""
    assert logic.normalizar_cedula("V-123456789") == "V-12345678"
    print("cédula canónica OK")


if __name__ == "__main__":
    main()
