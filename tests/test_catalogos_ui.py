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
from tkinter import ttk

import logic
import ui as ui_mod


def buscar(widget, condicion, salida):
    try:
        if widget.winfo_exists() and condicion(widget):
            salida.append(widget)
    except Exception:
        pass
    try:
        for hijo in widget.winfo_children():
            buscar(hijo, condicion, salida)
    except Exception:
        pass


def boton(parent, texto):
    encontrados = []
    buscar(parent, lambda w: isinstance(w, tk.Button) and w.cget("text") == texto,
           encontrados)
    assert len(encontrados) == 1, (texto, encontrados)
    return encontrados[0]


def main():
    tmp = tempfile.mkdtemp(prefix="test_catalogos_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        municipio = logic.valores_catalogo("municipio")[0]
        logic.agregar_catalogo("pueblo", "Sector Dependiente", municipio)
        logic.agregar_catalogo("municipio", "Municipio Test Borrar")
        logic.agregar_catalogo("pueblo", "Sector Test Borrar", "Municipio Test Borrar")

        root = tk.Tk()
        try:
            app = ui_mod.UI(root)
            app.usuario_actual = "admin"
            app.usuario_rol = "admin"
            app.abrir_catalogos()
            root.update()

            nav = app._catalog_nav
            paginas = app._catalog_pages
            assert nav.size() == 10, nav.size()
            assert len(paginas) == 10, len(paginas)

            nav.selection_clear(0, "end")
            nav.selection_set(9)
            nav.event_generate("<<ListboxSelect>>")
            root.update()
            assert app._catalogo_activo == 9
            print("navegación de catálogos completa OK")

            page_pueblo = paginas[8]
            original_modal = app._ventana_modal
            creados = {}

            def modal_registrado(*args, **kwargs):
                dlg = original_modal(*args, **kwargs)
                dlg.wait_window = lambda: None
                creados["dlg"] = dlg
                return dlg

            with mock.patch.object(app, "_ventana_modal",
                                   side_effect=modal_registrado):
                boton(page_pueblo, "Agregar").invoke()
            root.update()

            dlg = creados["dlg"]
            combos = []
            buscar(dlg, lambda w: isinstance(w, ttk.Combobox), combos)
            assert len(combos) == 1, combos
            assert list(combos[0].cget("values")) == logic.valores_catalogo("municipio")
            assert str(combos[0].cget("state")) == "readonly"
            dlg.destroy()
            print("pueblo con municipio desplegable OK")

            page_municipio = paginas[7]
            trees = []
            buscar(page_municipio, lambda w: isinstance(w, ttk.Treeview), trees)
            assert len(trees) == 1, trees
            tree = trees[0]
            tree.selection_set("Municipio Test Borrar")
            with mock.patch.object(ui_mod.messagebox, "showwarning") as aviso, \
                    mock.patch.object(ui_mod.messagebox, "askyesno",
                                      return_value=False) as confirmar, \
                    mock.patch.object(ui_mod, "eliminar_catalogo") as eliminar:
                boton(page_municipio, "Eliminar").invoke()
                root.update()
            assert aviso.called
            assert "No se puede eliminar" in aviso.call_args.args
            assert not confirmar.called
            assert not eliminar.called
            assert "Municipio Test Borrar" in logic.valores_catalogo("municipio")
            print("municipio con pueblos no se elimina OK")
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
