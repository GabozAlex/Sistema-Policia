import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import ui as ui_mod


CLAVES = (
    "num_sala",
    "num_sala_comedor",
    "num_cocina",
    "num_cocina_comedor",
    "num_bano",
    "num_dormitorio",
    "num_lavadero",
    "num_patio_terraza",
    "num_frente_porche",
    "num_garaje_estacionamiento",
    "num_deposito_almacen",
)


def main():
    root = tk.Tk()
    root.geometry("1150x760+40+40")
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "tester"
        app.usuario_rol = "admin"
        app.mostrar_registrar_usuario()
        app.tab_vivienda_plan.master.select(app.tab_vivienda_estado)
        root.update()

        textos = []

        def recolectar(widget):
            try:
                valor = widget.cget("text")
                if valor:
                    textos.append(str(valor))
            except Exception:
                pass
            for hijo in widget.winfo_children():
                recolectar(hijo)

        recolectar(root)
        for esperado in ("⌫  Limpiar Campos", "✕  Cancelar",
                         "✓  Guardar Funcionario", "↻  Actualizar totales",
                         "＋  Agregar Familiar"):
            assert esperado in textos, esperado

        entradas = [app._estado_entries[clave] for clave in CLAVES]
        celdas = [entrada.master for entrada in entradas]
        columnas = {int(celda.grid_info()["column"]) for celda in celdas}
        filas = {int(celda.grid_info()["row"]) for celda in celdas}
        anchos = {entrada.winfo_width() for entrada in entradas}

        assert columnas == {0, 1, 2}, columnas
        assert filas == {0, 1, 2, 3}, filas
        assert len(anchos) == 1, anchos
        assert next(iter(anchos)) > 0, anchos
        assert all(int(entrada.cget("width")) == 8 for entrada in entradas)
        assert all(str(entrada.cget("justify")) == "center" for entrada in entradas)
        assert all(entrada.winfo_ismapped() for entrada in entradas)

        print("alineacion ambientes OK")
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
