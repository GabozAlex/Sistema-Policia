import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import logic
import ui as ui_mod


def crear(cedula, nombre, apellido):
    f = logic.Funcionario(
        cedula, nombre, apellido, "15/05/1985", "41", "1234567",
        "75.5", "1.75", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.activo = 1
    return f


def buscar(app, texto):
    app.input_busqueda.delete(0, "end")
    app.input_busqueda.insert(0, texto)
    app.buscar_funcionario()
    return set(app.tree.get_children())


def main():
    tmp = tempfile.mkdtemp(prefix="test_busqueda_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        logic.guardar_funcionarios([
            crear("12345678", "Ana", "Busqueda"),
            crear("87654321", "Beto", "Busqueda"),
        ])

        root = tk.Tk()
        try:
            app = ui_mod.UI(root)
            app.usuario_actual = "tester"
            app.usuario_rol = "admin"
            app.mostrar_pagina_principal()
            root.update()

            assert buscar(app, "V-12345678") == {"V-12345678"}
            assert buscar(app, "V-1234") == {"V-12345678"}
            assert buscar(app, "12345678") == {"V-12345678"}
            assert buscar(app, "Ana") == {"V-12345678"}
            assert buscar(app, "V-8765") == {"V-87654321"}

            app._programar_busqueda()
            assert app._busqueda_after is not None
            app.mostrar_ayuda()
            assert app._busqueda_after is None
            print("búsqueda por cédula visible y temporizador OK")
        finally:
            try:
                root.destroy()
            except Exception:
                pass
    finally:
        logic.DB_FILE = original
        logic._TABLAS_INICIALIZADAS = False
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
