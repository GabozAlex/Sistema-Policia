import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import logic
import ui as ui_mod


def cerrar_toplevels(root):
    for widget in list(root.winfo_children()):
        if isinstance(widget, tk.Toplevel):
            try:
                widget.grab_release()
            except Exception:
                pass
            widget.destroy()


def main():
    root = tk.Tk()
    errores = []
    root.report_callback_exception = lambda exc, val, tb: errores.append((exc, val))
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "admin"
        app.usuario_rol = "admin"
        root.update()

        win = tk.Toplevel(root)
        ui_mod._activar_modal(win)
        assert win.grab_current() == win
        cerrar_toplevels(root)
        print("activacion modal OK")

        win = app._ventana_modal("Prueba grab", 300, 200, modal=True)
        root.update()
        original_aviso = ui_mod.messagebox.showwarning

        def aviso_con_grab_robado(*args, **kwargs):
            win.grab_release()

        ui_mod.messagebox.showwarning = aviso_con_grab_robado
        try:
            app._mensaje("showwarning", "Prueba", "Aviso", parent=win)
        finally:
            ui_mod.messagebox.showwarning = original_aviso
        root.update()
        assert win.grab_current() == win
        cerrar_toplevels(root)
        print("grab modal restaurado tras aviso OK")

        app.mostrar_registrar_usuario()
        root.update()

        def botones_de_cambio_clave(widget):
            for hijo in widget.winfo_children():
                if isinstance(hijo, tk.Button) and hijo.cget("text") == "Cambiar contraseña":
                    yield hijo
                yield from botones_de_cambio_clave(hijo)

        assert not list(botones_de_cambio_clave(app.pagina_principal))
        print("boton cambiar contraseña oculto para cuenta base OK")

        avisos = []
        aviso_original = ui_mod.messagebox.showwarning
        ui_mod.messagebox.showwarning = lambda *args, **kwargs: avisos.append((args, kwargs))
        toplevels_antes = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        try:
            app.cambiar_contrasena()
        finally:
            ui_mod.messagebox.showwarning = aviso_original
        toplevels_despues = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        assert avisos and "base" in str(avisos[-1][0][1]).lower(), avisos
        assert len(toplevels_despues) == len(toplevels_antes)
        print("cambio de contraseña bloqueado para cuenta base OK")

        app.usuario_actual = "usuario_temporal"
        app.usuario_rol = "viewer"
        avisos_rol = []
        aviso_original = ui_mod.messagebox.showwarning
        ui_mod.messagebox.showwarning = lambda *args, **kwargs: avisos_rol.append((args, kwargs))
        try:
            app.mostrar_registrar_usuario()
            app.guardar_funcionario()
            app.editar_funcionario("V-00000000")
            app.abrir_catalogos()
            app.ver_auditoria()
        finally:
            ui_mod.messagebox.showwarning = aviso_original
        root.update()
        assert len(avisos_rol) == 5, avisos_rol
        assert not [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        print("guardias de rol en UI OK")

        app.usuario_rol = "editor"
        app.mostrar_registrar_usuario()
        root.update()
        assert list(botones_de_cambio_clave(app.pagina_principal))
        app.usuario_actual = "admin"
        app.usuario_rol = "admin"
        app.mostrar_registrar_usuario()
        root.update()
        print("boton disponible para cuenta creada OK")

        app.input_fecha_nacimiento.insert(0, "1985-05-15")
        root.update()
        assert app.input_fecha_nacimiento.get() == "15/05/1985"

        avisos_fecha = []
        aviso_original = ui_mod.messagebox.showwarning
        ui_mod.messagebox.showwarning = lambda *args, **kwargs: avisos_fecha.append((args, kwargs))
        try:
            app.input_fecha_nacimiento.insert(0, "2099-01-01")
        finally:
            ui_mod.messagebox.showwarning = aviso_original
        root.update()
        assert app.input_fecha_nacimiento.get() == ""
        assert avisos_fecha

        app.input_fecha_nacimiento.insert(0, "15/05/1985")
        app.input_fecha_nacimiento.abrir()
        root.update()
        assert not errores, errores
        assert cerrar_toplevels(root) is None
        print("selector de fecha modal con fechas legacy OK")

        def widgets_de(widget, tipo):
            for hijo in widget.winfo_children():
                if isinstance(hijo, tipo):
                    yield hijo
                yield from widgets_de(hijo, tipo)

        tree = app._bal_tree
        items = tree.get_children()
        assert items
        tree.selection_set(items[0])
        valor_antes = tree.item(items[0], "values")[1]
        app._abrir_editor_egreso(tree, items[0])
        root.update()
        assert not errores, errores
        dlg = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
        entradas = list(widgets_de(dlg, tk.Entry))
        boton_guardar = next(b for b in widgets_de(dlg, tk.Button)
                             if b.cget("text") == "Guardar")

        avisos = []
        aviso_original = ui_mod.messagebox.showwarning
        ui_mod.messagebox.showwarning = lambda *args, **kwargs: avisos.append((args, kwargs))
        try:
            for invalido in ("abc", "-50", "nan", "1,000.50"):
                entradas[0].delete(0, tk.END)
                entradas[0].insert(0, invalido)
                boton_guardar.invoke()
                root.update()
        finally:
            ui_mod.messagebox.showwarning = aviso_original
        assert avisos and tree.item(items[0], "values")[1] == valor_antes
        assert dlg.winfo_exists()

        entradas[0].delete(0, tk.END)
        entradas[0].insert(0, "1500,50")
        boton_guardar.invoke()
        root.update()
        assert tree.item(items[0], "values")[1] == "1500.50"
        assert not dlg.winfo_exists()
        assert not errores, errores
        cerrar_toplevels(root)
        print("edicion de egreso modal con monto validado OK")

        app._formulario_dirty = False
        for accion in (app.abrir_catalogos, app.gestionar_usuarios, app.ver_auditoria):
            accion()
            root.update()
            assert not errores, errores
            assert [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
            cerrar_toplevels(root)
        print("catalogos, usuarios y auditoria modales OK")

        app.mostrar_registrar_usuario()
        root.update()
        app._formulario_dirty = True
        avisos_dirty = []
        aviso_original = ui_mod.messagebox.showwarning
        ui_mod.messagebox.showwarning = lambda *args, **kwargs: avisos_dirty.append((args, kwargs))
        try:
            app.abrir_catalogos()
        finally:
            ui_mod.messagebox.showwarning = aviso_original
        root.update()
        assert avisos_dirty
        assert not [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        app._formulario_dirty = False

        valor_catalogo = "ZZPruebaCatalogo"
        logic.agregar_catalogo("estado_civil", valor_catalogo)
        try:
            app.abrir_catalogos()
            root.update()
            cerrar_toplevels(root)
            root.update()
            assert valor_catalogo in app.input_estado_civil.cget("values")
        finally:
            logic.eliminar_catalogo("estado_civil", valor_catalogo)
        print("catalogos no refrescan formulario dirty y combos se actualizan OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
