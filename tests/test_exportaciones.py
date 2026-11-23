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


class MenuFalso:
    instancias = []

    def __init__(self, *args, **kwargs):
        self.comandos = []
        self.bindings = {}
        self.popup = None
        self.destroy_llamado = False
        self.grab_llamado = False
        MenuFalso.instancias.append(self)

    def add_command(self, **kwargs):
        self.comandos.append(kwargs.get("label"))

    def bind(self, secuencia, funcion):
        self.bindings[secuencia] = funcion

    def tk_popup(self, x, y):
        self.popup = (x, y)

    def grab_release(self):
        self.grab_llamado = True

    def destroy(self):
        self.destroy_llamado = True


def crear_funcionario():
    f = logic.Funcionario(
        "TEST001", "Prueba", "Test", "15/05/1985", "41", "1234567",
        "75.5", "175", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.operadora = "412"
    f.genero = "Masculino"
    f.residencia_municipio = "Arismendi"
    f.residencia_pueblo = "Atamo"
    f.datos_laborales("Oficial", "La Asunción (Arismendi)", "10 años", "850.00")
    f.plan_vivienda(
        "SI", "Sector Centro", "Propia", "Arismendi", "Atamo", "Vivienda",
        "INAVI", "Entidad Bancaria", "SI", "01/01/2026",
    )
    f.estado_vivienda(
        "Propia", "Sala:1, Dormitorios:2", "De 5 a 10 años",
        "Agua:SI, Especifique:", "Pared: Bloque | Techo: Zinc | Piso: Cemento",
        "Agua potable",
    )
    f.posee_vivienda = "SI"
    f.tenencia_tierra_otra = "Documento privado"
    f.ambiente_vivienda = "Sala:1, Dormitorios:2"
    f.balance_socioeconomico(
        "850.00", "50.00", "900.00", "200.00", "700.00",
        [{"rubro": "Alimentación", "monto": "200.00", "observacion": "Mercado"}],
    )
    f.agregar_familiar(logic.Familiar(
        "Ana", "Test", "Hijo/a", "12", "Femenino", "Soltero/a",
        "Primaria", "Estudiante", "Hogar", "0.00", "Sin observaciones",
    ))
    return f


def main():
    root = tk.Tk()
    try:
        app = ui_mod.UI(root)
        app.usuario_actual = "tester"
        app.usuario_rol = "admin"
        f = crear_funcionario()
        assert app._monto_ficha("1000") == "1000.00"
        assert app._monto_ficha("1000,5") == "1000.50"
        f.salario_mensual = "1000"
        f.ingreso_trabajador = "1000,5"

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {"HOME": tmp}), \
                mock.patch.object(app, "_abrir_archivo") as abrir, \
                mock.patch.object(ui_mod.messagebox, "showinfo") as info, \
                mock.patch.object(ui_mod.messagebox, "showerror") as error:
            directorio = os.path.join(tmp, "SistemaPolicia", "exportaciones")

            secciones = dict(app._secciones_ficha(f))
            personales = secciones["Datos Personales"]
            assert ("Peso (kg)", "75.5") in personales
            assert ("Altura (cm)", "175") in personales
            estacion = ("Estación Policial Municipio Arismendi — "
                        "La Asunción (Arismendi)")
            assert ("Lugar Servicio", estacion) in secciones["Datos Laborales"]

            ruta_txt = app.guardar_txt_ficha(f)
            assert ruta_txt and os.path.exists(ruta_txt), ruta_txt
            assert stat.S_IMODE(os.stat(directorio).st_mode) == 0o700
            assert stat.S_IMODE(os.stat(ruta_txt).st_mode) == 0o600
            assert os.path.dirname(ruta_txt) == directorio
            assert os.path.basename(ruta_txt).startswith("ficha_TEST001_")
            with open(ruta_txt, encoding="utf-8") as archivo:
                contenido = archivo.read()
            assert "FICHA DE FUNCIONARIO" in contenido
            assert "Cédula: TEST001" in contenido
            assert "Peso (kg): 75.5" in contenido
            assert "Altura (cm): 175" in contenido
            assert f"Lugar Servicio: {estacion}" in contenido
            assert "Ubicación Terreno: Sector Centro" in contenido
            assert "Posee Vivienda: SI" in contenido
            assert "Especifique Tenencia: Documento privado" in contenido
            assert "Ambiente: Sala:1, Dormitorios:2" in contenido
            assert "Alimentación: 200.00 (Mercado)" in contenido
            assert "Salario Mensual (Bs.): 1000.00" in contenido
            assert "Ingreso del Trabajador: 1000.50" in contenido
            assert "Disponibilidad Económica: 700.00" in contenido
            assert "FAMILIAR 1" in contenido
            assert "Observación: Sin observaciones" in contenido
            abrir.assert_any_call(ruta_txt)
            info.assert_any_call("Exportado", f"TXT guardado en:\n{ruta_txt}",
                                 parent=root)

            ruta_txt2 = app.guardar_txt_ficha(f)
            assert ruta_txt2 != ruta_txt
            assert os.path.exists(ruta_txt2)

            ruta_pdf = app.exportar_pdf_ficha(f)
            assert ruta_pdf and os.path.exists(ruta_pdf), ruta_pdf
            assert stat.S_IMODE(os.stat(ruta_pdf).st_mode) == 0o600
            assert os.path.dirname(ruta_pdf) == directorio
            assert os.path.basename(ruta_pdf).startswith("ficha_TEST001_")
            with open(ruta_pdf, "rb") as archivo:
                assert archivo.read(4) == b"%PDF"
            abrir.assert_any_call(ruta_pdf)
            info.assert_any_call("Exportado", f"PDF guardado en:\n{ruta_pdf}",
                                 parent=root)
            assert not error.called, error.call_args_list

        with mock.patch.object(ui_mod, "Menu", MenuFalso):
            MenuFalso.instancias.clear()
            app.imprimir_ficha(f)
            menu = MenuFalso.instancias[0]
            assert menu.comandos == ["Imprimir (Sistema)", "Exportar PDF",
                                     "Guardar TXT"], menu.comandos
            assert menu.popup is not None
            assert not menu.destroy_llamado
            assert "<Unmap>" not in menu.bindings
        print("exportaciones PDF/TXT OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
