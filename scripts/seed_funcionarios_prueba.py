#!/usr/bin/env python3
"""Genera funcionarios de prueba en la base de datos de pruebas.

Solo escribe en `src/data/funcionarios_prueba.db`. Los registros generados usan
un rango de cedulas reservado (V-77000001 en adelante) para poder recrearlos de
forma idempotente sin tocar otros datos.

Uso:
    python3 scripts/seed_funcionarios_prueba.py            # crea/reemplaza 50
    python3 scripts/seed_funcionarios_prueba.py --count 80 # crea/reemplaza 80
    python3 scripts/seed_funcionarios_prueba.py --dry-run  # no escribe nada
    python3 scripts/seed_funcionarios_prueba.py --reset    # borra el rango y sale
"""
import argparse
import os
import random
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")

# Forzar el modo de prueba ANTES de importar logic.
os.environ["DB_MODE"] = "test"
sys.path.insert(0, SRC)

import logic  # noqa: E402

SEED_GLOB = "V-77[0-9][0-9][0-9][0-9][0-9][0-9]"
SEED_CEDULA = "V-77{:06d}"

NOMBRES_M = [
    "Jose", "Luis", "Carlos", "Juan", "Pedro", "Miguel", "Angel", "Rafael",
    "Jesus", "Daniel", "Alejandro", "Francisco", "Manuel", "David", "Javier",
    "Andres", "Fernando", "Ricardo", "Eduardo", "Sergio",
]
NOMBRES_F = [
    "Maria", "Ana", "Carmen", "Rosa", "Laura", "Daniela", "Gabriela",
    "Valentina", "Camila", "Andrea", "Patricia", "Yolanda", "Monica",
    "Adriana", "Sofia", "Isabel", "Mariana", "Paola", "Veronica", "Beatriz",
]
APELLIDOS = [
    "Perez", "Gonzalez", "Rodriguez", "Hernandez", "Garcia", "Martinez",
    "Lopez", "Diaz", "Sanchez", "Ramirez", "Torres", "Flores", "Rivero",
    "Mendoza", "Castillo", "Rojas", "Jimenez", "Vargas", "Munoz", "Silva",
    "Salazar", "Marcano", "Acosta", "Suarez", "Contreras", "Guerra",
]

TIEMPO_OCUPACION = [
    "Menos de 1 año", "De 1 a 3 años", "De 3 a 5 años",
    "De 5 a 10 años", "Más de 10 años",
]
TENENCIA_TIERRA = ["NO", "Propia", "Proceso Pago", "Cedida", "Invadida", "Otra"]
TENENCIA_OTRA = ["Alquilada", "Terreno Familiar"]
NECESIDAD = ["Vivienda", "Construccion", "Sustitucion", "Mejoramiento"]
ORGANISMO_PUBLICO = ["Gobernacion", "INAVI", "Malariologia", "Otra"]
ORGANISMO_PRIVADO = ["Entidad Bancaria", "Empresa Promotora", "Otra"]
PARED = ["Bloque", "Madera", "Zinc", "Bahareque", "Carton"]
TECHO = ["Platabanda", "Asbesto", "Madera", "Zinc", "Otro"]
PISO = ["Cemento", "Ceramica", "Madera", "Vinil", "Tierra", "Otro"]
SERV_COMUNIDAD = [
    "Agua potable", "Red cloacal", "Alumbrado", "Aseo Urbano",
    "Telefono", "Transporte", "Ninguno",
]
AMBIENTES = [
    ("Sala", 0, 2), ("Sala-Comedor", 0, 2), ("Cocina", 0, 2),
    ("Cocina-Comedor", 0, 1), ("Bano", 1, 3), ("Dormitorios", 1, 4),
    ("Lavadero", 0, 1), ("Patio / Terraza", 0, 1), ("Frente / Porche", 0, 1),
    ("Garaje / Estacionamiento", 0, 1), ("Deposito / Almacen", 0, 1),
]
CAT_AMBIENTES = {
    "Sala": "Sala", "Sala-Comedor": "Sala-Comedor", "Cocina": "Cocina",
    "Cocina-Comedor": "Cocina-Comedor", "Bano": "Bano", "Dormitorios": "Dormitorios",
    "Lavadero": "Lavadero", "Patio / Terraza": "Patio / Terraza",
    "Frente / Porche": "Frente / Porche",
    "Garaje / Estacionamiento": "Garaje / Estacionamiento",
    "Deposito / Almacen": "Depósito / Almacén",
}


def _fecha_para_edad(rng, edad):
    hoy = date.today()
    mes = rng.randint(1, 12)
    dia = rng.randint(1, 28)
    anio = hoy.year - edad - (1 if (mes, dia) > (hoy.month, hoy.day) else 0)
    return date(anio, mes, dia).strftime("%d/%m/%Y")


def _monto(rng, bajo=5, alto=400):
    return f"{rng.uniform(bajo, alto):.2f}"


def _seleccion_ordenada(rng, opciones, minimo=1):
    cantidad = rng.randint(minimo, len(opciones))
    elegidas = set(rng.sample(opciones, cantidad))
    return ", ".join(x for x in opciones if x in elegidas)


def _cargar_catalogos():
    return {
        "estado_civil": logic.valores_catalogo("estado_civil"),
        "jerarquia": logic.valores_catalogo("jerarquia"),
        "lugar_servicio": logic.cargar_catalogo("lugar_servicio"),
        "condicion_vivienda": logic.valores_catalogo("condicion_vivienda"),
        "municipio": logic.valores_catalogo("municipio"),
        "parentesco": logic.valores_catalogo("parentesco"),
        "nivel_educacion": logic.valores_catalogo("nivel_educacion"),
        "profesion": logic.valores_catalogo("profesion"),
        "pueblo": logic.cargar_catalogo("pueblo"),
        "operadora": logic.cargar_operadoras(),
    }


def _pueblos_por_municipio(catalogos):
    mapa = {}
    for p in catalogos["pueblo"]:
        mapa.setdefault(p["detalle"], []).append(p["valor"])
    return mapa


def _generar_funcionario(rng, indice, catalogos, pueblos):
    cat = catalogos
    femenino = indice % 2 == 0
    nombre = rng.choice(NOMBRES_F if femenino else NOMBRES_M)
    apellido = rng.choice(APELLIDOS)
    genero = "Femenino" if femenino else "Masculino"

    edad = 17 if indice == 1 else (58 if indice == 2 else rng.randint(20, 58))
    fecha_nacimiento = _fecha_para_edad(rng, edad)

    prefijo = rng.choice([p["prefijo"] for p in cat["operadora"]])
    telefono = f"{rng.randint(0, 9)}{rng.randint(0, 9)}{rng.randint(0, 9)}{rng.randint(0, 9999):04d}"
    peso = f"{rng.uniform(55, 100):.1f}"
    altura = f"{rng.uniform(1.50, 1.95):.2f}"
    estado_civil = rng.choice(cat["estado_civil"])

    municipio_res = rng.choice(cat["municipio"])
    pueblos_res = pueblos.get(municipio_res, [""])
    pueblo_res = rng.choice(pueblos_res)
    residencia = f"Calle {rng.randint(1, 40)}, Casa {rng.randint(1, 250)}, {pueblo_res or municipio_res}"

    jerarquia = rng.choice(cat["jerarquia"])
    lugar = rng.choice(cat["lugar_servicio"])
    lugar_servicio = lugar["detalle"] or lugar["valor"]
    anios = rng.randint(1, 35)
    tiempo_servicio = "1 año" if anios == 1 else f"{anios} años"
    salario = f"{rng.uniform(130, 1200):.2f}"

    tiene_terreno = rng.random() < 0.6
    if tiene_terreno:
        municipio = rng.choice(cat["municipio"])
        pueblo = rng.choice(pueblos.get(municipio, [""]))
        ubicacion_terreno = f"Sector {pueblo or municipio}, {municipio}"
    else:
        municipio = pueblo = ubicacion_terreno = ""

    posee_vivienda = "SI" if rng.random() < 0.55 else "NO"
    condicion = rng.choice(cat["condicion_vivienda"]) if posee_vivienda == "SI" else ""
    necesidad = rng.choice(NECESIDAD)

    if rng.random() < 0.5:
        gestion = "SI"
        organismo_publico = rng.choice(ORGANISMO_PUBLICO + ["NO"])
        organismo_privado = rng.choice(ORGANISMO_PRIVADO + ["NO"])
        if organismo_publico == "NO" and organismo_privado == "NO":
            organismo_publico = "INAVI"
        organismo_publico_otro = ("Instituto de Vivienda" if organismo_publico == "Otra" else "")
        organismo_privado_otro = ("Banco de la Vivienda" if organismo_privado == "Otra" else "")
        fecha_gestion = (date.today() - timedelta(days=rng.randint(30, 1200))).strftime("%d/%m/%Y")
    else:
        gestion = "NO"
        organismo_publico = organismo_privado = "NO"
        organismo_publico_otro = organismo_privado_otro = ""
        fecha_gestion = ""

    tenencia = rng.choice(TENENCIA_TIERRA)
    tenencia_otra = rng.choice(TENENCIA_OTRA) if tenencia == "Otra" else ""
    tiempo_ocupacion = rng.choice(TIEMPO_OCUPACION)

    ambiente = ", ".join(
        f"{CAT_AMBIENTES[clave]}:{rng.randint(minimo, maximo)}"
        for clave, minimo, maximo in AMBIENTES
    )

    otros = rng.random() < 0.25
    servicios_map = {clave: ("SI" if rng.random() < 0.6 else "NO")
                     for clave in ("Agua", "Cloaca", "Alumbrado", "Aseo",
                                   "Telefono", "Ninguno", "Otros")}
    servicios_map["Otros"] = "SI" if otros else "NO"
    if servicios_map["Ninguno"] == "SI":
        for clave in ("Agua", "Cloaca", "Alumbrado", "Aseo", "Telefono", "Otros"):
            servicios_map[clave] = "NO"
    especifico = "Internet / cable" if servicios_map["Otros"] == "SI" else ""
    servicios = ", ".join(f"{k}:{v}" for k, v in servicios_map.items())
    servicios = f"{servicios}, Especifique:{especifico}"

    materiales = (
        f"Pared: {_seleccion_ordenada(rng, PARED)} | "
        f"Techo: {_seleccion_ordenada(rng, TECHO)} | "
        f"Piso: {_seleccion_ordenada(rng, PISO)}"
    )
    servicio_comunidad = _seleccion_ordenada(rng, SERV_COMUNIDAD)

    ingreso_trabajador = f"{float(salario) + rng.uniform(-60, 120):.2f}"
    ingreso_adicional = f"{rng.choice([0, 0, rng.uniform(40, 400)]):.2f}"
    egresos = []
    for rubro in logic.RUBROS_EGRESO:
        monto = 0.0 if rng.random() < 0.2 else rng.uniform(5, 260)
        if indice in (5, 11, 29) and rubro in ("Alquiler", "Alimentación", "Compras a créditos"):
            monto = max(monto, rng.uniform(500, 900))
        observacion = "Gasto recurrente" if monto and rng.random() < 0.15 else ""
        egresos.append({"rubro": rubro, "monto": f"{monto:.2f}", "observacion": observacion})

    total_ingreso, egreso_total, disponibilidad = logic.calcular_balance(
        ingreso_trabajador, ingreso_adicional, egresos)

    f = logic.Funcionario(
        SEED_CEDULA.format(indice), nombre, apellido, fecha_nacimiento, str(edad),
        telefono, peso, altura, estado_civil, residencia,
    )
    f.operadora = prefijo
    f.genero = genero
    f.residencia_municipio = municipio_res
    f.residencia_pueblo = pueblo_res
    f.datos_laborales(jerarquia, lugar_servicio, tiempo_servicio, salario)
    f.plan_vivienda(
        "SI" if tiene_terreno else "NO", ubicacion_terreno, condicion, municipio,
        pueblo, necesidad, organismo_publico, organismo_privado, gestion,
        fecha_gestion, organismo_publico_otro, organismo_privado_otro,
    )
    f.estado_vivienda(
        tenencia, ambiente, tiempo_ocupacion, servicios, materiales,
        servicio_comunidad,
    )
    f.posee_vivienda = posee_vivienda
    f.tenencia_tierra_otra = tenencia_otra
    f.balance_socioeconomico(
        ingreso_trabajador, ingreso_adicional, f"{total_ingreso:.2f}",
        f"{egreso_total:.2f}", f"{disponibilidad:.2f}", egresos,
    )
    f.activo = 0 if indice in (7, 15, 23, 31, 45) else 1

    for _ in range(rng.randint(0, 4)):
        es_femenino = rng.random() < 0.5
        fam_nombre = rng.choice(NOMBRES_F if es_femenino else NOMBRES_M)
        fam_apellido = rng.choice(APELLIDOS)
        fam_edad = "" if rng.random() < 0.2 else str(rng.randint(1, 80))
        fam_ingreso = "" if rng.random() < 0.5 else _monto(rng, 0, 350)
        f.agregar_familiar(logic.Familiar(
            fam_nombre, fam_apellido, rng.choice(cat["parentesco"]), fam_edad,
            "Femenino" if es_femenino else "Masculino",
            rng.choice(cat["estado_civil"]), rng.choice(cat["nivel_educacion"]),
            rng.choice(cat["profesion"]), f"Empresa {rng.randint(1, 50)}",
            fam_ingreso, "Registro de prueba" if rng.random() < 0.2 else "",
        ))

    return f


def _edad_para_fecha(fecha):
    nacimiento = datetime.strptime(fecha, "%d/%m/%Y").date()
    hoy = date.today()
    return hoy.year - nacimiento.year - (
        (hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def _par_municipio_pueblo(catalogos, pueblos, indice):
    municipios = catalogos["municipio"] or [""]
    municipio = municipios[indice % len(municipios)]
    opciones = pueblos.get(municipio) or [""]
    return municipio, opciones[indice % len(opciones)]


def _opcion(catalogos, clave, indice, defecto=""):
    valores = catalogos.get(clave) or []
    return valores[indice % len(valores)] if valores else defecto


def _perfil_legacy(datos, catalogos, pueblos):
    indice = datos["indice"]
    municipio_res, pueblo_res = _par_municipio_pueblo(catalogos, pueblos, indice)
    municipio_ter, pueblo_ter = _par_municipio_pueblo(catalogos, pueblos, indice + 1)
    estado_civil = _opcion(catalogos, "estado_civil", indice)
    jerarquia = _opcion(catalogos, "jerarquia", indice)
    lugares = catalogos["lugar_servicio"] or [{"detalle": "", "valor": ""}]
    lugar = lugares[indice % len(lugares)]
    lugar_servicio = lugar.get("detalle") or lugar.get("valor") or ""
    condicion = _opcion(catalogos, "condicion_vivienda", indice)
    necesidad = NECESIDAD[indice % len(NECESIDAD)]
    operadoras = catalogos["operadora"] or [{"prefijo": "412"}]
    prefijo = operadoras[indice % len(operadoras)]["prefijo"]
    fecha_gestion = (date.today() - timedelta(days=120 + indice * 30)).strftime("%d/%m/%Y")

    ambiente = (
        f"Sala:{1 + indice}, Sala-Comedor:1, Cocina:1, Cocina-Comedor:0, "
        f"Bano:{2 + indice}, Dormitorios:{2 + indice}, Lavadero:1, "
        f"Patio / Terraza:1, Frente / Porche:1, "
        f"Garaje / Estacionamiento:0, Depósito / Almacén:1"
    )
    servicios = (
        "Agua:SI, Cloaca:SI, Alumbrado:SI, Aseo:SI, Telefono:SI, "
        "Ninguno:NO, Otros:NO, Especifique:"
    )
    materiales = "Pared: Bloque, Madera | Techo: Zinc | Piso: Cemento, Ceramica"
    servicio_comunidad = "Agua potable, Red cloacal, Alumbrado"

    montos = [0, 250, 300, 0, 60, 25, 40, 30, 80, 50, 0, 30, 100, 0, 20]
    egresos = []
    for i, rubro in enumerate(logic.RUBROS_EGRESO):
        monto = montos[i % len(montos)] + (indice * 5 if i % 3 == 0 else 0)
        observacion = "Gasto recurrente" if rubro in ("Alquiler", "Alimentación") else ""
        egresos.append({"rubro": rubro, "monto": f"{monto:.2f}",
                        "observacion": observacion})
    total, egreso_total, disponibilidad = logic.calcular_balance(
        datos["salario"], datos["adicional"], egresos)

    f = logic.Funcionario(
        datos["cedula"], datos["nombre"], datos["apellido"],
        datos["fecha_nacimiento"], str(_edad_para_fecha(datos["fecha_nacimiento"])),
        datos["telefono"], datos["peso"], datos["altura"], estado_civil,
        f"Calle {10 + indice}, Casa {20 + indice}, {pueblo_res or municipio_res}",
    )
    f.operadora = prefijo
    f.genero = datos["genero"]
    f.residencia_municipio = municipio_res
    f.residencia_pueblo = pueblo_res
    f.datos_laborales(jerarquia, lugar_servicio, datos["tiempo_servicio"],
                      datos["salario"])
    f.plan_vivienda(
        "SI", f"Sector {pueblo_ter or municipio_ter}, {municipio_ter}", condicion,
        municipio_ter, pueblo_ter, necesidad, datos["organismo_publico"],
        datos["organismo_privado"], "SI", fecha_gestion,
    )
    f.estado_vivienda(
        "Propia", ambiente, "De 5 a 10 años", servicios, materiales,
        servicio_comunidad,
    )
    f.posee_vivienda = "SI"
    f.tenencia_tierra_otra = ""
    f.balance_socioeconomico(
        datos["salario"], datos["adicional"], f"{total:.2f}",
        f"{egreso_total:.2f}", f"{disponibilidad:.2f}", egresos,
    )

    for i, (nombre, edad, genero, ingreso, parentesco) in enumerate(datos["familias"]):
        nivel = _opcion(catalogos, "nivel_educacion", indice + i)
        profesion = _opcion(catalogos, "profesion", indice + i)
        f.agregar_familiar(logic.Familiar(
            nombre, datos["apellido"], parentesco, str(edad), genero,
            _opcion(catalogos, "estado_civil", indice + i), nivel, profesion,
            "Empresa de prueba" if ingreso != "0.00" else "Hogar", ingreso,
            "",
        ))
    return f


def _completar_legacy(catalogos, pueblos):
    perfiles = [
        {
            "cedula": "TEST001", "nombre": "Prueba", "apellido": "Test",
            "genero": "Masculino", "fecha_nacimiento": "15/05/1985",
            "telefono": "1234567", "peso": "75.5", "altura": "1.75",
            "indice": 0, "tiempo_servicio": "10 años", "salario": "850.00",
            "adicional": "150.00", "organismo_publico": "INAVI",
            "organismo_privado": "Entidad Bancaria",
            "familias": [("Ana", 12, "Femenino", "0.00", "Hijo/a"),
                         ("Luis", 40, "Masculino", "200.00", "Cónyuge/pareja")],
        },
        {
            "cedula": "V-123", "nombre": "Juan", "apellido": "Perez",
            "genero": "Masculino", "fecha_nacimiento": "10/08/1990",
            "telefono": "7654321", "peso": "80.0", "altura": "1.80",
            "indice": 1, "tiempo_servicio": "6 años", "salario": "650.00",
            "adicional": "120.00", "organismo_publico": "Gobernacion",
            "organismo_privado": "Empresa Promotora",
            "familias": [("Maria", 35, "Femenino", "180.00", "Cónyuge/pareja")],
        },
    ]
    existentes = {
        f.cedula: f for f in logic.cargar_funcionarios(incluir_inactivos=True)
    }
    resultado = []
    for perfil in perfiles:
        f = _perfil_legacy(perfil, catalogos, pueblos)
        anterior = existentes.get(perfil["cedula"])
        f.activo = getattr(anterior, "activo", 1) if anterior else 1
        resultado.append(f)
    return resultado


def _limpiar_rango(cursor):
    for tabla in ("egresos_mensuales", "familiares", "funcionarios"):
        cursor.execute(f"DELETE FROM {tabla} WHERE "
                       + ("funcionario_cedula" if tabla != "funcionarios" else "cedula")
                       + " GLOB ?", (SEED_GLOB,))


def _conteos(conn):
    cur = conn.cursor()
    total = cur.execute("SELECT COUNT(*) FROM funcionarios").fetchone()[0]
    activos = cur.execute(
        "SELECT COUNT(*) FROM funcionarios WHERE activo = 1").fetchone()[0]
    familias = cur.execute("SELECT COUNT(*) FROM familiares").fetchone()[0]
    egresos = cur.execute("SELECT COUNT(*) FROM egresos_mensuales").fetchone()[0]
    semilla = cur.execute(
        "SELECT COUNT(*) FROM funcionarios WHERE cedula GLOB ?", (SEED_GLOB,)).fetchone()[0]
    return total, activos, familias, egresos, semilla


def main():
    parser = argparse.ArgumentParser(description="Genera funcionarios de prueba")
    parser.add_argument("--count", type=int, default=50,
                        help="cantidad de funcionarios a generar (default: 50)")
    parser.add_argument("--dry-run", action="store_true", help="no escribe en la BD")
    parser.add_argument("--reset", action="store_true",
                        help="borra el rango semilla y sale")
    args = parser.parse_args()

    if os.path.basename(logic.DB_FILE) != "funcionarios_prueba.db":
        print(f"ERROR: la BD destino no es la de pruebas: {logic.DB_FILE}")
        return 1
    if args.count < 1:
        print("ERROR: --count debe ser mayor que 0")
        return 1

    logic._crear_tablas()
    catalogos = _cargar_catalogos()
    pueblos = _pueblos_por_municipio(catalogos)
    rng = random.Random(2026)
    funcionarios = [
        _generar_funcionario(rng, i, catalogos, pueblos)
        for i in range(1, args.count + 1)
    ]

    legacy = _completar_legacy(catalogos, pueblos)

    if args.dry_run:
        print(f"[dry-run] {len(funcionarios)} funcionarios en {logic.DB_FILE}")
        print(f"[dry-run] activos: {sum(f.activo for f in funcionarios)}, "
              f"inactivos: {sum(1 - f.activo for f in funcionarios)}")
        print(f"[dry-run] completar {len(legacy)} registros legacy: "
              + ", ".join(f.cedula for f in legacy))
        return 0

    conn = logic._get_connection()
    try:
        _limpiar_rango(conn.cursor())
        conn.commit()
    finally:
        conn.close()

    if args.reset:
        print("Rango semilla eliminado.")
        return 0

    logic.guardar_funcionarios(funcionarios)
    logic.guardar_funcionarios(legacy)
    logic.registrar_auditoria(
        "seed", "SEED",
        f"{len(funcionarios)} funcionarios de prueba (V-77xxxxxx) "
        f"y {len(legacy)} registros legacy completados")

    conn = logic._get_connection()
    try:
        total, activos, familias, egresos, semilla = _conteos(conn)
    finally:
        conn.close()

    print(f"Listo: {semilla} funcionarios semilla en {logic.DB_FILE}")
    print(f"Total en la BD: {total} funcionarios "
          f"({activos} activos, {total - activos} inactivos)")
    print(f"Familiares: {familias} | Egresos: {egresos}")
    print("Abrir con: DB_MODE=test python3 src/ui.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
