#!/usr/bin/env python3
"""Completa el catalogo de pueblos/sectores segun la lista oficial de Direccion.

Uso:
    python3 scripts/migrar_catalogo_direccion.py --dry-run
    python3 scripts/migrar_catalogo_direccion.py --db test
    python3 scripts/migrar_catalogo_direccion.py --db both
"""
import argparse
import datetime
import os
import shutil
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DATA_DIR = os.path.join(SRC, "data")

sys.path.insert(0, SRC)
import logic  # noqa: E402

DBS = {
    "prod": os.path.join(DATA_DIR, "funcionarios.db"),
    "test": os.path.join(DATA_DIR, "funcionarios_prueba.db"),
}

RENOMBRABLES = {"Los Millanes", "Chacachacare"}
DUPLICADOS = {
    ("Los Millanes", "Gómez"): "Los Millanes (Gómez)",
    ("Los Millanes", "Marcano"): "Los Millanes (Marcano)",
    ("Chacachacare", "Península de Macanao"): "Chacachacare (Macanao)",
    ("Chacachacare", "Tubores"): "Chacachacare (Tubores)",
}


def _pueblo_canonico(valor, municipio):
    if valor in RENOMBRABLES:
        return DUPLICADOS.get((valor, municipio), DUPLICADOS[(valor, "Marcano" if valor == "Los Millanes" else "Península de Macanao")])
    return valor


def _valores_catalogo(conn, tipo):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT valor FROM catalogos WHERE tipo = ? ORDER BY orden, valor",
        (tipo,),
    )
    return [row[0] for row in cursor.fetchall()]


def _planear(conn, ruta):
    actuales = _valores_catalogo(conn, "pueblo")
    canonicos = {valor for valor, _ in logic.PUEBLOS_OFICIALES}
    desconocidos = [valor for valor in actuales if valor not in canonicos and valor not in RENOMBRABLES]
    return {
        "label": ruta,
        "actuales": actuales,
        "canonicos": canonicos,
        "desconocidos": desconocidos,
    }


def _imprimir_plan(plan, dry_run):
    etiqueta = "[dry-run] " if dry_run else ""
    print(f"{etiqueta}{plan['label']}:")
    print(f"  pueblos actuales: {len(plan['actuales'])}")
    print(f"  pueblos destino: {len(plan['canonicos'])}")
    nuevos = sorted(plan["canonicos"] - set(plan["actuales"]))
    if nuevos:
        print(f"  pueblos nuevos: {len(nuevos)}")
        for valor in nuevos:
            print(f"    + {valor}")
    viejos = sorted(set(plan["actuales"]) - plan["canonicos"])
    if viejos:
        print("  valores renombrados: " + ", ".join(viejos))


def _actualizar_funcionarios(conn):
    cursor = conn.cursor()
    pares = (
        ("pueblo", "municipio"),
        ("residencia_pueblo", "residencia_municipio"),
    )
    for columna, columna_municipio in pares:
        cursor.execute(
            f"SELECT DISTINCT {columna}, {columna_municipio} FROM funcionarios "
            f"WHERE {columna} IN ('Los Millanes', 'Chacachacare')"
        )
        for valor, municipio in cursor.fetchall():
            nuevo = _pueblo_canonico(valor, municipio)
            if nuevo != valor:
                cursor.execute(
                    f"UPDATE funcionarios SET {columna} = ? "
                    f"WHERE {columna} = ? AND {columna_municipio} = ?",
                    (nuevo, valor, municipio),
                )
        cursor.execute(
            f"UPDATE funcionarios SET {columna_municipio} = ? "
            f"WHERE {columna} = 'Las Guevaras' AND {columna_municipio} != ?",
            ("Antonio Díaz", "Antonio Díaz"),
        )


def _aplicar(conn):
    cursor = conn.cursor()
    _actualizar_funcionarios(conn)
    cursor.execute("DELETE FROM catalogos WHERE tipo IN ('municipio', 'pueblo')")
    cursor.executemany(
        "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
        [("municipio", valor, "", i)
         for i, valor in enumerate(logic.MUNICIPIOS_OFICIALES, start=1)]
        + [("pueblo", valor, detalle, i)
           for i, (valor, detalle) in enumerate(logic.PUEBLOS_OFICIALES, start=1)],
    )
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='auditoria'")
    if cursor.fetchone():
        cursor.execute(
            "INSERT INTO auditoria (usuario, accion, detalle) VALUES (?, ?, ?)",
            ("migration", "MIGRACION", "Catalogo de pueblos/sectores de Direccion actualizado"),
        )


def main():
    parser = argparse.ArgumentParser(description="Migra el catalogo de Direccion")
    parser.add_argument("--db", choices=("prod", "test", "both"), default="both")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    nombres = ("prod", "test") if args.db == "both" else (args.db,)
    conexiones = {}
    planes = []
    try:
        for nombre in nombres:
            ruta = DBS[nombre]
            if not os.path.exists(ruta):
                print(f"ERROR: no existe {ruta}")
                return 2
            conn = sqlite3.connect(ruta)
            conexiones[nombre] = conn
            try:
                plan = _planear(conn, ruta)
            except sqlite3.OperationalError as e:
                print(f"ERROR en {ruta}: {e}")
                return 2
            planes.append(plan)
            _imprimir_plan(plan, args.dry_run)

        desconocidos = [v for plan in planes for v in plan["desconocidos"]]
        if desconocidos:
            print("ERROR: hay valores de catalogo sin mapeo; no se escribio nada.")
            for valor in sorted(set(desconocidos)):
                print(f"  - {valor}")
            return 2
        if args.dry_run:
            return 0

        for nombre in nombres:
            ruta = DBS[nombre]
            respaldo = ruta + ".bak-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copy2(ruta, respaldo)
            conn = conexiones[nombre]
            try:
                conn.execute("BEGIN")
                _aplicar(conn)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            print(f"Migrado {ruta}\n  respaldo: {respaldo}")
        return 0
    finally:
        for conn in conexiones.values():
            conn.close()


if __name__ == "__main__":
    sys.exit(main())
