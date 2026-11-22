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


def main():
    tmp = tempfile.mkdtemp(prefix="test_sesion_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        root = tk.Tk()
        try:
            app = ui_mod.UI(root)
            app.input_usuario.insert(0, "admin")
            app.input_contrasena.insert(0, "admin123")
            app.verificar_login()
            root.update()
            assert app.usuario_actual == "admin"
            assert app.usuario_rol == "admin"

            app.mostrar_registrar_usuario()
            root.update()
            assert app._formulario_activo is True

            app.cerrar_sesion()
            root.update()
            assert app.usuario_actual is None
            assert app.usuario_rol is None
            assert app._formulario_activo is False

            with mock.patch.object(app, "mostrar_pagina_principal") as principal:
                app._atajo_cancelar()
                app._formulario_activo = True
                app._cancelar_formulario()
                root.update()
                assert not principal.called

            with mock.patch.object(app, "inicio_sesion") as login:
                app.mostrar_pagina_principal()
                app.abrir_catalogos()
                app.ver_auditoria()
                assert login.call_count == 3

            app.input_usuario.delete(0, "end")
            app.input_contrasena.delete(0, "end")
            app.input_usuario.insert(0, "admin")
            app.input_contrasena.insert(0, "admin123")
            app.verificar_login()
            app.mostrar_registrar_usuario()
            app._formulario_dirty = True
            with mock.patch.object(ui_mod.messagebox, "askyesno", return_value=False):
                app.cerrar_sesion()
            assert app.usuario_actual == "admin"

            with mock.patch.object(ui_mod.messagebox, "askyesno", return_value=True):
                app.cerrar_sesion()
            root.update()
            assert app.usuario_actual is None
            assert app._formulario_activo is False
            print("sesión y cancelación segura OK")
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
