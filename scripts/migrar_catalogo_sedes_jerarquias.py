#!/usr/bin/env python3
"""Migra sedes y jerarquias a la estructura oficial.

Uso:
    python3 scripts/migrar_catalogo_sedes_jerarquias.py --dry-run
    python3 scripts/migrar_catalogo_sedes_jerarquias.py --db test
    python3 scripts/migrar_catalogo_sedes_jerarquias.py --db both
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


def _mapas():
    jerarquias = {valor: valor for valor in logic.JERARQUIAS_OFICIALES}
    jerarquias.update(logic.JERARQUIA_MAPEO)
    lugares = {detalle: detalle for _, detalle in logic.ESTACIONES_OFICIALES}
    lugares.update({valor: detalle for valor, detalle in logic.ESTACIONES_OFICIALES})
    lugares.update(logic.LUGAR_SERVICIO_MAPEO)
    return jerarquias, lugares


def _valores_usados(conn, columna):
    cursor = conn.cursor()
    cursor.execute(
        f"SELECT DISTINCT {columna} FROM funcionarios "
        f"WHERE {columna} IS NOT NULL AND TRIM({columna}) != ''"
    )
    return [row[0] for row in cursor.fetchall()]


def _valores_catalogo(conn, tipo):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT valor FROM catalogos WHERE tipo = ? ORDER BY orden, valor",
        (tipo,),
    )
    return [row[0] for row in cursor.fetchall()]


def _planear(conn, label, jerarquias, lugares):
    usados_jerarquia = _valores_usados(conn, "jerarquia")
    usados_lugar = _valores_usados(conn, "lugar_presta_servicio")
    desconocidos = [valor for valor in usados_jerarquia if valor not in jerarquias]
    desconocidos += [valor for valor in usados_lugar if valor not in lugares]
    actuales_jerarquia = _valores_catalogo(conn, "jerarquia")
    actuales_lugar = _valores_catalogo(conn, "lugar_servicio")
    canonicos_jerarquia = set(logic.JERARQUIAS_OFICIALES)
    canonicos_lugar = {valor for valor, _ in logic.ESTACIONES_OFICIALES}
    extras_jerarquia = [v for v in actuales_jerarquia if v not in canonicos_jerarquia]
    extras_lugar = [v for v in actuales_lugar if v not in canonicos_lugar]
    return {
        "label": label,
        "jerarquias_usadas": usados_jerarquia,
        "lugares_usados": usados_lugar,
        "desconocidos": desconocidos,
        "extras_jerarquia": extras_jerarquia,
        "extras_lugar": extras_lugar,
    }


def _imprimir_plan(plan, dry_run):
    etiqueta = "[dry-run] " if dry_run else ""
    print(f"{etiqueta}{plan['label']}:")
    print(f"  jerarquias usadas: {len(plan['jerarquias_usadas'])}")
    print(f"  lugares usados: {len(plan['lugares_usados'])}")
    print(f"  catalogos a reemplazar: jerarquia={len(plan['extras_jerarquia'])} "
          f"lugar_servicio={len(plan['extras_lugar'])} entradas no canonicas")
    if plan["extras_jerarquia"]:
        print("    jerarquias retiradas: " + ", ".join(plan["extras_jerarquia"]))
    if plan["extras_lugar"]:
        print("    lugares retirados: " + ", ".join(plan["extras_lugar"]))


def _aplicar(conn, plan, jerarquias, lugares):
    cursor = conn.cursor()
    for valor in plan["jerarquias_usadas"]:
        nuevo = jerarquias[valor]
        if nuevo != valor:
            cursor.execute(
                "UPDATE funcionarios SET jerarquia = ? WHERE jerarquia = ?",
                (nuevo, valor),
            )
    for valor in plan["lugares_usados"]:
        nuevo = lugares[valor]
        if nuevo != valor:
            cursor.execute(
                "UPDATE funcionarios SET lugar_presta_servicio = ? "
                "WHERE lugar_presta_servicio = ?",
                (nuevo, valor),
            )
    cursor.execute("DELETE FROM catalogos WHERE tipo = 'jerarquia'")
    cursor.executemany(
        "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
        [("jerarquia", valor, "", orden)
         for orden, valor in enumerate(logic.JERARQUIAS_OFICIALES, start=1)],
    )
    cursor.execute("DELETE FROM catalogos WHERE tipo = 'lugar_servicio'")
    cursor.executemany(
        "INSERT INTO catalogos (tipo, valor, detalle, orden) VALUES (?, ?, ?, ?)",
        [("lugar_servicio", valor, detalle, orden)
         for orden, (valor, detalle) in enumerate(logic.ESTACIONES_OFICIALES, start=1)],
    )
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='auditoria'")
    if cursor.fetchone():
        cursor.execute(
            "INSERT INTO auditoria (usuario, accion, detalle) VALUES (?, ?, ?)",
            ("migration", "MIGRACION", "Catalogos de sedes y jerarquias actualizados"),
        )


def main():
    parser = argparse.ArgumentParser(description="Migra sedes y jerarquias")
    parser.add_argument("--db", choices=("prod", "test", "both"), default="both")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    nombres = ("prod", "test") if args.db == "both" else (args.db,)
    jerarquias, lugares = _mapas()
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
                plan = _planear(conn, ruta, jerarquias, lugares)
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

        for nombre, plan in zip(nombres, planes):
            ruta = DBS[nombre]
            respaldo = ruta + ".bak-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copy2(ruta, respaldo)
            conn = conexiones[nombre]
            try:
                conn.execute("BEGIN")
                _aplicar(conn, plan, jerarquias, lugares)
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
