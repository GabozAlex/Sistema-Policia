import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import logic
import ui as ui_mod

ETIQUETA = "Plan Vivienda: Ubicación del terreno"


def main():
    root = tk.Tk()
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "tester"
        app.usuario_rol = "admin"
        app.mostrar_registrar_usuario()
        root.update()

        app.posee_terreno.set("SI")
        root.update()
        assert str(app.input_ubicacion_terreno.cget("state")) == "normal"
        assert ETIQUETA in app._faltantes_obligatorios()

        app.input_ubicacion_terreno.delete(0, "end")
        app.input_ubicacion_terreno.insert(0, "Sector Centro")
        assert ETIQUETA not in app._faltantes_obligatorios()

        app.input_ubicacion_terreno.delete(0, "end")
        detalle = [item for item in app._faltantes_detallados()
                   if item[0] == ETIQUETA]
        assert detalle and detalle[0][2] is app.input_ubicacion_terreno

        f = logic.Funcionario(
            "V-99999991", "Ubicacion", "Prueba", "15/05/1985", "41",
            "1234567", "75.5", "1.75", "Soltero/a", "Calle 1, Casa 2, Centro",
        )
        f.terreno_propio = "SI"
        f.ubicacion_terreno = "Sector Norte"
        f.posee_vivienda = "NO"
        f.gestion_organismo_oficial = "NO"
        f.tenencia_tierra = "Propia"
        f.tiempo_ocupacion = "De 5 a 10 años"
        app._cargar_datos_en_formulario(f)
        root.update()
        assert app.input_ubicacion_terreno.get() == "Sector Norte"
        assert ETIQUETA not in app._faltantes_obligatorios()

        app.posee_terreno.set("NO")
        root.update()
        assert str(app.input_ubicacion_terreno.cget("state")) == "disabled"
        assert app.input_ubicacion_terreno.get() == ""
        print("ubicacion terreno OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
