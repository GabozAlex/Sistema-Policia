import os
import stat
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


def encontrar_boton(widget, texto, salida):
    if not widget.winfo_exists():
        return
    try:
        if isinstance(widget, tk.Button) and texto in str(widget.cget("text")):
            salida.append(widget)
    except Exception:
        pass
    for hijo in widget.winfo_children():
        encontrar_boton(hijo, texto, salida)


def invocar_click_real(root, menu, indice):
    menu.activate(indice)
    root.tk.call("::tk::MenuInvoke", str(menu), indice)


def crear_funcionario():
    f = logic.Funcionario(
        "V-71000001", "Ficha", "Exportacion", "15/05/1985", "41", "1234567",
        "75.5", "175", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.datos_laborales("Oficial", "La Asunción (Arismendi)", "10 años", "850.00")
    return f


def main():
    tmp = tempfile.mkdtemp(prefix="test_exportacion_ficha_ui_")
    original_db = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    root = tk.Tk()
    try:
        with mock.patch.dict(os.environ, {"HOME": tmp}), \
                mock.patch.object(ui_mod.messagebox, "showinfo") as info, \
                mock.patch.object(ui_mod.messagebox, "showerror") as error, \
                mock.patch.object(ui_mod.UI, "_abrir_archivo") as abrir:
            app = ui_mod.UI(root)
            app.usuario_actual = "tester"
            app.usuario_rol = "admin"
            f = crear_funcionario()
            app.funcionarios = [f]
            root.geometry("1024x700")
            app.ver_funcionario(f.cedula)
            root.update()

            botones = []
            encontrar_boton(root, "Imprimir Ficha", botones)
            assert len(botones) == 1, botones
            botones[0].invoke()
            root.update()
            menu = getattr(app, "_menu_exportacion", None)
            assert menu is not None and menu.winfo_exists(), menu
            assert menu.index("end") >= 2, menu.index("end")

            invocar_click_real(root, menu, 1)
            root.update()
            rutas_pdf = list((Path(tmp) / "SistemaPolicia" / "exportaciones").glob("*.pdf"))
            assert len(rutas_pdf) == 1, rutas_pdf
            assert stat.S_IMODE(rutas_pdf[0].stat().st_mode) == 0o600
            assert not error.called, error.call_args_list
            assert any("PDF guardado" in str(llamada) for llamada in info.call_args_list)

            botones[0].invoke()
            root.update()
            menu = getattr(app, "_menu_exportacion", None)
            assert menu is not None and menu.winfo_exists(), menu
            invocar_click_real(root, menu, 2)
            root.update()
            rutas_txt = list((Path(tmp) / "SistemaPolicia" / "exportaciones").glob("*.txt"))
            assert len(rutas_txt) == 1, rutas_txt
            assert stat.S_IMODE(rutas_txt[0].stat().st_mode) == 0o600
            assert not error.called, error.call_args_list
            assert any("TXT guardado" in str(llamada) for llamada in info.call_args_list)
            assert abrir.call_count == 2, abrir.call_args_list
            print("exportación PDF/TXT desde botón de ficha OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass
        logic.DB_FILE = original_db
        logic._TABLAS_INICIALIZADAS = False
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
