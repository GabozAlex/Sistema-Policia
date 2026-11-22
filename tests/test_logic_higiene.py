import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic


def crear(cedula, nombre, activo):
    f = logic.Funcionario(
        cedula, nombre, "Prueba", "15/05/1985", "41", "1234567",
        "75.5", "175", "Soltero/a", "Calle 1, Casa 2, Centro",
    )
    f.activo = activo
    return f


def espera_valor_error(fragmento, funcion, *args, **kwargs):
    try:
        funcion(*args, **kwargs)
    except ValueError as exc:
        assert fragmento in str(exc), str(exc)
        return
    raise AssertionError(f"Se esperaba ValueError con '{fragmento}'")


def main():
    for valor, esperado in (
        ("", 0.0), ("0", 0.0), ("1500", 1500.0), ("1500,50", 1500.5),
        ("1500.50", 1500.5), ("1.234,56", 1234.56), ("1,234.56", 1234.56),
        ("-873.22", -873.22), ("-1.234,56", -1234.56),
        ("nan", 0.0), ("inf", 0.0), ("abc", 0.0), ("1,000.50", 1000.5),
    ):
        assert logic._parse_monto(valor) == esperado, (valor, logic._parse_monto(valor))
    print("parseo de montos estricto OK")

    tmp = tempfile.mkdtemp(prefix="test_higiene_")
    original = logic.DB_FILE
    try:
        logic.DB_FILE = os.path.join(tmp, "auditoria_nueva.db")
        logic._TABLAS_INICIALIZADAS = False
        logic.registrar_auditoria("tester", "PRUEBA", "sin tablas")
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            filas = conn.execute("SELECT usuario, accion FROM auditoria").fetchall()
        finally:
            conn.close()
        assert filas == [("tester", "PRUEBA")], filas
        print("registrar_auditoria inicializa tablas OK")

        logic.DB_FILE = os.path.join(tmp, "catalogos_nueva.db")
        logic._TABLAS_INICIALIZADAS = False
        assert logic.detalle_de_lugar("La Asunción") == "La Asunción"
        assert logic.lugar_por_detalle("La Asunción") == "La Asunción"
        logic.agregar_catalogo("profesion", "ZZPruebaInicializa")
        logic.eliminar_catalogo("profesion", "ZZPruebaInicializa")
        assert isinstance(logic.operadora_de_telefono("09991234567"), str)
        logic.agregar_operadora("999", "ZZPrueba")
        logic.eliminar_operadora("999")
        print("funciones publicas inicializan esquema OK")

        ruta_legacy = os.path.join(tmp, "usuarios_legacy.db")
        conn = sqlite3.connect(ruta_legacy)
        conn.execute(
            "CREATE TABLE usuarios (username TEXT PRIMARY KEY, password TEXT, "
            "rol TEXT CHECK(rol IN ('admin', 'viewer')), extra TEXT)"
        )
        conn.execute(
            "INSERT INTO usuarios (username, password, rol, extra) VALUES (?, ?, ?, ?)",
            ("legacy", "clave", "viewer", "valor"),
        )
        conn.commit()
        conn.close()
        logic.DB_FILE = ruta_legacy
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(ruta_legacy)
        columnas = [fila[1] for fila in conn.execute("PRAGMA table_info(usuarios)")]
        fila = conn.execute(
            "SELECT password, rol FROM usuarios WHERE username = 'legacy'"
        ).fetchone()
        conn.close()
        assert columnas == ["username", "password", "rol"], columnas
        assert fila and logic._es_password_hash(fila[0]) and fila[1] == "viewer"
        print("migracion de usuarios legacy por columnas explicitas OK")

        conn = sqlite3.connect(ruta_legacy)
        conn.execute(
            "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
            ("debil", logic._hash_password("clave123", iteraciones=1000), "viewer"),
        )
        conn.execute(
            "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
            ("excesivo", "pbkdf2_sha256$2000000$" + "00" * 16 + "$" + "0" * 64, "viewer"),
        )
        conn.commit()
        conn.close()
        assert logic.verificar_login("debil", "clave123") is not None
        assert logic.verificar_login("excesivo", "clave123") is None
        conn = sqlite3.connect(ruta_legacy)
        stored = conn.execute(
            "SELECT password FROM usuarios WHERE username = 'debil'"
        ).fetchone()[0]
        conn.close()
        partes = logic._partes_hash(stored)
        assert partes and partes[0] == logic._PASSWORD_ITERACIONES, partes
        print("rehash de claves debiles y tope de iteraciones OK")

        ruta_existente = os.path.join(tmp, "base_existente.db")
        conn = sqlite3.connect(ruta_existente)
        conn.execute("CREATE TABLE funcionarios (cedula TEXT PRIMARY KEY)")
        conn.execute("CREATE TABLE catalogos (tipo TEXT, valor TEXT, activo INTEGER DEFAULT 1)")
        conn.execute("CREATE TABLE usuarios (username TEXT, password TEXT, rol TEXT)")
        conn.commit()
        conn.close()
        logic.DB_FILE = ruta_existente
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(ruta_existente)
        catalogos = conn.execute("SELECT COUNT(*) FROM catalogos").fetchone()[0]
        usuarios = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        conn.close()
        assert catalogos == 0 and usuarios == 0, (catalogos, usuarios)
        print("seed de catalogos y usuarios solo en base nueva OK")

        os.remove(ruta_existente)
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        logic.guardar_funcionarios([crear("V-88800001", "ForeignKey", 1)])
        conn = logic._get_connection()
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        conn.close()
        conn = sqlite3.connect(ruta_existente)
        conn.execute(
            "INSERT INTO familiares (funcionario_cedula, nombre) VALUES (?, ?)",
            ("V-88800001", "Hijo"),
        )
        conn.execute(
            "INSERT INTO egresos_mensuales (funcionario_cedula, rubro, monto) VALUES (?, ?, ?)",
            ("V-88800001", "Luz", "10"),
        )
        conn.execute(
            "INSERT INTO familiares (funcionario_cedula, nombre) VALUES (?, ?)",
            ("V-HUERFANO", "Huerfano"),
        )
        conn.commit()
        conn.close()
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(ruta_existente)
        huerfanos = conn.execute(
            "SELECT COUNT(*) FROM familiares WHERE funcionario_cedula = 'V-HUERFANO'"
        ).fetchone()[0]
        conn.close()
        assert huerfanos == 0, huerfanos
        conn = logic._get_connection()
        conn.execute("DELETE FROM funcionarios WHERE cedula = 'V-88800001'")
        conn.commit()
        children = conn.execute(
            "SELECT (SELECT COUNT(*) FROM familiares WHERE funcionario_cedula = 'V-88800001'), "
            "(SELECT COUNT(*) FROM egresos_mensuales WHERE funcionario_cedula = 'V-88800001')"
        ).fetchone()
        conn.close()
        assert tuple(children) == (0, 0), tuple(children)
        try:
            logic.guardar_egresos("V-INEXISTENTE", [])
        except ValueError:
            pass
        else:
            raise AssertionError("No se validó la cédula inexistente")
        print("FK activas, cascada y validacion de cedula OK")

        logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
        logic._TABLAS_INICIALIZADAS = False
        assert logic.cargar_catalogo("municipio")
        assert logic.cargar_operadoras()

        logic.guardar_funcionarios([
            crear("V-99200001", "ActivoNulo", None),
            crear("V-99200002", "ActivoUno", 1),
        ])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            conn.execute(
                "UPDATE funcionarios SET activo = NULL WHERE cedula = ?",
                ("V-99200002",),
            )
            conn.commit()
        finally:
            conn.close()

        logic._TABLAS_INICIALIZADAS = False
        activos = {f.cedula: f.activo for f in logic.cargar_funcionarios()}
        assert activos == {"V-99200001": 1, "V-99200002": 1}, activos

        conn = sqlite3.connect(logic.DB_FILE)
        try:
            nulos = conn.execute(
                "SELECT COUNT(*) FROM funcionarios WHERE activo IS NULL"
            ).fetchone()[0]
            assert nulos == 0
        finally:
            conn.close()

        original_egresos = logic._guardar_egresos_cursor

        def fallar(cursor, cedula, egresos):
            raise RuntimeError("fallo forzado")

        logic._guardar_egresos_cursor = fallar
        try:
            primero = crear("V-99200010", "RollbackUno", 1)
            segundo = crear("V-99200011", "RollbackDos", 1)
            segundo.egresos_mensuales = [{"rubro": "Alimentos", "monto": "10", "observacion": ""}]
            try:
                logic.guardar_funcionarios([primero, segundo])
            except RuntimeError:
                pass
            else:
                raise AssertionError("No se propagó el error forzado")
        finally:
            logic._guardar_egresos_cursor = original_egresos

        conn = sqlite3.connect(logic.DB_FILE)
        try:
            cuentas = conn.execute(
                "SELECT COUNT(*) FROM funcionarios WHERE cedula LIKE 'V-9920001%'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert cuentas == 0, cuentas
        print("rollback de guardar_funcionarios OK")

        original_auditoria = logic._registrar_auditoria_cursor

        def auditar_y_fallar(cursor, usuario, accion, detalle):
            original_auditoria(cursor, usuario, accion, detalle)
            raise RuntimeError("fallo de auditoria")

        logic._registrar_auditoria_cursor = auditar_y_fallar
        try:
            try:
                logic.guardar_funcionarios(
                    [crear("V-99200020", "AuditoriaRollback", 1)],
                    usuario="tester", accion="CREAR", detalle="AuditoriaRollback",
                )
            except RuntimeError:
                pass
            else:
                raise AssertionError("No se propagó el error de auditoria")
        finally:
            logic._registrar_auditoria_cursor = original_auditoria
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            cuentas = conn.execute(
                "SELECT COUNT(*) FROM funcionarios WHERE cedula = 'V-99200020'"
            ).fetchone()[0]
            auditorias = conn.execute(
                "SELECT COUNT(*) FROM auditoria WHERE detalle = 'AuditoriaRollback'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert cuentas == 0 and auditorias == 0, (cuentas, auditorias)
        print("auditoria dentro de la transaccion OK")

        cerrado = []

        class ConexionQueFalla:
            def cursor(self):
                raise RuntimeError("fallo de conexion")

            def close(self):
                cerrado.append(True)

        original_get_connection = logic._get_connection
        logic._get_connection = lambda: ConexionQueFalla()
        logic._TABLAS_INICIALIZADAS = True
        try:
            try:
                logic.obtener_usuarios()
            except RuntimeError:
                pass
            else:
                raise AssertionError("No se propagó el error de conexion")
        finally:
            logic._get_connection = original_get_connection
            logic._TABLAS_INICIALIZADAS = False
        assert cerrado == [True], cerrado
        print("cierre de conexiones en errores OK")
        print("higiene SQLite y activo nulo OK")

        conn = sqlite3.connect(logic.DB_FILE)
        try:
            conn.execute(
                "UPDATE funcionarios SET nombre = ? WHERE cedula = ?",
                ("Externo", "V-99200002"),
            )
            conn.commit()
        finally:
            conn.close()
        uno = logic.cargar_funcionarios(cedula="V-99200001")[0]
        uno.nombre = "SoloUno"
        logic.guardar_funcionarios([uno])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            nombres = dict(conn.execute(
                "SELECT cedula, nombre FROM funcionarios WHERE cedula LIKE 'V-992%'"
            ).fetchall())
        finally:
            conn.close()
        assert nombres["V-99200001"] == "SoloUno", nombres
        assert nombres["V-99200002"] == "Externo", nombres
        print("guardado de solo registro editado OK")

        canonico = logic.cargar_funcionarios(cedula="V-99200002")[0]
        canonico.cedula = "V-099200002"
        canonico.nombre = "Canonical"
        canonico.grupo_familiar = []
        canonico.egresos_mensuales = [{
            "rubro": "Luz", "monto": "10", "observacion": "",
        }]
        logic.guardar_funcionarios([canonico])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            filas = conn.execute(
                "SELECT cedula, nombre FROM funcionarios WHERE cedula LIKE 'V-992%'"
            ).fetchall()
            egresos = conn.execute(
                "SELECT COUNT(*) FROM egresos_mensuales WHERE funcionario_cedula = 'V-99200002'"
            ).fetchone()[0]
            familiares = conn.execute(
                "SELECT COUNT(*) FROM familiares WHERE funcionario_cedula = 'V-99200002'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert len(filas) == 2 and ("V-99200002", "Canonical") in filas, filas
        assert egresos == 1 and familiares == 0, (egresos, familiares)
        print("cedula canonica unica e hijos coherentes OK")

        logic.DB_FILE = os.path.join(tmp, "alturas_legacy.db")
        logic._TABLAS_INICIALIZADAS = False
        logic.guardar_funcionarios([crear("V-61000001", "Altura", 1)])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            conn.execute("UPDATE funcionarios SET altura = '1.75' WHERE cedula = 'V-61000001'")
            conn.commit()
        finally:
            conn.close()
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            altura = conn.execute(
                "SELECT altura FROM funcionarios WHERE cedula = 'V-61000001'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert altura == "175", altura
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            altura = conn.execute(
                "SELECT altura FROM funcionarios WHERE cedula = 'V-61000001'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert altura == "175", altura
        print("migracion de altura a centimetros OK")

        logic.DB_FILE = os.path.join(tmp, "hijos_incompletos.db")
        logic._TABLAS_INICIALIZADAS = False
        completo = crear("V-99200003", "Original", 1)
        completo.agregar_familiar(logic.Familiar(
            "Ana", "Prueba", "Hijo/a", "12", "Femenino", "Soltero/a",
            "Primaria", "Estudiante", "Hogar", "0.00", "Sin observaciones",
        ))
        completo.egresos_mensuales = [{
            "rubro": "Alimentos", "monto": "100", "observacion": "",
        }]
        logic.guardar_funcionarios([completo])
        incompleto = crear("V-99200003", "Actualizado", 1)
        logic.guardar_funcionarios([incompleto])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            nombre = conn.execute(
                "SELECT nombre FROM funcionarios WHERE cedula = 'V-99200003'"
            ).fetchone()[0]
            cantidad_familiares = conn.execute(
                "SELECT COUNT(*) FROM familiares WHERE funcionario_cedula = 'V-99200003'"
            ).fetchone()[0]
            cantidad_egresos = conn.execute(
                "SELECT COUNT(*) FROM egresos_mensuales WHERE funcionario_cedula = 'V-99200003'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert nombre == "Actualizado", nombre
        assert cantidad_familiares == 1, cantidad_familiares
        assert cantidad_egresos == 1, cantidad_egresos
        print("guardado incompleto conserva hijos OK")

        logic.DB_FILE = os.path.join(tmp, "cambio_cedula.db")
        logic._TABLAS_INICIALIZADAS = False
        inicial = crear("V-99200004", "Inicial", 1)
        inicial.agregar_familiar(logic.Familiar(
            "Luis", "Prueba", "Hijo/a", "10", "Masculino", "Soltero/a",
            "Primaria", "Estudiante", "Hogar", "0.00", "Sin observaciones",
        ))
        inicial.egresos_mensuales = [{
            "rubro": "Alimentos", "monto": "50", "observacion": "",
        }]
        logic.guardar_funcionarios([inicial])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute(
                "UPDATE funcionarios SET cedula = '99200004' WHERE cedula = 'V-99200004'"
            )
            conn.execute(
                "UPDATE familiares SET funcionario_cedula = '99200004' "
                "WHERE funcionario_cedula = 'V-99200004'"
            )
            conn.execute(
                "UPDATE egresos_mensuales SET funcionario_cedula = '99200004' "
                "WHERE funcionario_cedula = 'V-99200004'"
            )
            conn.commit()
        finally:
            conn.close()
        logic.guardar_funcionarios([crear("V-99200004", "Renombrado", 1)])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            cantidad_familiares = conn.execute(
                "SELECT COUNT(*) FROM familiares WHERE funcionario_cedula = 'V-99200004'"
            ).fetchone()[0]
            cantidad_egresos = conn.execute(
                "SELECT COUNT(*) FROM egresos_mensuales WHERE funcionario_cedula = 'V-99200004'"
            ).fetchone()[0]
            anteriores = conn.execute(
                "SELECT COUNT(*) FROM funcionarios WHERE cedula = '99200004'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert cantidad_familiares == 1, cantidad_familiares
        assert cantidad_egresos == 1, cantidad_egresos
        assert anteriores == 0, anteriores
        print("cambio de cedula conserva hijos OK")

        logic.DB_FILE = os.path.join(tmp, "totales.db")
        logic._TABLAS_INICIALIZADAS = False
        con_totales = crear("V-99200006", "Totales", 1)
        con_totales.ingreso_trabajador = "1000"
        con_totales.ingreso_familiar_adicional = "0"
        con_totales.egresos_mensuales = [{
            "rubro": "Alimentos", "monto": "250", "observacion": "",
        }]
        logic.guardar_funcionarios([con_totales])
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            totales = conn.execute(
                "SELECT total_ingreso_familiar, egreso_grupo_familiar, "
                "disponibilidad_economica FROM funcionarios WHERE cedula = 'V-99200006'"
            ).fetchone()
        finally:
            conn.close()
        assert totales == ("1000.00", "250.00", "750.00"), totales
        print("totales recalculados al guardar OK")

        logic.DB_FILE = os.path.join(tmp, "auditoria_diff.db")
        logic._TABLAS_INICIALIZADAS = False
        logic.guardar_funcionarios([crear("V-99300001", "Antes", 1)],
                                   usuario="tester", accion="CREAR", detalle="Alta")
        editado = crear("V-99300001", "Despues", 1)
        editado.ingreso_trabajador = "900"
        logic.guardar_funcionarios([editado], usuario="tester", accion="MODIFICAR",
                                   detalle="Edicion")
        filas = logic.obtener_auditoria(limite=10)
        assert filas[0]["accion"] == "MODIFICAR", filas
        assert "nombre: 'Antes' -> 'Despues'" in filas[0]["detalle"], filas[0]
        assert "ingreso_trabajador: '0' -> '900'" in filas[0]["detalle"], filas[0]
        print("auditoria con diferencias de cambio OK")

        assert logic.eliminar_funcionario("V-99999999", usuario="tester") is False
        assert logic.eliminar_funcionario("V-99300001", usuario="tester") is True
        assert logic.eliminar_funcionario("V-99300001", usuario="tester") is False
        assert logic.restaurar_funcionario("V-99300001", usuario="tester") is True
        assert logic.restaurar_funcionario("V-99300001", usuario="tester") is False
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            eliminar_auditorias = conn.execute(
                "SELECT COUNT(*) FROM auditoria WHERE accion = 'ELIMINAR'"
            ).fetchone()[0]
            restaurar_auditorias = conn.execute(
                "SELECT COUNT(*) FROM auditoria WHERE accion = 'RESTAURAR'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert eliminar_auditorias == 1, eliminar_auditorias
        assert restaurar_auditorias == 1, restaurar_auditorias
        print("auditoria de baja/restauracion solo con cambios OK")

        logic.DB_FILE = os.path.join(tmp, "catalogos_uso.db")
        logic._TABLAS_INICIALIZADAS = False
        logic.agregar_catalogo("municipio", "Municipio Protegido")
        logic.agregar_catalogo("pueblo", "Pueblo Hijo", "Municipio Protegido")
        espera_valor_error(
            "pueblo(s)/sector(es)",
            logic.eliminar_catalogo, "municipio", "Municipio Protegido", "tester",
        )
        assert "Municipio Protegido" in logic.valores_catalogo("municipio")

        logic.agregar_catalogo("estado_civil", "Estado En Uso Prueba")
        usuario_catalogo = crear("V-99300002", "Usa Catalogo", 1)
        usuario_catalogo.estado_civil = "Estado En Uso Prueba"
        logic.guardar_funcionarios([usuario_catalogo])
        espera_valor_error(
            "funcionario(s)", logic.eliminar_catalogo,
            "estado_civil", "Estado En Uso Prueba", "tester",
        )
        assert "Estado En Uso Prueba" in logic.valores_catalogo("estado_civil")

        logic.agregar_catalogo("estado_civil", "Estado Libre")
        assert logic.eliminar_catalogo("estado_civil", "Estado Libre", "tester") is True
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            borrados_auditados = conn.execute(
                "SELECT COUNT(*) FROM auditoria WHERE accion = 'ELIMINAR_CATALOGO'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert borrados_auditados == 1, borrados_auditados
        print("catalogos en uso no se eliminan OK")

        logic.agregar_operadora("991", "Operadora Protegida", usuario="tester")
        usuario_operadora = crear("V-99300003", "Usa Operadora", 1)
        usuario_operadora.telefono = "991123456"
        usuario_operadora.operadora = "991"
        logic.guardar_funcionarios([usuario_operadora])
        espera_valor_error(
            "funcionario(s)", logic.eliminar_operadora, "991", "tester",
        )
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            operadora_auditada = conn.execute(
                "SELECT COUNT(*) FROM auditoria WHERE accion = 'ELIMINAR_OPERADORA'"
            ).fetchone()[0]
        finally:
            conn.close()
        assert operadora_auditada == 0, operadora_auditada
        print("operadora en uso no se elimina OK")

        logic.DB_FILE = os.path.join(tmp, "auditoria_orden.db")
        logic._TABLAS_INICIALIZADAS = False
        logic._crear_tablas()
        conn = sqlite3.connect(logic.DB_FILE)
        try:
            for detalle in ("primero", "segundo", "tercero"):
                conn.execute(
                    "INSERT INTO auditoria (usuario, accion, detalle, fecha) "
                    "VALUES ('u', 'PRUEBA', ?, '2026-01-01 00:00:00')",
                    (detalle,),
                )
            conn.commit()
        finally:
            conn.close()
        ordenados = [fila["detalle"] for fila in logic.obtener_auditoria(limite=5)]
        assert ordenados == ["tercero", "segundo", "primero"], ordenados
        print("auditoria ordenada por fecha e id OK")
    finally:
        logic.DB_FILE = original
        logic._TABLAS_INICIALIZADAS = False
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
