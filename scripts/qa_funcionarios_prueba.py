#!/usr/bin/env python3
"""QA automatico sobre una copia desechable de funcionarios_prueba.db.

Comprueba integridad de datos, UI (formularios, fichas, filtros), round-trip de
edicion, aislamiento entre registros, balance, desactivar/restaurar, usuarios y
catalogos. No modifica la base original: trabaja sobre una copia en /tmp.

Uso:
    DB_MODE=test python3 scripts/qa_funcionarios_prueba.py
    python3 scripts/qa_funcionarios_prueba.py --roundtrip-limit 10
"""
import argparse
import os
import shutil
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")

os.environ["DB_MODE"] = "test"
sys.path.insert(0, SRC)

import logic  # noqa: E402

ORIGEN = logic.DB_FILE

TEXT_FIELDS = [
    "nombre", "apellido", "fecha_nacimiento", "telefono", "operadora", "genero",
    "estado_civil", "residencia", "residencia_municipio", "residencia_pueblo",
    "jerarquia", "lugar_presta_servicio", "tiempo_servicio", "terreno_propio",
    "ubicacion_terreno", "condicion_vivienda", "municipio", "pueblo",
    "necesidad_vivienda", "organismo_publico", "organismo_privado",
    "organismo_publico_otro", "organismo_privado_otro",
    "gestion_organismo_oficial", "fecha_gestion", "tenencia_tierra",
    "ambiente_vivienda", "tiempo_ocupacion", "servicio_vivienda_disponible",
    "materiales_vivienda", "servicio_comunidad", "posee_vivienda",
    "tenencia_tierra_otra",
]
MONEY_FIELDS = [
    "salario_mensual", "ingreso_trabajador", "ingreso_familiar_adicional",
    "total_ingreso_familiar", "egreso_grupo_familiar", "disponibilidad_economica",
]
DECIMAL_FIELDS = ["peso", "altura"]
FAM_TEXT = [
    "nombre", "apellido", "parentesco", "edad", "genero", "estado_civil",
    "nivel_educacion", "profesion_oficio", "lugar_trabajo", "observacion",
]

CHECKS = 0
FINDINGS = []


def hallazgo(severidad, area, mensaje, detalle=""):
    FINDINGS.append({"severidad": severidad, "area": area,
                     "mensaje": mensaje, "detalle": detalle})
    print(f"  [{severidad}] {area}: {mensaje}")
    if detalle:
        for linea in str(detalle).splitlines()[:6]:
            print(f"      {linea}")


def check(condicion, severidad, area, mensaje, detalle=""):
    global CHECKS
    CHECKS += 1
    if not condicion:
        hallazgo(severidad, area, mensaje, detalle)
    return condicion


def _num(valor):
    return round(logic._parse_monto(valor), 2)


def snapshot(f):
    datos = {}
    for campo in TEXT_FIELDS:
        valor = getattr(f, campo, "") or ""
        if campo == "telefono":
            valor = logic.solo_digitos(valor)
        datos[campo] = str(valor)
    for campo in MONEY_FIELDS:
        datos[campo] = _num(getattr(f, campo, "0"))
    for campo in DECIMAL_FIELDS:
        datos[campo] = _num(getattr(f, campo, "0"))
    datos["activo"] = int(getattr(f, "activo", 1))
    datos["familiares"] = [
        {**{c: str(getattr(fam, c, "") or "") for c in FAM_TEXT},
         "ingreso_mensual": _num(getattr(fam, "ingreso_mensual", "0"))}
        for fam in (getattr(f, "grupo_familiar", None) or [])
    ]
    datos["egresos"] = {
        e.get("rubro", ""): (_num(e.get("monto", "0")), e.get("observacion", "") or "")
        for e in (getattr(f, "egresos_mensuales", None) or [])
    }
    return datos


def diferencias(antes, despues):
    diffs = []
    for clave in antes:
        if clave in ("familiares", "egresos"):
            continue
        if antes[clave] != despues.get(clave):
            diffs.append(f"{clave}: {antes[clave]!r} -> {despues.get(clave)!r}")
    fam_a, fam_d = antes["familiares"], despues.get("familiares", [])
    if len(fam_a) != len(fam_d):
        diffs.append(f"familiares: cantidad {len(fam_a)} -> {len(fam_d)}")
    else:
        for i, (a, d) in enumerate(zip(fam_a, fam_d), start=1):
            for clave in a:
                if a[clave] != d.get(clave):
                    diffs.append(f"familiar #{i} {clave}: {a[clave]!r} -> {d.get(clave)!r}")
    egr_a, egr_d = antes["egresos"], despues.get("egresos", {})
    for rubro in set(egr_a) | set(egr_d):
        if egr_a.get(rubro) != egr_d.get(rubro):
            diffs.append(f"egreso {rubro}: {egr_a.get(rubro)!r} -> {egr_d.get(rubro)!r}")
    return diffs


def cargar_todos():
    return logic.cargar_funcionarios(incluir_inactivos=True)


def por_cedula(cedula):
    for f in cargar_todos():
        if f.cedula == cedula:
            return f
    return None


class Captura:
    def __init__(self):
        self.warnings = []
        self.errors = []
        self.infos = []

    def instalar(self, ui_mod):
        def warning(titulo, mensaje, **kw):
            self.warnings.append((titulo, mensaje))
            return "ok"

        def error(titulo, mensaje, **kw):
            self.errors.append((titulo, mensaje))
            return "ok"

        def info(titulo, mensaje, **kw):
            self.infos.append((titulo, mensaje))
            return "ok"

        ui_mod.messagebox.showwarning = warning
        ui_mod.messagebox.showerror = error
        ui_mod.messagebox.showinfo = info
        ui_mod.messagebox.askyesno = lambda *a, **k: True

    def limpiar(self):
        self.warnings.clear()
        self.errors.clear()
        self.infos.clear()


def _textos(widget, salida):
    try:
        if widget.winfo_exists():
            texto = widget.cget("text")
            if texto:
                salida.append(str(texto))
    except Exception:
        pass
    try:
        for hijo in widget.winfo_children():
            _textos(hijo, salida)
    except Exception:
        pass


def _cerrar_toplevels(root):
    import tkinter as tk
    for w in list(root.winfo_children()):
        if isinstance(w, tk.Toplevel):
            try:
                w.grab_release()
            except Exception:
                pass
            try:
                w.destroy()
            except Exception:
                pass


def ejecutar(root, ui_mod, cap, limite_roundtrip):
    app = ui_mod.UI(root)
    app.usuario_actual = "admin"
    app.usuario_rol = "admin"
    app.mostrar_inactivos = False
    app.mostrar_pagina_principal()
    root.update()

    todos = cargar_todos()
    activos = [f for f in todos if int(getattr(f, "activo", 1)) == 1]
    inactivos = [f for f in todos if int(getattr(f, "activo", 1)) == 0]
    semilla = [f for f in todos if f.cedula.startswith("V-77")]

    print(f"Datos: {len(todos)} funcionarios ({len(activos)} activos, "
          f"{len(inactivos)} inactivos), {len(semilla)} semilla")
    check(len(todos) >= 52, "ALTO", "Datos", "Se esperaban al menos 52 funcionarios")
    check(len(inactivos) >= 5, "MEDIO", "Datos", "Se esperaban inactivos para probar")
    check(len(semilla) >= 50, "ALTO", "Datos", "No se encontraron los 50 funcionarios semilla")

    print("Verificando registros legacy...")
    for cedula in ("V-1", "V-123"):
        f = por_cedula(cedula)
        if not check(f is not None, "ALTO", "Legacy",
                     f"No existe el registro legacy {cedula}"):
            continue
        check(bool(f.nombre and f.apellido and f.fecha_nacimiento and f.telefono
                   and f.estado_civil and f.jerarquia and f.lugar_presta_servicio),
              "ALTO", "Legacy", f"{cedula} sigue con datos personales/laborales incompletos")
        check(f.terreno_propio in ("SI", "NO"), "ALTO", "Legacy",
              f"{cedula} no tiene terreno_propio valido")
        check(f.terreno_propio != "SI" or bool(f.ubicacion_terreno), "ALTO",
              "Legacy", f"{cedula} tiene terreno propio sin ubicacion")
        check(bool(f.grupo_familiar), "MEDIO", "Legacy",
              f"{cedula} no tiene familiares cargados")
        check(bool(f.egresos_mensuales), "MEDIO", "Legacy",
              f"{cedula} no tiene egresos cargados")

    print("Verificando alturas en centimetros...")
    alturas = [str(getattr(f, "altura", "") or "").strip() for f in todos
               if str(getattr(f, "altura", "") or "").strip()]
    check(all(a.isdigit() and 50 <= int(a) <= 250 for a in alturas),
          "ALTO", "Unidades", "Hay alturas fuera de 50-250 cm",
          f"ejemplos={alturas[:8]}")
    legacy = por_cedula("V-1")
    check(legacy is not None and legacy.altura == "175", "MEDIO", "Unidades",
          "La altura legacy V-1 no quedo en 175 cm")

    print("Verificando catalogos de sedes y jerarquias...")
    jerarquias = logic.valores_catalogo("jerarquia")
    check(jerarquias == logic.JERARQUIAS_OFICIALES, "ALTO", "Catalogos",
          "El catalogo de jerarquias no coincide con el escalafon oficial",
          f"actual={jerarquias}")
    estaciones = logic.cargar_catalogo("lugar_servicio")
    municipios = set(logic.valores_catalogo("municipio"))
    esperadas = {f"Estación Policial Municipio {m}" for m in municipios}
    actuales = {e["valor"] for e in estaciones}
    check(actuales == esperadas, "ALTO", "Catalogos",
          "El catalogo de estaciones no cubre todos los municipios",
          f"faltan={sorted(esperadas - actuales)} sobran={sorted(actuales - esperadas)}")
    check(not any(t in (e["valor"] or "").lower() for e in estaciones
                  for t in ("base", "comando", "sede")), "ALTO", "Catalogos",
          "Quedaron nombres de bases/comandos/sedes en el catalogo")
    detalles = [e["detalle"] for e in estaciones]
    check(len(detalles) == len(set(detalles)), "MEDIO", "Catalogos",
          "Hay direcciones repetidas en el catalogo de estaciones")

    print("Verificando catalogo de Direccion...")
    pueblos = {r["valor"]: r["detalle"] for r in logic.cargar_catalogo("pueblo")}
    esperados_pueblos = dict(logic.PUEBLOS_OFICIALES)
    check(pueblos == esperados_pueblos, "ALTO", "Catalogos",
          "El catalogo de pueblos/sectores no coincide con la lista de Direccion",
          f"actuales={len(pueblos)} esperados={len(esperados_pueblos)}")
    check("Los Millanes (Gómez)" in pueblos and "Los Millanes (Marcano)" in pueblos
          and "Los Millanes" not in pueblos, "ALTO", "Catalogos",
          "Los Millanes debe distinguirse por municipio")
    check("Chacachacare (Macanao)" in pueblos and "Chacachacare (Tubores)" in pueblos,
          "ALTO", "Catalogos", "Chacachacare debe distinguirse por municipio")
    check(pueblos.get("Las Guevaras") == "Antonio Díaz", "ALTO", "Catalogos",
          "Las Guevaras debe pertenecer a Antonio Díaz")
    check(all(f.residencia_municipio == "Antonio Díaz" for f in todos
              if f.residencia_pueblo == "Las Guevaras"), "MEDIO", "Catalogos",
          "Hay registros de Las Guevaras con municipio distinto a Antonio Díaz")

    print("Verificando catálogo de profesiones y oficios...")
    profesiones = {r["valor"]: r["detalle"] for r in logic.cargar_catalogo("profesion")}
    esperadas_profesiones = dict(logic.PROFESIONES_OFICIOS_OFICIALES)
    check(profesiones == esperadas_profesiones, "ALTO", "Catalogos",
          "El catálogo de profesiones/oficios no coincide con la lista oficial",
          f"actuales={len(profesiones)} esperados={len(esperadas_profesiones)}")
    usados_profesiones = [
        (fam.profesion_oficio or "").strip()
        for f in todos for fam in (getattr(f, "grupo_familiar", None) or [])
        if (fam.profesion_oficio or "").strip()
    ]
    check(all(v in profesiones for v in usados_profesiones), "ALTO", "Catalogos",
          "Hay familiares con profesiones/oficios fuera del catálogo",
          f"ejemplos={sorted(set(usados_profesiones) - set(profesiones))[:5]}")

    # --- Filtros / Ver inactivos ---
    print("Probando filtros y busqueda...")
    check(len(app.tree.get_children()) == len(activos), "ALTO", "Filtros",
          "La tabla inicial no coincide con los funcionarios activos",
          f"tabla={len(app.tree.get_children())} activos={len(activos)}")
    app.mostrar_inactivos_var.set(1)
    app.toggle_inactivos()
    root.update()
    visibles = len(app.tree.get_children())
    check(visibles == len(todos), "ALTO", "Filtros",
          "'Ver inactivos' no muestra los funcionarios inactivos",
          f"esperado={len(todos)} obtenido={visibles}")

    if inactivos:
        try:
            app.mostrar_pagina_principal()
            root.update()
            app.ver_funcionario(inactivos[0].cedula)
            root.update()
            textos = []
            _textos(app.panel_principal, textos)
            check(any("Ficha del Funcionario" in t for t in textos), "ALTO",
                  "Inactivos",
                  "No se puede abrir la ficha de un funcionario inactivo",
                  f"{inactivos[0].cedula} no aparece en la lista al activar "
                  "'Ver inactivos'")
        except Exception as e:
            hallazgo("ALTO", "Inactivos",
                     f"Error al abrir la ficha de un inactivo: {e}",
                     traceback.format_exc())

    app.mostrar_pagina_principal()
    app.mostrar_inactivos = False
    target = activos[0]
    lugar = (target.lugar_presta_servicio or "").strip()
    nombre_lugar = logic.lugar_por_detalle(lugar)
    esperado_lugar = f"{nombre_lugar} — {lugar}" if nombre_lugar != lugar else lugar
    secciones_target = dict(app._secciones_ficha(target))
    check(("Lugar Servicio", esperado_lugar) in secciones_target["Datos Laborales"],
          "ALTO", "Ficha", "La ficha no muestra nombre y direccion de la estacion",
          f"esperado={esperado_lugar!r}")
    app.input_busqueda.delete(0, "end")
    app.input_busqueda.insert(0, target.nombre)
    app.buscar_funcionario()
    root.update()
    check(target.cedula in app.tree.get_children(), "MEDIO", "Busqueda",
          f"Buscar por nombre no encuentra {target.nombre}")
    app.input_busqueda.delete(0, "end")
    app.input_busqueda.insert(0, "zzzz-no-existe")
    app.buscar_funcionario()
    root.update()
    check(len(app.tree.get_children()) == 0, "BAJO", "Busqueda",
          "Una busqueda sin coincidencias dejo filas en la tabla")

    # --- Smoke: ficha y formulario ---
    print("Probando ficha y formulario...")
    muestra = activos[:8] + inactivos[:2]
    fichas_duplicadas = []
    formularios_con_aviso = []
    for f in muestra:
        cap.limpiar()
        try:
            app.mostrar_pagina_principal()
            app.ver_funcionario(f.cedula)
            root.update()
            textos = []
            _textos(app._imprimir_content, textos)
            if any("V-V-" in t for t in textos):
                fichas_duplicadas.append(f.cedula)
        except Exception as e:
            hallazgo("ALTO", "Ficha", f"Error al abrir ficha de {f.cedula}: {e}",
                     traceback.format_exc())

        cap.limpiar()
        try:
            app._cargar_datos_en_formulario(f)
            root.update()
            for tab in app.notebook.tabs():
                app.notebook.select(tab)
                root.update()
            if cap.warnings:
                formularios_con_aviso.append((f.cedula, cap.warnings[:2]))
        except Exception as e:
            hallazgo("ALTO", "Formulario",
                     f"Error al cargar el formulario de {f.cedula}: {e}",
                     traceback.format_exc())

    check(not fichas_duplicadas, "BAJO", "Ficha",
          f"La ficha muestra la cedula duplicada (V-V-...) en {len(fichas_duplicadas)} "
          f"de {len(muestra)} fichas revisadas",
          ", ".join(fichas_duplicadas[:6]))
    check(not formularios_con_aviso, "MEDIO", "Formulario",
          f"{len(formularios_con_aviso)} formularios mostraron advertencias al cargar",
          str(formularios_con_aviso[:3]))

    # --- Defaults y formatos recientes ---
    print("Verificando defaults y formatos...")
    app.mostrar_registrar_usuario()
    root.update()
    check(app.tenencia_tierra.get() == "NO", "MEDIO", "Defaults",
          "La tenencia de la tierra no inicia en NO")
    check(app.organismo_publico.get() == "NO" and app.organismo_privado.get() == "NO",
          "MEDIO", "Defaults", "Los organismos no inician en NO")
    check(not app._estado_entries["serv_especifico"].master.winfo_ismapped(),
          "MEDIO", "Servicios", "'Especifique' deberia estar oculto sin Otros=SI")
    app._serv_vars["serv_otro"].set("SI")
    root.update()
    check(app._estado_entries["serv_especifico"].master.winfo_ismapped(),
          "MEDIO", "Servicios", "'Especifique' no aparecio con Otros=SI")
    app._serv_vars["serv_otro"].set("NO")
    root.update()
    check(all(app._validar_entero_0_5(v) for v in ("0", "5"))
          and not app._validar_entero_0_5("6"), "MEDIO", "Ambientes",
          "El rango de ambientes no es 0-5")
    check(all(app._validar_edad_familiar(v) for v in ("1", "120"))
          and not app._validar_edad_familiar("121"), "MEDIO", "Familiares",
          "La edad familiar no esta limitada a 1-120")
    check(app._formatear_monto("1000") == "1000.00", "BAJO", "Balance",
          "El formateo de montos no usa 2 decimales")
    ninguno_invalido = []
    for f in cargar_todos():
        servicios = {}
        for parte in (f.servicio_vivienda_disponible or "").split(","):
            clave, _, valor = parte.strip().partition(":")
            servicios[clave.strip()] = valor.strip().upper()
        if servicios.get("Ninguno") == "SI" and any(
                servicios.get(clave) == "SI"
                for clave in ("Agua", "Cloaca", "Alumbrado", "Aseo", "Telefono", "Otros")):
            ninguno_invalido.append(f.cedula)
    check(not ninguno_invalido, "MEDIO", "Servicios",
          f"{len(ninguno_invalido)} registros tienen Ninguno=SI con otro servicio SI",
          ", ".join(ninguno_invalido[:6]))

    # --- Balance: totales guardados vs recalculo ---
    print("Verificando balance socioeconomico...")
    for f in cargar_todos():
        total, egreso, disp = logic.calcular_balance(
            f.ingreso_trabajador, f.ingreso_familiar_adicional, f.egresos_mensuales)
        if (abs(_num(f.total_ingreso_familiar) - total) > 0.01
                or abs(_num(f.egreso_grupo_familiar) - egreso) > 0.01
                or abs(_num(f.disponibilidad_economica) - disp) > 0.01):
            hallazgo("MEDIO", "Balance",
                     f"Totales inconsistentes en {f.cedula}",
                     f"guardado=({f.total_ingreso_familiar}, {f.egreso_grupo_familiar}, "
                     f"{f.disponibilidad_economica}) calculado=({total:.2f}, "
                     f"{egreso:.2f}, {disp:.2f})")

    # --- Round-trip ---
    print("Probando round-trip de edicion...")
    cedulas = [f.cedula for f in cargar_todos()]
    if limite_roundtrip > 0:
        cedulas = cedulas[:limite_roundtrip]
    diffs_por_campo = {}
    no_guardados = []
    for pos, cedula in enumerate(cedulas, start=1):
        f = por_cedula(cedula)
        if f is None:
            continue
        antes = snapshot(f)
        cap.limpiar()
        try:
            app._cargar_datos_en_formulario(f)
            root.update()
            app.guardar_funcionario()
            root.update()
        except Exception as e:
            hallazgo("ALTO", "Round-trip", f"Excepcion al guardar {cedula}: {e}",
                     traceback.format_exc())
            continue
        if cap.errors:
            hallazgo("ALTO", "Round-trip", f"Error al guardar {cedula}",
                     f"{cap.errors[:2]}")
            continue
        if cap.warnings:
            no_guardados.append((cedula, cap.warnings[0]))
            continue
        despues = snapshot(por_cedula(cedula))
        for diff in diferencias(antes, despues):
            if diff.startswith("familiar #"):
                campo = "familiares"
            elif diff.startswith("egreso "):
                campo = "egresos"
            else:
                campo = diff.split(":", 1)[0]
            diffs_por_campo.setdefault(campo, []).append((cedula, diff))
        if pos % 10 == 0:
            print(f"  ... {pos}/{len(cedulas)}")

    for campo, items in diffs_por_campo.items():
        ejemplos = "; ".join(f"{ced}: {d}" for ced, d in items[:4])
        hallazgo("ALTO", "Round-trip",
                 f"'{campo}' se pierde o cambia al editar y guardar "
                 f"({len(items)} registros)", ejemplos)
    if no_guardados:
        ejemplos = "; ".join(f"{ced}: {w[0]} - {w[1]}" for ced, w in no_guardados[:5])
        hallazgo("MEDIO", "Round-trip",
                 f"{len(no_guardados)} registros existentes no se pueden guardar "
                 "por datos incompletos o invalidos", ejemplos)

    check(por_cedula("V-1") is not None, "ALTO", "Round-trip",
          "La cedula V-1 no se preservo al editar y guardar")
    check(por_cedula("V-123") is not None, "ALTO", "Round-trip",
          "La cedula V-123 no se preservo al editar y guardar")
    check(por_cedula("V-001") is None and por_cedula("TEST001") is None,
          "ALTO", "Round-trip",
          "Editar TEST001 creo un registro duplicado no canonico")

    # --- Aislamiento entre registros ---
    print("Probando aislamiento entre registros...")
    target = activos[0]
    antes_otros = {f.cedula: snapshot(f) for f in cargar_todos()
                   if f.cedula != target.cedula}
    cap.limpiar()
    app._cargar_datos_en_formulario(por_cedula(target.cedula))
    app.guardar_funcionario()
    root.update()
    for f in cargar_todos():
        if f.cedula == target.cedula:
            continue
        diffs = diferencias(antes_otros[f.cedula], snapshot(f))
        if diffs:
            hallazgo("ALTO", "Aislamiento",
                     f"Editar {target.cedula} altero {f.cedula}", diffs)

    # --- Desactivar / restaurar ---
    print("Probando desactivar y restaurar...")
    objetivo = activos[1] if len(activos) > 1 else activos[0]
    try:
        app.mostrar_pagina_principal()
        cap.limpiar()
        app.desactivar_funcionario(objetivo.cedula)
        root.update()
        check(int(getattr(por_cedula(objetivo.cedula), "activo", 1)) == 0,
              "ALTO", "Desactivar", f"No se desactivo {objetivo.cedula}")
        app.mostrar_pagina_principal()
        app.restaurar_funcionario(objetivo.cedula)
        root.update()
        check(int(getattr(por_cedula(objetivo.cedula), "activo", 1)) == 1,
              "ALTO", "Restaurar", f"No se restauro {objetivo.cedula}")
    except Exception as e:
        hallazgo("ALTO", "Desactivar", f"Excepcion: {e}", traceback.format_exc())

    try:
        f = por_cedula(objetivo.cedula)
        app.ver_funcionario(f.cedula)
        root.update()
        app.desactivar_funcionario(f.cedula, app._imprimir_content)
        root.update()
        check(int(getattr(por_cedula(f.cedula), "activo", 1)) == 0,
              "ALTO", "Desactivar", f"No se desactivo desde la ficha {f.cedula}")
        app.mostrar_pagina_principal()
        app.restaurar_funcionario(f.cedula)
        root.update()
    except Exception as e:
        hallazgo("ALTO", "Desactivar",
                 f"Error al desactivar desde la ficha: {e}", traceback.format_exc())

    # --- Usuarios ---
    print("Probando usuarios...")
    for usuario in logic.USUARIOS_PROTEGIDOS:
        check(logic.eliminar_usuario(usuario) is False, "ALTO", "Usuarios",
              f"Se pudo eliminar la cuenta protegida '{usuario}'")
    check(logic.eliminar_usuario("ADMIN") is False, "ALTO", "Usuarios",
          "La proteccion de cuentas no es insensible a mayusculas")
    for usuario in logic.USUARIOS_PROTEGIDOS:
        try:
            logic.cambiar_password(usuario, "clave123", "otraClave123")
        except ValueError:
            pass
        else:
            hallazgo("ALTO", "Usuarios",
                     f"Se pudo cambiar la clave de la cuenta base '{usuario}'")
    try:
        logic.eliminar_usuario("qa_temporal")
        logic.crear_usuario("qa_temporal", "clave123", "viewer")
        check(any(u["username"] == "qa_temporal" for u in logic.obtener_usuarios()),
              "MEDIO", "Usuarios", "No se pudo crear un usuario temporal")
        check(logic.eliminar_usuario("qa_temporal") is True, "MEDIO", "Usuarios",
              "No se pudo eliminar un usuario temporal")
    except Exception as e:
        hallazgo("MEDIO", "Usuarios", f"Error con usuario temporal: {e}")

    # --- Catalogos ---
    print("Probando catalogos...")
    check(app._contar_uso_catalogo("estado_civil", "Soltero/a") > 0, "MEDIO",
          "Catalogos", "El conteo de uso de un valor en uso dio 0")
    try:
        valor = "QA Temporal"
        logic.eliminar_catalogo("municipio", valor)
        logic.agregar_catalogo("municipio", valor, "")
        check(valor in logic.valores_catalogo("municipio"), "MEDIO", "Catalogos",
              "No se pudo agregar un municipio temporal")
        logic.eliminar_catalogo("municipio", valor)
        check(valor not in logic.valores_catalogo("municipio"), "MEDIO", "Catalogos",
              "No se pudo eliminar el municipio temporal")
    except Exception as e:
        hallazgo("MEDIO", "Catalogos", f"Error con catalogo temporal: {e}")

    # --- Smoke de ventanas ---
    print("Probando ventanas secundarias...")
    for nombre, accion in (
        ("Catalogo", app.abrir_catalogos),
        ("Usuarios", app.gestionar_usuarios),
        ("Auditoria", app.ver_auditoria),
    ):
        try:
            accion()
            root.update()
        except Exception as e:
            hallazgo("ALTO", "Ventanas", f"Error al abrir {nombre}: {e}",
                     traceback.format_exc())
        finally:
            _cerrar_toplevels(root)
            root.update()

    return app


def main():
    parser = argparse.ArgumentParser(description="QA de funcionarios de prueba")
    parser.add_argument("--roundtrip-limit", type=int, default=0,
                        help="limita el round-trip a N registros (0 = todos)")
    args = parser.parse_args()

    if not os.path.exists(ORIGEN):
        print(f"ERROR: no existe {ORIGEN}")
        return 2

    tmpdir = tempfile.mkdtemp(prefix="qa_policia_")
    qa_db = os.path.join(tmpdir, "funcionarios_qa.db")
    shutil.copy2(ORIGEN, qa_db)
    logic.DB_FILE = qa_db
    logic._TABLAS_INICIALIZADAS = False

    import tkinter as tk
    import ui as ui_mod

    cap = Captura()
    cap.instalar(ui_mod)

    root = tk.Tk()
    try:
        ejecutar(root, ui_mod, cap, args.roundtrip_limit)
    except Exception as e:
        hallazgo("ALTO", "QA", f"Fallo general del QA: {e}", traceback.format_exc())
    finally:
        try:
            root.destroy()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)

    print("\n===== INFORME QA =====")
    if not FINDINGS:
        print("Sin hallazgos.")
    for i, f in enumerate(FINDINGS, start=1):
        print(f"{i}. [{f['severidad']}] {f['area']}: {f['mensaje']}")
        if f["detalle"]:
            for linea in str(f["detalle"]).splitlines()[:8]:
                print(f"   {linea}")
    print(f"\nComprobaciones: {CHECKS} | Hallazgos: {len(FINDINGS)}")
    return 1 if FINDINGS else 0


if __name__ == "__main__":
    sys.exit(main())
