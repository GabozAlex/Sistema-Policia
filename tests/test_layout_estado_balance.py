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
        app.tab_vivienda_plan.master.select(app.tab_vivienda_estado)
        root.update()

        estado_controles = (
            app.input_tenencia_tierra_otra,
            app.input_tiempo_ocupacion,
            app._estado_entries["serv_especifico"],
        )
        assert all(int(control.cget("width")) == 30 for control in estado_controles)

        assert not app._estado_entries["serv_especifico"].winfo_ismapped()
        app.tenencia_tierra.set("Otra")
        app._serv_vars["serv_otro"].set("SI")
        root.update()
        assert all(control.winfo_ismapped() for control in estado_controles)
        posiciones = {control.winfo_rootx() for control in estado_controles}
        assert len(posiciones) == 1, posiciones

        app._serv_vars["serv_ninguno"].set("SI")
        root.update()
        assert all(
            app._serv_vars[key].get() == "NO"
            for key in ("serv_agua", "serv_cloaca", "serv_alumbrado", "serv_aseo",
                        "serv_telefono", "serv_otro")
        )
        assert not app._estado_entries["serv_especifico"].winfo_ismapped()
        app._serv_vars["serv_agua"].set("SI")
        root.update()
        assert app._serv_vars["serv_ninguno"].get() == "NO"

        app.tab_vivienda_plan.master.select(app.tab_balance)
        root.update()
        balance_controles = tuple(app._bal_entries.values())
        assert all(int(control.cget("width")) == 20 for control in balance_controles)
        posiciones = {control.winfo_rootx() for control in balance_controles}
        assert len(posiciones) == 1, posiciones

        assert app._formatear_monto("1000") == "1000.00"
        assert app._formatear_monto("1000,5") == "1000.50"
        assert app._formatear_monto("abc") == "abc"
        assert app._formatear_monto("") == ""
        entrada = app._bal_entries["ingreso_trabajador"]
        entrada.delete(0, "end")
        entrada.insert(0, "1500")
        app._normalizar_monto_entry(entrada)
        assert entrada.get() == "1500.00"

        entrada.delete(0, "end")
        entrada.insert(0, "1000,5")
        otro = app._bal_entries["ingreso_familiar_adicional"]
        otro.delete(0, "end")
        otro.insert(0, "200")
        iid = app._bal_tree.get_children()[0]
        app._bal_tree.item(iid, values=(iid, "300,25", "obs"))
        montos, egresos = app._montos_balance_para_guardar()
        assert montos[0] == "1000.50" and montos[1] == "200.00", montos
        assert egresos[0]["monto"] == "300.25", egresos

        print("layout estado vivienda y balance OK")
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
