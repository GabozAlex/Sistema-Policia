import os
import sys
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import logic

TEMP_USER = "zz_temp_delete"


def limpiar():
    conn = sqlite3.connect(logic.DB_FILE)
    try:
        conn.execute("DELETE FROM usuarios WHERE username = ?", (TEMP_USER,))
        conn.commit()
    finally:
        conn.close()


def password_de(usuario):
    conn = sqlite3.connect(logic.DB_FILE)
    try:
        fila = conn.execute(
            "SELECT password FROM usuarios WHERE username = ?", (usuario,)
        ).fetchone()
        return fila[0] if fila else None
    finally:
        conn.close()


def main():
    limpiar()
    existentes = {u["username"] for u in logic.obtener_usuarios()}
    for usuario in logic.USUARIOS_PROTEGIDOS:
        assert usuario in existentes, usuario
        assert logic.eliminar_usuario(usuario) is False, usuario
        assert logic.eliminar_usuario(usuario.upper()) is False, usuario

        password_antes = password_de(usuario)
        for variante in (usuario, usuario.upper()):
            try:
                logic.cambiar_password(variante, "clave-incorrecta", "otraClave123")
            except ValueError as error:
                assert "base" in str(error).lower(), str(error)
            else:
                raise AssertionError(f"Se permitió cambiar la clave de {variante}")
        assert password_de(usuario) == password_antes, usuario

        for variante in (usuario, usuario.upper()):
            try:
                logic.crear_usuario(variante, "otraClave123", "admin")
            except ValueError as error:
                assert "reservado" in str(error).lower(), str(error)
            else:
                raise AssertionError(f"Se permitió recrear la cuenta base {variante}")

    logic.crear_usuario(TEMP_USER, "clave123", "viewer")
    assert any(u["username"] == TEMP_USER for u in logic.obtener_usuarios())
    assert logic.eliminar_usuario(TEMP_USER) is True
    assert not any(u["username"] == TEMP_USER for u in logic.obtener_usuarios())

    print("usuarios protegidos OK")
    limpiar()


if __name__ == "__main__":
    main()
