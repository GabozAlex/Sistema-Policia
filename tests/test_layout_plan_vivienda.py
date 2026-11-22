import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import ui as ui_mod


def main():
    root = tk.Tk()
    root.geometry("1150x760+40+40")
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "tester"
        app.usuario_rol = "admin"
        app.mostrar_registrar_usuario()
        app.tab_vivienda_plan.master.select(app.tab_vivienda_plan)
        root.update()

        assert int(app.input_municipio.cget("width")) == 30
        assert int(app.input_pueblo.cget("width")) == 30
        assert int(app.input_ubicacion_terreno.cget("width")) == 40
        assert int(app.input_condicion_vivienda.cget("width")) == 30
        assert int(app.input_fecha_gestion.entry.cget("width")) == 16

        app.gestion_organismo.set("SI")
        app.organismo_publico.set("Otra")
        app.organismo_privado.set("Otra")
        root.update()

        controles = (
            app.input_municipio,
            app.input_pueblo,
            app.input_ubicacion_terreno,
            app.input_condicion_vivienda,
            app.input_fecha_gestion,
            app.input_organismo_publico_otro,
            app.input_organismo_privado_otro,
        )
        posiciones = {control.winfo_rootx() for control in controles}
        assert len(posiciones) == 1, posiciones
        assert app.input_fecha_gestion.winfo_width() < app.input_municipio.winfo_width()

        print("layout plan vivienda OK")
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
