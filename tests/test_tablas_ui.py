import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk
from tkinter import ttk

import logic
import ui as ui_mod


def crear(cedula, nombre, activo):
    f = logic.Funcionario(
        cedula, nombre, "Prueba", "15/05/1985", "41", "1234567",
        "75.5", "1.75", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.activo = activo
    return f


def esperar(root, ms=260):
    root.after(ms, root.quit)
    root.mainloop()


def main():
    tmp = tempfile.mkdtemp(prefix="test_tablas_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        logic.guardar_funcionarios([
            crear("V-99100001", "Zoe Activa", 1),
            crear("V-99100002", "Ana Activa", 1),
            crear("V-99100003", "Inactivo Uno", 0),
        ])

        root = tk.Tk()
        try:
            app = ui_mod.UI(root)
            app.usuario_actual = "tester"
            app.usuario_rol = "admin"
            app.mostrar_pagina_principal()
            root.update()

            assert len(app.tree.get_children()) == 2
            assert app.label_resultados.cget("text") == "2 funcionarios"
            scrollbars = [w for w in app.tree._contenedor.winfo_children()
                          if isinstance(w, ttk.Scrollbar)]
            assert len(scrollbars) == 2, scrollbars
            root.geometry("1180x760")
            root.update()
            assert app.tree._scroll_y.winfo_ismapped()
            assert not app.tree._scroll_x.winfo_ismapped()

            comando = app.tree.heading("Nombre", "command")
            root.tk.call(comando)
            root.update()
            primero = app.tree.item(app.tree.get_children()[0], "values")[1]
            assert primero == "Ana Activa", primero

            app.tree.selection_set("V-99100001")
            root.update()
            assert str(app.btn_editar["state"]) == "normal"
            assert str(app.btn_restaurar["state"]) == "disabled"

            app.mostrar_inactivos_var.set(1)
            app.toggle_inactivos()
            root.update()
            assert len(app.tree.get_children()) == 3
            app.tree.selection_set("V-99100003")
            root.update()
            assert str(app.btn_editar["state"]) == "disabled"
            assert str(app.btn_restaurar["state"]) == "normal"

            app.input_busqueda.delete(0, "end")
            app.input_busqueda.insert(0, "no-existe")
            app.buscar_funcionario()
            root.update()
            assert not app.tree.get_children()
            assert app.tree._vacio.winfo_ismapped()
            assert app.label_resultados.cget("text") == "0 funcionarios"

            app.input_busqueda.delete(0, "end")
            app.input_busqueda.insert(0, "Ana")
            app.input_busqueda.focus_set()
            root.update()
            app.input_busqueda.event_generate("<KeyRelease>")
            esperar(root)
            assert app.tree.get_children() == ("V-99100002",), app.tree.get_children()
            print("tablas, orden, vacio y acciones OK")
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
