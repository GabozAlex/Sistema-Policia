import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic


def main():
    jerarquias = logic.valores_catalogo("jerarquia")
    assert jerarquias == logic.JERARQUIAS_OFICIALES, jerarquias
    assert len(jerarquias) == 9

    estaciones = logic.cargar_catalogo("lugar_servicio")
    valores = [e["valor"] for e in estaciones]
    esperados = [valor for valor, _ in logic.ESTACIONES_OFICIALES]
    assert valores == esperados, valores
    assert len(valores) == 11
    assert len({e["detalle"] for e in estaciones}) == 11
    assert not any(t in valor.lower() for valor in valores
                   for t in ("base", "comando", "sede"))

    municipios = set(logic.valores_catalogo("municipio"))
    nombres = {f"Estación Policial Municipio {m}" for m in municipios}
    assert set(valores) == nombres, (nombres - set(valores), set(valores) - nombres)
    print("catalogos sedes y jerarquias OK")


if __name__ == "__main__":
    main()
