import importlib.util
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic  # noqa: E402

SCRIPT = ROOT / "scripts" / "migrar_catalogo_profesiones_oficios.py"


def cargar_script():
    spec = importlib.util.spec_from_file_location("migrar_profesiones", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def verificar_semilla():
    original = logic.DB_FILE
    with tempfile.TemporaryDirectory(prefix="test_profesiones_semilla_") as tmp:
        logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
        logic._TABLAS_INICIALIZADAS = False
        try:
            filas = logic.cargar_catalogo("profesion")
            esperado = [(v, c) for v, c in logic.PROFESIONES_OFICIOS_OFICIALES]
            obtenido = [(r["valor"], r["detalle"]) for r in filas]
            assert obtenido == esperado, (len(obtenido), len(esperado))
            assert len(esperado) == 68
            assert dict(esperado)["Otra"] == "General"
            viejos = {
                "Medicina / Salud", "Ingeniería", "Derecho",
                "Administración / Contaduría", "Educación",
                "Arquitectura / Urbanismo",
                "Ciencias Básicas (Biología, Física, Química, etc.)",
                "Humanidades / Letras / Artes",
                "Ciencias Sociales (Sociología, Psicología, Trabajo Social, etc.)",
                "Agronomía / Zootecnia",
            }
            assert not viejos.intersection(r["valor"] for r in filas)
        finally:
            logic.DB_FILE = original
            logic._TABLAS_INICIALIZADAS = False


def verificar_migracion():
    modulo = cargar_script()
    with tempfile.TemporaryDirectory(prefix="test_profesiones_migracion_") as tmp:
        ruta = os.path.join(tmp, "db.sqlite")
        conn = sqlite3.connect(ruta)
        try:
            conn.executescript("""
                CREATE TABLE catalogos (
                    tipo TEXT, valor TEXT, detalle TEXT, orden INTEGER
                );
                CREATE TABLE familiares (profesion_oficio TEXT);
                CREATE TABLE auditoria (usuario TEXT, accion TEXT, detalle TEXT);
            """)
            conn.executemany(
                "INSERT INTO catalogos (tipo, valor, detalle, orden) "
                "VALUES ('profesion', ?, '', ?)",
                [(valor, i) for i, valor in enumerate(modulo.LEGACY, start=1)],
            )
            conn.executemany(
                "INSERT INTO familiares (profesion_oficio) VALUES (?)",
                [(valor,) for valor in modulo.LEGACY] + [("Otra",), ("",)],
            )
            modulo._aplicar(conn)
            conn.commit()

            catalogo = conn.execute(
                "SELECT valor, detalle, orden FROM catalogos "
                "WHERE tipo = 'profesion' ORDER BY orden"
            ).fetchall()
            esperado = [(v, c, i) for i, (v, c)
                        in enumerate(logic.PROFESIONES_OFICIOS_OFICIALES, start=1)]
            assert catalogo == esperado
            usados = conn.execute(
                "SELECT DISTINCT profesion_oficio FROM familiares "
                "WHERE TRIM(COALESCE(profesion_oficio, '')) != ''"
            ).fetchall()
            assert usados == [("Otra",)], usados
            assert conn.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 1

            modulo._aplicar(conn)
            conn.commit()
            assert conn.execute(
                "SELECT COUNT(*) FROM catalogos WHERE tipo = 'profesion'"
            ).fetchone()[0] == 68
            assert conn.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 2
        finally:
            conn.close()


def main():
    verificar_semilla()
    verificar_migracion()
    print("catálogo de profesiones y oficios OK")


if __name__ == "__main__":
    main()
