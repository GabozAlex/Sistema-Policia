import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DB_MODE"] = "test"

import tkinter as tk

import ui as ui_mod


def main():
    root = tk.Tk()
    try:
        app = ui_mod.UI(root)
        textos = []

        def recolectar(widget):
            try:
                valor = widget.cget("text")
                if valor:
                    textos.append(str(valor))
            except Exception:
                pass
            for hijo in widget.winfo_children():
                recolectar(hijo)

        recolectar(root)
        assert any(t.startswith("→") and "Iniciar Sesión" in t for t in textos)
        assert any(t.startswith("✕") and "Salir" in t for t in textos)
        for geometria in ("1024x700", "1366x768"):
            root.geometry(geometria)
            root.update()
            borde_inferior = app._login_card.winfo_rooty() + app._login_card.winfo_height()
            borde_salir = app._login_salir.winfo_rooty()
            assert borde_inferior <= borde_salir, (
                geometria, borde_inferior, borde_salir)
            assert app._login_card.winfo_width() > 0
            assert app._login_salir.winfo_ismapped()
        print("login sin solapamiento OK")
    finally:
        try:
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
