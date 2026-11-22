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


def crear_funcionario():
    f = logic.Funcionario(
        "V-70000001", "Ficha", "Prueba", "15/05/1985", "41", "1234567",
        "75.5", "175", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.datos_laborales("Oficial", "La Asunción (Arismendi)", "10 años", "850.00")
    f.plan_vivienda("SI", "Sector Centro", "Propia", "Arismendi", "Atamo",
                    "Vivienda", "INAVI", "Entidad Bancaria", "SI", "01/01/2026")
    f.estado_vivienda("Propia", "Sala:1, Dormitorios:2", "De 5 a 10 años",
                      "Agua:SI, Especifique:", "Pared: Bloque", "Agua potable")
    return f


def main():
    tmp = tempfile.mkdtemp(prefix="test_ficha_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    root = tk.Tk()
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "tester"
        app.usuario_rol = "admin"
        f = crear_funcionario()
        app.funcionarios = [f]

        root.geometry("1366x768")
        app.ver_funcionario(f.cedula)
        root.update()

        contenido = []
        textos(app._ficha_scroll_frame, contenido)
        assert contenido.count("Fecha de Gestión") == 1, contenido
        assert contenido.count("Fecha Gestión") == 0, contenido
        assert "Peso (kg)" in contenido, contenido
        assert "Altura (cm)" in contenido, contenido
        esperado = ("Estación Policial Municipio Arismendi — "
                    "La Asunción (Arismendi)")
        assert esperado in contenido, contenido

        ancho_canvas = app._ficha_canvas.winfo_width()
        ancho_contenido = app._ficha_scroll_frame.winfo_width()
        assert abs(ancho_canvas - ancho_contenido) <= 4, (
            ancho_canvas, ancho_contenido)

        secciones = dict(app._secciones_ficha(f))
        assert not any(clave == "Fecha Gestión"
                       for clave, _ in secciones["Datos Laborales"])
        assert any(clave == "Fecha Gestión"
                   for clave, _ in secciones["Plan Vivienda"])
        assert ("Lugar Servicio", esperado) in secciones["Datos Laborales"]
        print("ficha sin duplicado y ancho responsive OK")

        app.mostrar_ayuda()
        root.update()
        assert abs(app._ayuda_canvas.winfo_width()
                   - app._ayuda_scroll_frame.winfo_width()) <= 4
        print("ayuda responsive OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass
        logic.DB_FILE = original
        logic._TABLAS_INICIALIZADAS = False
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
