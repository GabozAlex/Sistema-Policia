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
    assert logic.normalizar_cedula("V123") == "V-123"
    assert logic.normalizar_cedula("V-00000001") == "V-1"
    assert logic.normalizar_cedula("V-0") == "V-0"
    assert logic.normalizar_cedula("V-0000") == "V-0"
    assert logic.normalizar_cedula("E-0123") == "E-123"
    assert logic.normalizar_cedula("e 00000001") == "E-1"
    assert logic.normalizar_cedula("J00000001") == "J-1"
    assert logic.normalizar_cedula("sin-digitos") == ""
    for valor in ("V-123456789", "E-123456789", "J-123456789"):
        try:
            logic.normalizar_cedula(valor)
        except ValueError:
            continue
        raise AssertionError(f"{valor} debió rechazarse por exceder 8 dígitos")
    print("cédula canónica OK")


if __name__ == "__main__":
    main()
