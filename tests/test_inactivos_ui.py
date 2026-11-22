import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import logic
import ui as ui_mod


def crear(cedula, nombre, activo):
    f = logic.Funcionario(
        cedula, nombre, "Prueba", "15/05/1985", "41", "1234567",
        "75.5", "1.75", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.activo = activo
    return f


def textos(widget, salida):
    try:
        if widget.winfo_exists():
            valor = widget.cget("text")
            if valor:
                salida.append(str(valor))
    except Exception:
        pass
    try:
        for hijo in widget.winfo_children():
            textos(hijo, salida)
    except Exception:
        pass


def main():
    tmp = tempfile.mkdtemp(prefix="test_inactivos_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        logic.guardar_funcionarios([
            crear("V-99000001", "Activo", 1),
            crear("V-99000002", "InactivoUno", 0),
            crear("V-99000003", "InactivoDos", 0),
        ])

        root = tk.Tk()
        try:
            app = ui_mod.UI(root)
            app.usuario_actual = "tester"
            app.usuario_rol = "admin"
            app.mostrar_pagina_principal()
            root.update()

            assert len(app.tree.get_children()) == 1
            app.mostrar_inactivos_var.set(1)
            app.toggle_inactivos()
            root.update()
            assert len(app.tree.get_children()) == 3
            assert "V-99000002" in app.tree.get_children()

            app.mostrar_pagina_principal()
            root.update()
            assert app.mostrar_inactivos_var.get() == 1
            assert len(app.tree.get_children()) == 3

            app.ver_funcionario("V-99000002")
            root.update()
            contenido = []
            textos(app._imprimir_content, contenido)
            assert any("InactivoUno" in t for t in contenido), contenido

            with mock.patch.object(ui_mod.messagebox, "askyesno", return_value=True):
                app.restaurar_funcionario("V-99000002", app._imprimir_content)
                root.update()
            assert logic.cargar_funcionarios(incluir_inactivos=True)
            restaurado = [f for f in logic.cargar_funcionarios(incluir_inactivos=True)
                          if f.cedula == "V-99000002"][0]
            assert restaurado.activo == 1

            app.mostrar_inactivos_var.set(1)
            app.toggle_inactivos()
            app.input_busqueda.delete(0, "end")
            app.input_busqueda.insert(0, "InactivoDos")
            app.buscar_funcionario()
            root.update()
            assert "V-99000003" in app.tree.get_children()

            app.mostrar_inactivos_var.set(0)
            app.toggle_inactivos()
            root.update()
            assert "V-99000003" not in app.tree.get_children()
            print("inactivos UI OK")
        finally:
            try:
                root.destroy()
            except Exception:
                pass
    finally:
        logic.DB_FILE = original
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
