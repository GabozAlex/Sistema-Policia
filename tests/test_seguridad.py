import os
import shutil
import sqlite3
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic

TEMP_USER = "zz_seguridad"
LEGACY_USER = "zz_legacy"
EMPTY_USER = "zz_vacio"


def password_de(username):
    conn = sqlite3.connect(logic.DB_FILE)
    try:
        row = conn.execute(
            "SELECT password FROM usuarios WHERE username = ?", (username,)
        ).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def main():
    tmp = tempfile.mkdtemp(prefix="test_seguridad_")
    original = logic.DB_FILE
    logic.DB_FILE = os.path.join(tmp, "funcionarios_test.db")
    logic._TABLAS_INICIALIZADAS = False
    try:
        assert logic.verificar_login("admin", "admin123")["rol"] == "admin"
        assert logic.verificar_login("admin", "incorrecta") is None

        stored = password_de("admin")
        assert logic._es_password_hash(stored)
        assert "admin123" not in stored
        if os.name != "nt":
            modo = stat.S_IMODE(os.stat(logic.DB_FILE).st_mode)
            assert modo == 0o600, oct(modo)

        conn = sqlite3.connect(logic.DB_FILE)
        try:
            conn.execute(
                "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                (LEGACY_USER, "claveVieja", "viewer"),
            )
            conn.execute(
                "INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                (EMPTY_USER, "", "viewer"),
            )
            conn.commit()
        finally:
            conn.close()
        assert logic.verificar_login(LEGACY_USER, "claveVieja")["rol"] == "viewer"
        assert logic._es_password_hash(password_de(LEGACY_USER))
        assert logic.verificar_login(LEGACY_USER, "claveVieja2") is None
        assert logic._verificar_password("", "") is False
        assert logic._verificar_password("clave", "") is False
        assert logic.verificar_login(EMPTY_USER, "") is None
        assert logic.verificar_login(EMPTY_USER, "clave123") is None

        for username, password, rol in (
            ("", "clave123", "viewer"),
            ("ab", "clave123", "viewer"),
            ("usuario con espacio", "clave123", "viewer"),
            ("zz_clave_corta", "12345", "viewer"),
            ("zz_rol_malo", "clave123", "superadmin"),
        ):
            try:
                logic.crear_usuario(username, password, rol)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Se aceptó usuario inválido: {username!r}")

        logic.crear_usuario(TEMP_USER, "clave123", "viewer")
        assert logic.verificar_login(TEMP_USER, "clave123")["rol"] == "viewer"
        assert logic._es_password_hash(password_de(TEMP_USER))
        assert all("password" not in u for u in logic.obtener_usuarios())

        try:
            logic.crear_usuario(TEMP_USER.upper(), "clave123", "viewer")
        except ValueError:
            pass
        else:
            raise AssertionError("Se permitió un usuario duplicado con distinta caja")

        for base in sorted(logic.USUARIOS_PROTEGIDOS):
            try:
                logic.cambiar_password(base, "clave123", "otraClave123")
            except ValueError:
                pass
            else:
                raise AssertionError(f"Se permitió cambiar la clave de {base}")

        assert logic.cambiar_password(TEMP_USER, "incorrecta", "nueva123") is False
        assert logic.verificar_login(TEMP_USER, "clave123") is not None
        try:
            logic.cambiar_password(TEMP_USER, "clave123", "clave123")
        except ValueError:
            pass
        else:
            raise AssertionError("Se permitió reutilizar la misma contraseña")

        assert logic.cambiar_password(TEMP_USER, "clave123", "nueva123") is True
        assert logic.verificar_login(TEMP_USER, "clave123") is None
        assert logic.verificar_login(TEMP_USER, "nueva123") is not None
        assert logic.cambiar_password(LEGACY_USER, "claveVieja", "otraClave") is True
        assert logic.verificar_login(LEGACY_USER, "otraClave") is not None

        print("seguridad de usuarios OK")
    finally:
        logic.DB_FILE = original
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
