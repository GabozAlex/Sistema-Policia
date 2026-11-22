#!/usr/bin/env python3
"""Actualiza el catalogo de profesiones/oficios segun la lista oficial.

Uso:
    python3 scripts/migrar_catalogo_profesiones_oficios.py --dry-run
    python3 scripts/migrar_catalogo_profesiones_oficios.py --db test
    python3 scripts/migrar_catalogo_profesiones_oficios.py --db both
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

LEGACY = (
    "Medicina / Salud",
    "Ingeniería",
    "Derecho",
    "Administración / Contaduría",
    "Educación",
    "Arquitectura / Urbanismo",
    "Ciencias Básicas (Biología, Física, Química, etc.)",
    "Humanidades / Letras / Artes",
    "Ciencias Sociales (Sociología, Psicología, Trabajo Social, etc.)",
    "Agronomía / Zootecnia",
)


def _valores_catalogo(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT valor FROM catalogos WHERE tipo = 'profesion' ORDER BY orden, valor"
    )
    return [row[0] for row in cursor.fetchall()]


def _valores_registro(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT profesion_oficio FROM familiares "
        "WHERE profesion_oficio IS NOT NULL AND TRIM(profesion_oficio) != ''"
    )
    return [row[0] for row in cursor.fetchall()]


def _planear(conn, ruta, canonicos):
    actuales = _valores_catalogo(conn)
    registros = _valores_registro(conn)
    permitidos = canonicos | set(LEGACY)
    desconocidos = [v for v in actuales + registros if v not in permitidos]
    return {
        "label": ruta,
        "actuales": actuales,
        "canonicos": canonicos,
        "registros": registros,
        "desconocidos": desconocidos,
        "a_migrar": [v for v in registros if v in LEGACY],
    }


def _imprimir_plan(plan, dry_run):
    etiqueta = "[dry-run] " if dry_run else ""
    print(f"{etiqueta}{plan['label']}:")
    print(f"  profesiones actuales: {len(plan['actuales'])}")
    print(f"  profesiones destino: {len(plan['canonicos'])}")
    print(f"  registros a migrar a 'Otra': {len(plan['a_migrar'])}")
    if plan["a_migrar"]:
        print("    " + ", ".join(sorted(plan["a_migrar"])))


def _aplicar(conn):
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE familiares SET profesion_oficio = 'Otra' WHERE profesion_oficio IN "
        f"({', '.join('?' for _ in LEGACY)})",
        LEGACY,
    )
    cursor.execute("DELETE FROM catalogos WHERE tipo = 'profesion'")
    cursor.executemany(
        "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
        [("profesion", valor, categoria, i)
         for i, (valor, categoria) in enumerate(logic.PROFESIONES_OFICIOS_OFICIALES, start=1)],
    )
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='auditoria'")
    if cursor.fetchone():
        cursor.execute(
            "INSERT INTO auditoria (usuario, accion, detalle) VALUES (?, ?, ?)",
            ("migration", "MIGRACION", "Catalogo de profesiones y oficios actualizado"),
        )


def main():
    parser = argparse.ArgumentParser(
        description="Migra el catalogo de profesiones y oficios"
    )
    parser.add_argument("--db", choices=("prod", "test", "both"), default="both")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    nombres = ("prod", "test") if args.db == "both" else (args.db,)
    canonicos = {valor for valor, _ in logic.PROFESIONES_OFICIOS_OFICIALES}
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
                plan = _planear(conn, ruta, canonicos)
            except sqlite3.OperationalError as e:
                print(f"ERROR en {ruta}: {e}")
                return 2
            planes.append(plan)
            _imprimir_plan(plan, args.dry_run)

        desconocidos = [v for plan in planes for v in plan["desconocidos"]]
        if desconocidos:
            print("ERROR: hay valores sin mapeo; no se escribio nada.")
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
