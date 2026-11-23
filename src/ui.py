import calendar
import os
import sys
from datetime import date, datetime

from tkinter import *
from tkinter import ttk, messagebox, simpledialog
import tkinter.font as tkfont

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

from logic import (Funcionario, Familiar, cargar_funcionarios, guardar_funcionarios,
                   verificar_login, eliminar_funcionario, restaurar_funcionario,
                   crear_usuario, eliminar_usuario, obtener_usuarios, cambiar_password,
                     obtener_auditoria, ROLES, USUARIOS_PROTEGIDOS,
                    es_usuario_protegido,
                   cargar_egresos, guardar_egresos, RUBROS_EGRESO, calcular_balance,
                   cargar_catalogo, valores_catalogo, detalle_de_lugar, lugar_por_detalle,
                   cargar_operadoras, agregar_catalogo, eliminar_catalogo,
                   agregar_operadora, eliminar_operadora,
                    normalizar_cedula, normalizar_altura_cm, dividir_telefono,
                    solo_digitos)


def _activar_dpi():
    """Activa el escalado por DPI en Windows para evitar texto borroso."""
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _detectar_fuente():
    """Elige la mejor tipografia disponible segun el sistema."""
    try:
        disponibles = set(tkfont.families())
    except Exception:
        disponibles = set()
    for nombre in ("Segoe UI", "Inter", "Noto Sans", "DejaVu Sans", "Liberation Sans"):
        if nombre in disponibles:
            return nombre
    return "TkDefaultFont"


def _ruta_recurso(*partes):
    if getattr(sys, "frozen", False):
        base = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets")
    else:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    return os.path.join(base, *partes)


def _activar_modal(ventana):
    try:
        ventana.update_idletasks()
        ventana.wait_visibility()
        ventana.grab_set()
    except Exception:
        pass


def _restaurar_modal(ventana):
    try:
        ventana.grab_set()
    except Exception:
        pass


FONT = "Segoe UI"
EDAD_MINIMA_FUNCIONARIO = 17

class UI:
    def __init__(self, root):
        self.root = root
        self.root.title("Bienestar y Protección Social - Sistema Policía")
        self.root.minsize(1024, 700)
        self.root.geometry(self._geometria_centrada(1200, 800))

        global FONT
        FONT = _detectar_fuente()

        self.style = ttk.Style()
        self.style.theme_use("clam")

        # Paleta institucional: azul marino + dorado
        self.bg = "#eef1f6"
        self.bg_card = "#ffffff"
        self.primary = "#0f2a4a"
        self.primary_hover = "#1b3d66"
        self.accent = "#c9a227"
        self.accent_hover = "#b08d1e"
        self.danger = "#b3283c"
        self.danger_hover = "#8f1f30"
        self.success = "#1e7d4f"
        self.success_hover = "#166039"
        self.warning = "#c9a227"
        self.warning_hover = "#b08d1e"
        self.text = "#18222f"
        self.text_sec = "#5b6b82"
        self.border = "#d8dee9"
        self.sidebar_bg = "#0c1d33"
        self.sidebar_active = "#17314f"
        self.sidebar_text = "#dbe6f5"
        self.sep = "#2a4a70"
        self.muted = "#6c7a90"
        self.muted_hover = "#56637a"
        self.row_even = "#f7f9fc"
        self.row_odd = "#ffffff"
        self.readonly_bg = "#f4f6fa"
        self.selected_bg = "#dbe6f5"

        self.style.configure(".", font=(FONT, 10), background=self.bg)
        self.style.configure("Card.TFrame", background=self.bg_card, relief="solid", borderwidth=1)
        self.style.configure("CardTitle.TLabel", font=(FONT, 12, "bold"), background=self.bg_card, foreground=self.text)
        self.style.configure("Title.TLabel", font=(FONT, 16, "bold"), foreground=self.text)
        self.style.configure("Subtitle.TLabel", font=(FONT, 11), foreground=self.text_sec)
        self.style.configure("Field.TLabel", font=(FONT, 10), background=self.bg_card, foreground=self.text)
        self.style.configure("Accent.TButton", font=(FONT, 10, "bold"), background=self.accent, foreground=self.primary, borderwidth=0)
        self.style.map("Accent.TButton", background=[("active", self.accent_hover)])
        self.style.configure("Danger.TButton", font=(FONT, 10), background=self.danger, foreground="white", borderwidth=0)
        self.style.map("Danger.TButton", background=[("active", self.danger_hover)])
        self.style.configure("Success.TButton", font=(FONT, 10, "bold"), background=self.success, foreground="white", borderwidth=0)
        self.style.map("Success.TButton", background=[("active", self.success_hover)])
        self.style.configure("Warning.TButton", font=(FONT, 10), background=self.warning, foreground=self.primary, borderwidth=0)
        self.style.map("Warning.TButton", background=[("active", self.warning_hover)])
        self.style.configure("Primary.TButton", font=(FONT, 10, "bold"), background=self.primary, foreground="white", borderwidth=0, padding=[12, 7], relief="flat")
        self.style.map("Primary.TButton", background=[("active", self.primary_hover), ("disabled", self.border)])
        self.style.configure("Secondary.TButton", font=(FONT, 10), background=self.bg_card, foreground=self.text, borderwidth=1, relief="solid", padding=[12, 7])
        self.style.map("Secondary.TButton", background=[("active", self.readonly_bg)])
        self.style.configure("TEntry", fieldbackground=self.bg_card, foreground=self.text,
                             borderwidth=1, relief="solid", bordercolor=self.border,
                             lightcolor=self.border, darkcolor=self.border, padding=2)
        self.style.map("TEntry",
                       bordercolor=[("focus", self.accent), ("disabled", self.border)],
                       fieldbackground=[("disabled", self.readonly_bg)],
                       foreground=[("disabled", self.muted)])
        self.style.configure("Readonly.TEntry", fieldbackground=self.readonly_bg,
                             foreground=self.text_sec, borderwidth=1, relief="solid",
                             bordercolor=self.border, lightcolor=self.border,
                             darkcolor=self.border, padding=2)
        self.style.map("Readonly.TEntry",
                       bordercolor=[("focus", self.border), ("disabled", self.border)],
                       fieldbackground=[("readonly", self.readonly_bg),
                                        ("disabled", self.readonly_bg)],
                       foreground=[("readonly", self.text_sec),
                                   ("disabled", self.muted)])
        self.style.configure("TCombobox", fieldbackground=self.bg_card,
                             background=self.bg_card, foreground=self.text,
                             arrowcolor=self.primary, bordercolor=self.border,
                             lightcolor=self.border, darkcolor=self.border, padding=2)
        self.style.map("TCombobox",
                       fieldbackground=[("readonly", self.bg_card), ("disabled", self.readonly_bg), ("focus", self.bg_card)],
                       foreground=[("readonly", self.text), ("disabled", self.muted)],
                       selectbackground=[("readonly", self.bg_card)],
                       selectforeground=[("readonly", self.text)],
                       background=[("active", self.bg_card), ("readonly", self.bg_card)],
                       arrowcolor=[("active", self.accent), ("disabled", self.muted)],
                       bordercolor=[("focus", self.accent), ("disabled", self.border)])
        self.root.option_add("*TCombobox*Listbox.background", self.bg_card)
        self.root.option_add("*TCombobox*Listbox.foreground", self.text)
        self.root.option_add("*TCombobox*Listbox.selectBackground", self.selected_bg)
        self.root.option_add("*TCombobox*Listbox.selectForeground", self.primary)
        self.style.configure("Error.TEntry", fieldbackground="#fdecec", foreground=self.text,
                             borderwidth=1, relief="solid", bordercolor=self.danger,
                             lightcolor=self.danger, darkcolor=self.danger, padding=2)
        self.style.map("Error.TEntry",
                       bordercolor=[("focus", self.danger)],
                       lightcolor=[("focus", self.danger)],
                       darkcolor=[("focus", self.danger)])
        self.style.configure("Error.TCombobox", fieldbackground="#fdecec",
                             background=self.bg_card, foreground=self.text,
                             arrowcolor=self.danger, bordercolor=self.danger,
                             lightcolor=self.danger, darkcolor=self.danger, padding=2)
        self.style.map("Error.TCombobox",
                       fieldbackground=[("readonly", "#fdecec")],
                       bordercolor=[("focus", self.danger)],
                       lightcolor=[("focus", self.danger)],
                       darkcolor=[("focus", self.danger)])
        self.style.configure("TNotebook", background=self.bg, borderwidth=0, tabmargins=[2, 6, 2, 0])
        self.style.configure("TNotebook.Tab", font=(FONT, 10, "bold"), padding=[14, 8],
                             background=self.border, foreground=self.text_sec, borderwidth=0)
        self.style.map("TNotebook.Tab",
                       background=[("selected", self.bg_card), ("active", self.readonly_bg)],
                       foreground=[("selected", self.primary)],
                       expand=[("selected", [1, 1, 1, 0])])
        self.style.configure("Treeview", font=(FONT, 10), rowheight=36,
                             fieldbackground=self.bg_card, foreground=self.text,
                             borderwidth=0, background=self.bg_card)
        self.style.configure("Treeview.Heading", font=(FONT, 10, "bold"),
                             background=self.primary, foreground="white",
                             relief="flat", borderwidth=0, padding=[6, 7])
        self.style.map("Treeview.Heading", background=[("active", self.primary_hover)])
        self.style.map("Treeview", background=[("selected", self.selected_bg)], foreground=[("selected", self.primary)])
        self.style.configure("TSpinbox", fieldbackground=self.bg_card, padding=2,
                             bordercolor=self.border, arrowcolor=self.primary)
        self.style.configure("TRadiobutton", font=(FONT, 10), background=self.bg_card, foreground=self.text)
        self.style.map("TRadiobutton", background=[("active", self.bg_card)])
        self.style.configure("TCheckbutton", font=(FONT, 10), background=self.bg_card, foreground=self.text)
        self.style.map("TCheckbutton", background=[("active", self.bg_card)])
        self.style.configure("Vertical.TScrollbar", background=self.border, troughcolor=self.bg,
                             borderwidth=0, arrowsize=12, gripcount=0)
        self.style.configure("Horizontal.TScrollbar", background=self.border, troughcolor=self.bg,
                             borderwidth=0, arrowsize=12, gripcount=0)

        self.panel_principal = Frame(root, bg=self.bg)
        self.panel_principal.pack(fill=BOTH, expand=True)

        self.funcionarios = []
        self.mostrar_inactivos = False
        self.usuario_actual = None
        self.usuario_rol = None
        self._seccion_activa = "inicio"
        self._recalculo_after = None
        self._resaltar_after = {}
        self._modal_stack = []
        self._formulario_activo = False
        self._formulario_dirty = False
        self.editando_cedula = None
        self.familiares_panels = []
        self._logo_login_photo = None
        self._logo_sidebar_photo = None
        self._login_bg_original = None
        self._login_bg_photo = None
        self._login_bg_label = None
        self._login_bg_after = None
        self._menu_exportacion = None

        self._logo_login_photo = self._cargar_logo_login()
        self._logo_sidebar_photo = self._cargar_logo(64, solo_con_pillow=True)
        self._instalar_scroll_global()
        self.root.bind("<Control-s>", self._atajo_guardar)
        self.root.bind("<Escape>", self._atajo_cancelar)
        if self._logo_login_photo is not None:
            try:
                self.root.iconphoto(True, self._logo_login_photo)
            except Exception:
                pass

        self.inicio_sesion()

    def limpiar_panel_principal(self):
        self._cancelar_temporizadores()
        for widget in self.panel_principal.winfo_children():
            widget.destroy()

    def _cancelar_busqueda_programada(self):
        pendiente = getattr(self, "_busqueda_after", None)
        if pendiente is not None:
            try:
                self.root.after_cancel(pendiente)
            except Exception:
                pass
            self._busqueda_after = None

    def _cancelar_temporizadores(self):
        self._cancelar_busqueda_programada()
        for atributo in ("_recalculo_after", "_login_bg_after"):
            pendiente = getattr(self, atributo, None)
            if pendiente is not None:
                try:
                    self.root.after_cancel(pendiente)
                except Exception:
                    pass
                setattr(self, atributo, None)
        for info in list(self._resaltar_after.values()):
            try:
                self.root.after_cancel(info["timer"])
            except Exception:
                pass
        self._resaltar_after.clear()

    # --- Helpers visuales reutilizables ---

    def _geometria_centrada(self, ancho, alto):
        try:
            pantalla_w = self.root.winfo_screenwidth()
            pantalla_h = self.root.winfo_screenheight()
        except Exception:
            return f"{ancho}x{alto}"
        ancho = min(ancho, pantalla_w)
        alto = min(alto, pantalla_h)
        x = max(0, (pantalla_w - ancho) // 2)
        y = max(0, (pantalla_h - alto) // 2 - 20)
        return f"{ancho}x{alto}+{x}+{y}"

    def _centrar_ventana(self, ventana, ancho, alto):
        try:
            ventana.update_idletasks()
            x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - ancho) // 2)
            y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - alto) // 2)
            ventana.geometry(f"{ancho}x{alto}+{max(0, x)}+{max(0, y)}")
        except Exception:
            try:
                ventana.geometry(f"{ancho}x{alto}")
            except Exception:
                pass

    def _ventana_modal(self, titulo, ancho, alto, resizable=True,
                       parent=None, modal=False):
        parent = parent or self.root
        win = Toplevel(parent)
        win.title(titulo)
        win.configure(bg=self.bg_card)
        win.transient(parent)
        win.resizable(resizable, resizable)
        self._centrar_ventana(win, ancho, alto)
        if modal:
            self._modal_stack.append(win)
            win.bind("<Destroy>", lambda e, w=win: self._pop_modal(w)
                     if e.widget is w else None)
            _activar_modal(win)
        return win

    def _pop_modal(self, win):
        if win in self._modal_stack:
            self._modal_stack.remove(win)

    def _modal_activo(self):
        while self._modal_stack:
            win = self._modal_stack[-1]
            if win.winfo_exists():
                return win
            self._modal_stack.pop()
        return None

    def _mensaje(self, tipo, *args, **kwargs):
        resultado = getattr(messagebox, tipo)(*args, **kwargs)
        win = self._modal_activo()
        if win is not None:
            _restaurar_modal(win)
        return resultado

    def _entrada(self, parent, **opciones):
        opciones.setdefault("font", (FONT, 11))
        return ttk.Entry(parent, **opciones)

    def _combo(self, parent, valores, **opciones):
        opciones.setdefault("font", (FONT, 11))
        opciones.setdefault("state", "readonly")
        return ttk.Combobox(parent, values=valores, **opciones)

    def _boton(self, parent, texto, comando, variante="primary", icon="", **opciones):
        paletas = {
            "primary": (self.primary, "white", self.primary_hover),
            "accent": (self.accent, self.primary, self.accent_hover),
            "success": (self.success, "white", self.success_hover),
            "danger": (self.danger, "white", self.danger_hover),
            "warning": (self.warning, self.text, self.warning_hover),
            "muted": (self.muted, "white", self.muted_hover),
        }
        bg, fg, hover = paletas.get(variante, paletas["primary"])
        opciones.setdefault("font", (FONT, 10))
        opciones.setdefault("relief", "flat")
        opciones.setdefault("borderwidth", 0)
        opciones.setdefault("cursor", "hand2")
        boton = Button(parent, text=f"{icon}  {texto}" if icon else texto,
                       bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                       command=comando, **opciones)
        boton._variante = (bg, hover)
        boton._fg = fg
        return boton

    def _card(self, parent, **opciones):
        opciones.setdefault("bg", self.bg_card)
        opciones.setdefault("highlightbackground", self.border)
        opciones.setdefault("highlightthickness", 1)
        return Frame(parent, **opciones)

    def _encabezado_pagina(self, parent, titulo, subtitulo=None, pady=(0, 12), ruta=None):
        cab = Frame(parent, bg=self.bg)
        cab.pack(fill=X, pady=pady)
        if ruta:
            migas = Frame(cab, bg=self.bg)
            migas.pack(anchor=W, pady=(0, 4))
            for i, parte in enumerate(ruta):
                if i:
                    Label(migas, text="\u203a", font=(FONT, 8), bg=self.bg,
                          fg=self.text_sec).pack(side=LEFT, padx=4)
                if i == 0:
                    enlace = Label(migas, text=parte, font=(FONT, 8, "underline"),
                                   bg=self.bg, fg=self.accent, cursor="hand2")
                    enlace.pack(side=LEFT)
                    enlace.bind("<Button-1>", lambda e: self._ir_inicio())
                else:
                    Label(migas, text=parte, font=(FONT, 8), bg=self.bg,
                          fg=self.text_sec).pack(side=LEFT)
        Label(cab, text=titulo, font=(FONT, 18, "bold"),
              bg=self.bg, fg=self.primary).pack(anchor=W)
        Frame(cab, bg=self.accent, height=3, width=52).pack(anchor=W, pady=(4, 4))
        if subtitulo:
            Label(cab, text=subtitulo, font=(FONT, 10),
                  bg=self.bg, fg=self.text_sec).pack(anchor=W)
        return cab

    def _tarjeta_seccion(self, parent, titulo, pack_pady=(6, 6), grid=None):
        card = Frame(parent, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        if grid is None:
            card.pack(fill=X, padx=15, pady=pack_pady)
        else:
            card.grid(**grid)
        Label(card, text=titulo, font=(FONT, 11, "bold"), bg=self.bg_card,
              fg=self.primary).pack(anchor=W, padx=12, pady=(10, 2))
        Frame(card, bg=self.border, height=1).pack(fill=X, padx=12)
        body = Frame(card, bg=self.bg_card)
        body.pack(fill=X, padx=12, pady=(8, 10))
        return body

    def _registrar_canvas(self, nombre, canvas):
        setattr(self, f"_canvas_{nombre}", canvas)

    def _desplazar_a(self, canvas, widget):
        if canvas is None or widget is None:
            return
        try:
            canvas.update_idletasks()
            region = canvas.bbox("all") or (0, 0, 0, 1)
            alto = max(1, region[3] - region[1])
            y = widget.winfo_rooty() - canvas.winfo_rooty() + canvas.canvasy(0)
            canvas.yview_moveto(max(0.0, min(1.0, (y - 24) / alto)))
        except Exception:
            pass

    def _resaltar(self, widget):
        if widget is None:
            return
        try:
            info = self._resaltar_after.get(widget)
            if info is not None:
                try:
                    self.root.after_cancel(info["timer"])
                except Exception:
                    pass
            elif isinstance(widget, ttk.Widget):
                info = {"original": widget.cget("style"), "timer": None}
            elif isinstance(widget, (Entry, Frame)):
                info = {"original": {k: widget.cget(k) for k in
                                     ("highlightbackground", "highlightcolor",
                                      "highlightthickness")}, "timer": None}
            else:
                return

            if isinstance(widget, ttk.Widget):
                widget.configure(style="Error.TCombobox" if isinstance(widget, ttk.Combobox)
                                 else "Error.TEntry")
            else:
                widget.configure(highlightbackground=self.danger,
                                 highlightcolor=self.danger,
                                 highlightthickness=2)

            def restaurar():
                actual = self._resaltar_after.pop(widget, None)
                if actual is None:
                    return
                try:
                    if isinstance(widget, ttk.Widget):
                        widget.configure(style=actual["original"])
                    else:
                        widget.configure(**actual["original"])
                except Exception:
                    pass

            self._resaltar_after[widget] = info
            info["timer"] = self.root.after(2000, restaurar)
            widget.focus_set()
        except Exception:
            pass

    def _marcar_dirty(self, event=None):
        self._formulario_dirty = True

    def _vincular_dirty(self, raiz):
        for hijo in raiz.winfo_children():
            if isinstance(hijo, (Entry, ttk.Entry, ttk.Combobox)):
                hijo.bind("<KeyRelease>", self._marcar_dirty, add="+")
            if isinstance(hijo, ttk.Combobox):
                hijo.bind("<<ComboboxSelected>>", self._marcar_dirty, add="+")
            if isinstance(hijo, (Radiobutton, ttk.Radiobutton, Checkbutton, ttk.Checkbutton)):
                hijo.bind("<ButtonRelease-1>", self._marcar_dirty, add="+")
            self._vincular_dirty(hijo)

    def _instalar_deteccion_cambios(self):
        if hasattr(self, "notebook"):
            self._vincular_dirty(self.notebook)

    def _confirmar_descartar(self):
        if not getattr(self, "_formulario_activo", False):
            return True
        if not getattr(self, "_formulario_dirty", False):
            return True
        return self._mensaje("askyesno",
            "Descartar cambios",
            "Hay cambios sin guardar en el formulario. ¿Desea salir y descartarlos?",
            parent=self.root,
        )

    def _cancelar_formulario(self):
        if not self.usuario_actual:
            return
        if self._confirmar_descartar():
            self.mostrar_pagina_principal()

    def _navegar_seguro(self, destino):
        if self._confirmar_descartar():
            destino()

    def _ir_inicio(self):
        self._navegar_seguro(self.mostrar_pagina_principal)

    def _atajo_guardar(self, event=None):
        if (self._sesion_valida()
                and getattr(self, "_formulario_activo", False)
                and self._formulario_permitido(editando=bool(self.editando_cedula))):
            self.guardar_funcionario()
            return "break"

    def _atajo_cancelar(self, event=None):
        if self.usuario_actual and getattr(self, "_formulario_activo", False):
            self._cancelar_formulario()
            return "break"

    def _ir_a_faltante(self, detalle):
        _, tab, widget = detalle
        tabs = {
            "personales": self.tab_personales,
            "laborales": self.tab_laborales,
            "plan": self.tab_vivienda_plan,
            "estado": self.tab_vivienda_estado,
            "familiares": self.tab_familiares,
            "balance": self.tab_balance,
        }
        if tab in tabs:
            self.notebook.select(tabs[tab])
        if tab == "familiares" and widget is not None:
            for card, inputs in self.familiares_panels:
                if widget in inputs.values():
                    body = getattr(card, "_body", None)
                    toggle = getattr(card, "_toggle", None)
                    if body is not None and not body.winfo_ismapped():
                        body.pack(fill=X, padx=12, pady=8)
                        if toggle is not None:
                            toggle.config(text="\u25be")
                    break
        self.root.update_idletasks()
        canvas = getattr(self, f"_canvas_{tab}", None)
        if widget is not None:
            self._desplazar_a(canvas, widget)
            self._resaltar(widget)

    def _crear_tabla(self, parent, columnas, titulos=None, anchos=None, height=12,
                     **pack):
        """Crea una tabla uniforme con scrollbars, orden por encabezado y estado vacio."""
        selectmode = pack.pop("selectmode", "browse")
        marco = Frame(parent, bg=self.bg_card)
        if pack:
            marco.pack(fill=BOTH, expand=True, **pack)
        tree = ttk.Treeview(marco, columns=columnas, show="headings", height=height,
                            selectmode=selectmode)
        titulos = titulos or {}
        anchos = anchos or {}
        for col in columnas:
            tree.heading(col, text=titulos.get(col, col))
            tree.column(col, width=anchos.get(col, 120), anchor=W)
        scroll_y = ttk.Scrollbar(marco, orient=VERTICAL, command=tree.yview)
        scroll_x = ttk.Scrollbar(marco, orient=HORIZONTAL, command=tree.xview)

        def sincronizar_scroll_x(first=None, last=None):
            if not marco.winfo_exists() or not tree.winfo_exists():
                return
            if first is None or last is None:
                first, last = tree.xview()
            if float(first) <= 0.0 and float(last) >= 1.0:
                scroll_x.grid_remove()
            else:
                scroll_x.grid()
            scroll_x.set(first, last)

        tree.configure(yscrollcommand=scroll_y.set,
                       xscrollcommand=sincronizar_scroll_x)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        marco.rowconfigure(0, weight=1)
        marco.columnconfigure(0, weight=1)
        marco.bind("<Configure>", lambda e: sincronizar_scroll_x(), add="+")
        marco.after_idle(sincronizar_scroll_x)
        vacio = Label(marco, text="Sin resultados", font=(FONT, 10),
                      bg=self.bg_card, fg=self.text_sec)
        vacio.place(relx=0.5, rely=0.5, anchor=CENTER)
        vacio.place_forget()
        tree._contenedor = marco
        tree._vacio = vacio
        tree._scroll_x = scroll_x
        tree._scroll_y = scroll_y
        self._configurar_orden_tabla(tree, columnas)
        return tree

    def _configurar_orden_tabla(self, tree, columnas):
        estado = {"col": None, "desc": False}

        def ordenar(col):
            desc = estado["col"] == col and not estado["desc"]
            estado["col"], estado["desc"] = col, desc

            def clave(iid):
                valor = str(tree.set(iid, col) or "").strip()
                limpio = valor.replace("Bs.", "").strip()
                for candidato in (limpio,
                                  limpio.replace(".", "").replace(",", "."),
                                  limpio.replace(",", "")):
                    try:
                        return (0, float(candidato))
                    except Exception:
                        continue
                return (1, valor.lower())

            filas = sorted(tree.get_children(""), key=clave, reverse=desc)
            for indice, iid in enumerate(filas):
                tree.move(iid, "", indice)
            for c in columnas:
                base = str(tree.heading(c, "text")).replace(" ▲", "").replace(" ▼", "")
                marca = ""
                if c == col:
                    marca = " ▼" if desc else " ▲"
                tree.heading(c, text=f"{base}{marca}")

        for col in columnas:
            tree.heading(col, command=lambda c=col: ordenar(c))

    def _actualizar_vacio(self, tree, cantidad):
        vacio = getattr(tree, "_vacio", None)
        if vacio is None:
            return
        if cantidad == 0:
            vacio.place(relx=0.5, rely=0.5, anchor=CENTER)
            vacio.lift()
        else:
            vacio.place_forget()

    def _habilitar_scroll(self, canvas):
        """Registra el desplazamiento con rueda para los canvas de la app."""
        self._instalar_scroll_global()

    def _instalar_scroll_global(self):
        """Rueda del ratón: desplaza el canvas bajo el puntero, aunque esté sobre un hijo."""
        if getattr(self, "_scroll_global_instalado", False):
            return
        self._scroll_global_instalado = True

        def _paso(event):
            if getattr(event, "num", None) == 4:
                return -3
            if getattr(event, "num", None) == 5:
                return 3
            delta = getattr(event, "delta", 0) or 0
            if delta == 0:
                return 0
            if abs(delta) >= 120:
                return -1 * (delta // 120)
            return -1 if delta > 0 else 1

        def _desplazar(event):
            paso = _paso(event)
            if not paso:
                return None
            try:
                widget = self.root.winfo_containing(event.x_root, event.y_root)
            except Exception:
                return None
            while widget is not None:
                if isinstance(widget, Canvas):
                    widget.yview_scroll(paso, "units")
                    return "break"
                if widget.winfo_class() in ("Treeview", "Text", "Listbox"):
                    return None
                widget = widget.master
            return None

        for secuencia in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
            self.root.bind_all(secuencia, _desplazar, add="+")


    def _cargar_logo(self, tamano, solo_con_pillow=False):
        if solo_con_pillow and (Image is None or ImageTk is None):
            return None
        for nombre in ("logo_login.png", "logo.png"):
            ruta = _ruta_recurso("images", nombre)
            if not os.path.exists(ruta):
                continue
            try:
                if Image is not None:
                    resampling = getattr(Image, "Resampling", Image)
                    with Image.open(ruta) as original:
                        img = original.convert("RGBA")
                    img.thumbnail((tamano, tamano), resampling.LANCZOS)
                    return ImageTk.PhotoImage(img)
                return PhotoImage(file=ruta, master=self.root)
            except Exception:
                continue
        return None

    def _cargar_logo_login(self):
        return self._cargar_logo(128)

    def _configurar_fondo_login(self, container):
        self._login_bg_original = None
        self._login_bg_photo = None
        self._login_bg_label = None
        if Image is None:
            return
        for nombre in ("login_bg.png", "login_bg.jpg", "login_bg.jpeg"):
            ruta = _ruta_recurso("images", nombre)
            if not os.path.exists(ruta):
                continue
            try:
                with Image.open(ruta) as original:
                    self._login_bg_original = original.convert("RGBA")
            except Exception:
                self._login_bg_original = None
            break
        if self._login_bg_original is None:
            return
        self._login_bg_label = Label(container, bd=0, highlightthickness=0, bg=self.sidebar_bg)
        self._login_bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        container.bind("<Configure>", self._actualizar_fondo_login)

    def _actualizar_fondo_login(self, event=None):
        if self._login_bg_original is None or self._login_bg_label is None:
            return
        ancho = event.width if event is not None else self._login_bg_label.winfo_width()
        alto = event.height if event is not None else self._login_bg_label.winfo_height()
        if ancho < 2 or alto < 2:
            return
        if self._login_bg_after is not None:
            try:
                self.root.after_cancel(self._login_bg_after)
            except Exception:
                pass
        self._login_bg_after = self.root.after(
            60, lambda: self._renderizar_fondo_login(ancho, alto)
        )

    def _renderizar_fondo_login(self, ancho, alto):
        self._login_bg_after = None
        if Image is None or ImageTk is None or self._login_bg_original is None or self._login_bg_label is None:
            return
        try:
            resampling = getattr(Image, "Resampling", Image)
            original = self._login_bg_original
            escala = max(ancho / original.width, alto / original.height)
            nuevo = (max(1, int(original.width * escala)), max(1, int(original.height * escala)))
            img = original.resize(nuevo, resampling.LANCZOS)
            izquierda = max(0, (img.width - ancho) // 2)
            superior = max(0, (img.height - alto) // 2)
            img = img.crop((izquierda, superior, izquierda + ancho, superior + alto))
            overlay = Image.new("RGBA", (ancho, alto), (5, 15, 30, 145))
            img = Image.alpha_composite(img, overlay)
            self._login_bg_photo = ImageTk.PhotoImage(img)
            self._login_bg_label.configure(image=self._login_bg_photo)
        except Exception:
            pass

    def inicio_sesion(self):
        self.limpiar_panel_principal()
        self._formulario_activo = False
        self._formulario_dirty = False
        self.editando_cedula = None
        self.familiares_panels = []

        topbar = Frame(self.panel_principal, bg=self.accent, height=6)
        topbar.pack(fill=X)
        topbar.pack_propagate(False)

        container = Frame(self.panel_principal, bg=self.sidebar_bg)
        container.pack(fill=BOTH, expand=True)
        self._configurar_fondo_login(container)

        pie = Frame(container, bg=self.sidebar_bg)
        pie.pack(side=BOTTOM, fill=X)

        area = Frame(container, bg=self.sidebar_bg)
        area.pack(fill=BOTH, expand=True)

        card = Frame(area, bg=self.bg_card, highlightbackground=self.accent, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor=CENTER)
        self._login_card = card

        Frame(card, bg=self.accent, height=5).pack(fill=X)

        if self._logo_login_photo is not None:
            Label(card, image=self._logo_login_photo, bg=self.bg_card, bd=0).pack(pady=(24, 5))
        else:
            Label(card, text="\U0001f6e1", font=(FONT, 36),
                  bg=self.bg_card, fg=self.accent).pack(pady=(30, 5))
        Label(card, text="Bienestar y Protección Social", font=(FONT, 18, "bold"),
              bg=self.bg_card, fg=self.primary, padx=20).pack(pady=(0, 5))
        Label(card, text="Sistema de Gestión Policial", font=(FONT, 11),
              bg=self.bg_card, fg=self.text_sec).pack(pady=(0, 28))

        frame = Frame(card, bg=self.bg_card)
        frame.pack(padx=50, pady=(0, 35))
        frame.columnconfigure(0, weight=1)

        Label(frame, text="Usuario", font=(FONT, 10),
              bg=self.bg_card, fg=self.text, anchor=W).grid(row=0, column=0, sticky=W, pady=(0, 3))
        self.input_usuario = Entry(frame, font=(FONT, 12), relief="solid", borderwidth=1,
                                   highlightbackground=self.border, highlightthickness=1, highlightcolor=self.accent)
        self.input_usuario.grid(row=1, column=0, sticky=EW, pady=(0, 12), ipady=5, ipadx=6)
        self.input_usuario.bind("<Return>", lambda e: self.input_contrasena.focus_set())
        self.input_usuario.focus()

        Label(frame, text="Contraseña", font=(FONT, 10),
              bg=self.bg_card, fg=self.text, anchor=W).grid(row=2, column=0, sticky=W, pady=(0, 3))
        self.input_contrasena = Entry(frame, font=(FONT, 12), show="*", relief="solid", borderwidth=1,
                                      highlightbackground=self.border, highlightthickness=1, highlightcolor=self.accent)
        self.input_contrasena.grid(row=3, column=0, sticky=EW, pady=(0, 18), ipady=5, ipadx=6)
        self.input_contrasena.bind("<Return>", lambda e: self.verificar_login())

        self.label_error = Label(frame, text="", font=(FONT, 9), bg=self.bg_card,
                                 fg=self.danger, anchor=W)
        self.label_error.grid(row=4, column=0, sticky=EW, pady=(0, 8))

        Button(frame, text="→  Iniciar Sesión", font=(FONT, 12, "bold"), bg=self.accent, fg=self.primary,
               activebackground=self.accent_hover, activeforeground=self.primary, relief="flat", borderwidth=0,
               cursor="hand2", command=self.verificar_login).grid(
                    row=5, column=0, sticky=EW, ipady=7)

        modo = "MODO PRUEBA" if __import__('os').environ.get("DB_MODE") == "test" else ""
        texto_footer = f"\u00a9 {__import__('datetime').datetime.now().year} Sistema Policial v1.0. Todos los derechos reservados."
        if modo:
            texto_footer = f"{modo} - {texto_footer}"
        Label(pie, text=texto_footer,
              font=(FONT, 8), bg=self.sidebar_bg, fg="#e6edf7").pack(side=BOTTOM, pady=15)

        self._login_salir = Button(pie, text="✕  Salir", font=(FONT, 10), bg=self.danger, fg="white",
                                   activebackground=self.danger_hover, activeforeground="white",
                                   relief="flat", borderwidth=0,
                                   command=self.root.quit, cursor="hand2")
        self._login_salir.pack(side=BOTTOM, pady=(0, 10))

    def verificar_login(self):
        u = self.input_usuario.get()
        p = self.input_contrasena.get()
        user = verificar_login(u, p)
        if user:
            self.usuario_actual = user["username"]
            self.usuario_rol = user["rol"]
            self.mostrar_pagina_principal()
        else:
            self.label_error.config(text="Usuario o contraseña incorrectos")

    def cambiar_contrasena(self):
        if es_usuario_protegido(self.usuario_actual):
            self._mensaje("showwarning",
                "No permitido",
                "Las cuentas base del sistema no pueden cambiar su contraseña.",
                parent=self.root)
            return
        dlg = self._ventana_modal("Cambiar contraseña", 420, 310,
                                  resizable=False, modal=True)
        dlg.grid_columnconfigure(1, weight=1)

        Label(dlg, text="Contraseña actual:", font=(FONT, 10), bg=self.bg_card,
              fg=self.text).grid(row=0, column=0, sticky=W, padx=(16, 8), pady=(20, 4))
        actual = self._entrada(dlg, show="*", width=28)
        actual.grid(row=0, column=1, sticky=EW, padx=(0, 16), pady=(20, 4), ipady=3)

        Label(dlg, text="Contraseña nueva:", font=(FONT, 10), bg=self.bg_card,
              fg=self.text).grid(row=1, column=0, sticky=W, padx=(16, 8), pady=4)
        nueva = self._entrada(dlg, show="*", width=28)
        nueva.grid(row=1, column=1, sticky=EW, padx=(0, 16), pady=4, ipady=3)

        Label(dlg, text="Repetir nueva:", font=(FONT, 10), bg=self.bg_card,
              fg=self.text).grid(row=2, column=0, sticky=W, padx=(16, 8), pady=4)
        repetir = self._entrada(dlg, show="*", width=28)
        repetir.grid(row=2, column=1, sticky=EW, padx=(0, 16), pady=4, ipady=3)

        Label(dlg, text="Mínimo 6 caracteres.", font=(FONT, 8), bg=self.bg_card,
              fg=self.text_sec).grid(row=3, column=0, columnspan=2, sticky=W,
                                     padx=16, pady=(0, 8))

        def guardar():
            clave_actual = actual.get()
            clave_nueva = nueva.get()
            if not clave_actual:
                self._mensaje("showwarning","Error", "Ingrese su contraseña actual.", parent=dlg)
                return
            if clave_nueva != repetir.get():
                self._mensaje("showwarning","Error", "Las contraseñas nuevas no coinciden.", parent=dlg)
                return
            try:
                cambiado = cambiar_password(
                    self.usuario_actual, clave_actual, clave_nueva,
                    usuario=self.usuario_actual,
                )
            except ValueError as e:
                self._mensaje("showwarning","Error", str(e), parent=dlg)
                return
            if not cambiado:
                self._mensaje("showerror","Error", "La contraseña actual no es correcta.", parent=dlg)
                return
            self._mensaje("showinfo","Listo", "Contraseña actualizada correctamente.", parent=dlg)
            dlg.destroy()

        barra = Frame(dlg, bg=self.bg_card)
        barra.grid(row=4, column=0, columnspan=2, sticky=EW, padx=16, pady=(8, 16))
        Button(barra, text="Guardar", font=(FONT, 10), bg=self.success, fg="white",
               activebackground=self.success_hover, relief="flat", borderwidth=0,
               cursor="hand2", command=guardar).pack(side=LEFT, ipady=4, ipadx=8)
        Button(barra, text="Cancelar", font=(FONT, 10), bg=self.text_sec, fg="white",
               relief="flat", borderwidth=0, cursor="hand2",
               command=dlg.destroy).pack(side=LEFT, padx=(8, 0), ipady=4, ipadx=8)
        dlg.bind("<Return>", lambda e: guardar())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        actual.focus_set()
        dlg.wait_window()

    def _puede(self, permiso):
        return ROLES.get(self.usuario_rol, {}).get(permiso, False)

    def _permiso_formulario(self, editando=False):
        return "modificar" if editando else "crear"

    def _formulario_permitido(self, editando=False):
        return self._sesion_valida() and self._puede(self._permiso_formulario(editando))

    def _recargar_formulario_tras_catalogos(self):
        if not getattr(self, "_formulario_activo", False):
            return
        if getattr(self, "_formulario_dirty", False):
            return
        cedula = getattr(self, "editando_cedula", None)
        if cedula:
            funcionario = next(
                (f for f in cargar_funcionarios(incluir_inactivos=True)
                 if f.cedula == cedula), None)
            if funcionario is not None:
                self.mostrar_registrar_usuario(funcionario=funcionario)
        else:
            self.mostrar_registrar_usuario()

    def _sesion_valida(self):
        return bool(self.usuario_actual) and self.usuario_rol in ROLES

    def mostrar_panel_acciones(self):
        panel = Frame(self.pagina_principal, bg=self.sidebar_bg, width=220, highlightthickness=0)
        panel.pack(side=LEFT, fill=Y)
        panel.pack_propagate(False)

        # Header con logo institucional (o escudo como respaldo)
        header = Frame(panel, bg=self.sidebar_bg)
        header.pack(fill=X, pady=(22, 0))
        if self._logo_sidebar_photo is not None:
            Label(header, image=self._logo_sidebar_photo, bg=self.sidebar_bg,
                  bd=0, highlightthickness=0).pack()
        else:
            Label(header, text="\U0001f6e1", font=(FONT, 20),
                  bg=self.sidebar_bg, fg=self.accent).pack()
        Label(header, text="Bienestar Social", font=(FONT, 13, "bold"),
              bg=self.sidebar_bg, fg="white").pack(pady=(2, 12))

        # User info card
        user_card = Frame(panel, bg=self.sidebar_active, highlightbackground=self.accent, highlightthickness=1)
        user_card.pack(fill=X, padx=12, pady=(0, 14), ipady=6)
        Label(user_card, text=f"{self.usuario_actual}", font=(FONT, 12, "bold"),
              bg=self.sidebar_active, fg="white").pack(pady=(6, 1))
        Label(user_card, text=f"Rol: {self.usuario_rol}", font=(FONT, 9),
              bg=self.sidebar_active, fg="#c7d6ea").pack(pady=(0, 2))
        if not es_usuario_protegido(self.usuario_actual):
            Button(user_card, text="Cambiar contraseña", font=(FONT, 8),
                   bg=self.sidebar_active, fg=self.accent,
                   activebackground=self.sidebar_active, activeforeground="white",
                   relief="flat", borderwidth=0, cursor="hand2",
                   command=self.cambiar_contrasena).pack(pady=(0, 6))

        # Separator
        Frame(panel, bg=self.sep, height=1).pack(fill=X, padx=15, pady=(0, 8))

        activa = getattr(self, "_seccion_activa", "inicio")

        def make_btn(text, cmd, icon="", seccion=None):
            es_activa = seccion is not None and seccion == activa
            b = Button(
                panel,
                text=f"  {icon}   {text}" if icon else f"  {text}",
                font=(FONT, 10, "bold" if es_activa else "normal"),
                bg=self.sidebar_active if es_activa else self.sidebar_bg,
                fg=self.accent if es_activa else self.sidebar_text,
                activebackground=self.sidebar_active, activeforeground=self.accent,
                relief="flat", borderwidth=0, highlightthickness=0,
                cursor="hand2", anchor=W, command=cmd,
            )
            b.pack(fill=X, padx=10, pady=2, ipady=8)

            def _entrar(_=None):
                b.configure(bg=self.sidebar_active, fg=self.accent)

            def _salir(_=None):
                if es_activa:
                    b.configure(bg=self.sidebar_active, fg=self.accent)
                else:
                    b.configure(bg=self.sidebar_bg, fg=self.sidebar_text)

            b.bind("<Enter>", _entrar)
            b.bind("<Leave>", _salir)
            return b

        make_btn("Inicio", self._ir_inicio, "\u2302", "inicio")
        Frame(panel, bg=self.sep, height=1).pack(fill=X, padx=15, pady=8)
        make_btn("Ayuda", lambda: self._navegar_seguro(self.mostrar_ayuda), "?", "ayuda")
        if self.usuario_rol == "admin":
            Frame(panel, bg=self.sep, height=1).pack(fill=X, padx=15, pady=8)
            make_btn("Gestionar Usuarios", self.gestionar_usuarios, "\u2630")
        if self.usuario_rol in ("admin", "subadmin"):
            if self.usuario_rol == "subadmin":
                Frame(panel, bg=self.sep, height=1).pack(fill=X, padx=15, pady=8)
            make_btn("Ver Auditor\u00eda", self.ver_auditoria, "\u25a4")
            make_btn("Cat\u00e1logos", self.abrir_catalogos, "\u25a6")

        # Logout at bottom
        Frame(panel, bg=self.sep, height=1).pack(fill=X, padx=15, pady=8)
        logout_btn = Button(panel, text="  \u2715   Cerrar Sesi\u00f3n",
                            font=(FONT, 10, "bold"), fg="white",
                            bg=self.danger, activebackground=self.danger_hover,
                            activeforeground="white", relief="flat",
                            borderwidth=0, highlightthickness=0, cursor="hand2", anchor=W,
                            command=self.cerrar_sesion)
        logout_btn.pack(side=BOTTOM, fill=X, padx=10, pady=15, ipady=8)

    def mostrar_ayuda(self):
        self._seccion_activa = "ayuda"
        self._formulario_activo = False
        self.limpiar_panel_principal()
        self.pagina_principal = Frame(self.panel_principal, bg=self.bg)
        self.pagina_principal.pack(fill=BOTH, expand=True)

        self.mostrar_panel_acciones()

        content = Frame(self.pagina_principal, bg=self.bg)
        content.pack(side=LEFT, fill=BOTH, expand=True, padx=20, pady=20)

        self._encabezado_pagina(
            content, "Ayuda", "Manual de uso del sistema",
            pady=(0, 10), ruta=["Inicio", "Ayuda"],
        )

        cuerpo = Frame(content, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        cuerpo.pack(fill=BOTH, expand=True)

        canvas = Canvas(cuerpo, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(cuerpo, orient=VERTICAL, command=canvas.yview)
        scroll_frame = Frame(canvas, bg=self.bg_card)

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor=NW)
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._ayuda_canvas = canvas
        self._ayuda_scroll_frame = scroll_frame

        xpad = 25
        parrafos = []

        def ajustar_ancho(event):
            canvas.itemconfig(win_id, width=event.width)
            ancho = max(300, event.width - (2 * xpad) - 10)
            for etiqueta in parrafos:
                etiqueta.configure(wraplength=ancho)

        canvas.bind("<Configure>", ajustar_ancho)

        def titulo(texto, size=16, pady=(20, 5)):
            Label(scroll_frame, text=texto, font=(FONT, size, "bold"),
                  bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=xpad, pady=pady)
            Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=xpad)

        def subtitulo(texto):
            Label(scroll_frame, text=texto, font=(FONT, 12, "bold"),
                  bg=self.bg_card, fg=self.text).pack(anchor=W, padx=xpad, pady=(12, 3))

        def parrafo(texto):
            etiqueta = Label(scroll_frame, text=texto, font=(FONT, 10),
                             wraplength=600, justify=LEFT,
                             bg=self.bg_card, fg=self.text)
            etiqueta.pack(anchor=W, padx=xpad, pady=(0, 6))
            parrafos.append(etiqueta)

        subtitulo("Secciones del Programa")
        parrafo("Inicio: Pantalla principal que lista todos los funcionarios registrados. "
                "Permite buscar, filtrar inactivos y acceder a las acciones de cada registro (Ver, Editar, Desactivar, Restaurar).")
        parrafo("Nuevo Funcionario: Formulario con 6 pestañas: Personales, Laborales, Plan Vivienda, "
                "Estado Vivienda, Familiares y Balance. Los campos obligatorios se marcan con un asterisco "
                "rojo (*) y los condicionales con dos asteriscos dorados (**). Antes de guardar se validan "
                "los campos obligatorios; si falta o es inválido algún dato, se muestra un solo aviso con la "
                "lista completa.")
        parrafo("Ver Datos: Muestra la ficha completa de un funcionario con toda su información en detalle. "
                "Desde ahí se puede imprimir, exportar a PDF, guardar TXT, editar o desactivar.")
        parrafo("Catálogos (Admin/SubAdmin): Permite agregar o eliminar valores de estado civil, jerarquía, "
                "lugar de servicio, parentesco, nivel educativo, profesión, condición de vivienda, municipios y pueblos.")
        parrafo("Gestionar Usuarios (Admin): Panel para administrar las cuentas de usuario del sistema. "
                "Permite agregar y eliminar usuarios.")
        parrafo("Ver Auditoría (Admin/SubAdmin): Registro cronológico de todas las acciones realizadas en el sistema "
                "(creaciones, modificaciones, desactivaciones) con fecha, usuario y detalle.")

        subtitulo("Validaciones y Edad")
        parrafo("Edad del funcionario: se calcula automáticamente desde la fecha de nacimiento. "
                "El sistema no permite guardar registros con edad menor de 17 años.")
        parrafo("Edad familiar: es opcional. Si se completa, debe ser un número entero entre 1 y 120 años.")
        parrafo("La fecha de nacimiento es obligatoria y no puede ser futura.")

        subtitulo("Roles de Usuario")
        parrafo("Cada usuario tiene un rol que determina lo que puede hacer dentro del sistema:")

        roles_info = [
            ("Visor (viewer)", "Solo puede ver la información. No puede crear, modificar ni eliminar registros."),
            ("Editor (editor)", "Puede ver y crear nuevos funcionarios. No puede modificar ni eliminar."),
            ("Modificador (modifier)", "Puede ver, crear y modificar funcionarios. No puede eliminar."),
            ("SubAdmin (subadmin)", "Puede ver, crear, modificar, desactivar y restaurar funcionarios. "
             "También puede ver la auditoría y gestionar catálogos. No gestiona usuarios."),
            ("Admin (admin)", "Acceso total. Además de las funciones de SubAdmin, puede gestionar usuarios."),
        ]
        for rol, desc in roles_info:
            Label(scroll_frame, text=f"  \u2022 {rol}", font=(FONT, 10, "bold"),
                  bg=self.bg_card, fg=self.text).pack(anchor=W, padx=xpad, pady=(6, 1))
            parrafo(f"    {desc}")

        subtitulo("Usuarios del Sistema")
        parrafo("Las cuentas iniciales se crean en el primer inicio del programa. "
                "Por seguridad, las contraseñas no se muestran en esta ayuda; "
                "solicite sus credenciales al administrador del sistema. "
                "Las cuentas base son fijas: no se pueden eliminar ni cambiar su "
                "contraseña. Para uso diario, cree un usuario propio desde "
                "Gestionar Usuarios.")

        subtitulo("Funcionalidades Adicionales")
        parrafo("Imprimir / Exportar: Desde la ficha de un funcionario puede imprimir directamente, "
                "exportar a PDF o guardar un archivo de texto con los datos.")
        parrafo("Filtro de Inactivos: Marque 'Ver inactivos' en la pantalla principal para mostrar "
                "los funcionarios desactivados y poder restaurarlos.")
        parrafo("Recursos visuales: el logo institucional se muestra en el inicio de sesión y en la barra lateral. "
                "Si existe una foto de fondo para el login, se aplica automáticamente.")
        parrafo("Modo Prueba: Ejecute el programa con la variable DB_MODE=test para usar una base "
                "de datos separada de prueba sin afectar los datos reales.")

        subtitulo("Seguridad")
        parrafo("Todas las acciones quedan registradas en el módulo de Auditoría. "
                "Las eliminaciones son lógicas (desactivación), por lo que los datos no se pierden.")

        Label(scroll_frame, text="", bg=self.bg_card).pack(pady=20)

    def mostrar_pagina_principal(self):
        if not self._sesion_valida():
            self.inicio_sesion()
            return
        self._seccion_activa = "inicio"
        self._formulario_activo = False
        self.limpiar_panel_principal()
        self.pagina_principal = Frame(self.panel_principal, bg=self.bg)
        self.pagina_principal.pack(fill=BOTH, expand=True)

        self.mostrar_panel_acciones()

        content = Frame(self.pagina_principal, bg=self.bg)
        content.pack(side=LEFT, fill=BOTH, expand=True, padx=20, pady=20)

        self._encabezado_pagina(
            content, "Funcionarios Registrados", "Gestione los funcionarios del sistema",
            pady=(0, 15), ruta=["Inicio", "Funcionarios"],
        )

        bar = Frame(content, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        bar.pack(fill=X, pady=(0, 15))

        if self._puede("crear"):
            self._boton(bar, "Nuevo Funcionario", self.mostrar_registrar_usuario,
                        "accent", icon="＋",
                        font=(FONT, 10, "bold")).pack(side=LEFT, padx=10, pady=8, ipady=5)

        Label(bar, text="Buscar:", font=(FONT, 10), bg=self.bg_card, fg=self.text).pack(side=LEFT, padx=(20, 5))
        self.input_busqueda = Entry(bar, font=(FONT, 10), relief="solid", borderwidth=1,
                                    highlightbackground=self.border, highlightthickness=1, highlightcolor=self.accent)
        self.input_busqueda.pack(side=LEFT, ipady=3, ipadx=3)
        self.input_busqueda.bind("<Return>", lambda e: self.buscar_funcionario())
        self.input_busqueda.bind("<KeyRelease>", self._programar_busqueda)

        self._boton(bar, "Buscar", self.buscar_funcionario,
                    "primary", icon="◎").pack(side=LEFT, padx=5, pady=8, ipady=4)

        self.mostrar_inactivos_var = IntVar(value=1 if self.mostrar_inactivos else 0)
        Checkbutton(bar, text="Ver inactivos", font=(FONT, 9), variable=self.mostrar_inactivos_var,
                    bg=self.bg_card, fg=self.text, activebackground=self.bg_card,
                    activeforeground=self.primary, selectcolor=self.bg_card,
                    command=self.toggle_inactivos).pack(side=RIGHT, padx=10)

        # Action bar
        action_bar = Frame(content, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        action_bar.pack(fill=X, pady=(0, 10))

        self.btn_ver = self._boton(action_bar, "Ver Datos", self.ver_funcionario,
                                   "primary", icon="▤")
        self.btn_ver.pack(side=LEFT, padx=5, pady=5, ipady=5)
        self.btn_editar = None
        self.btn_desactivar = None
        self.btn_restaurar = None
        if self._puede("modificar"):
            self.btn_editar = self._boton(action_bar, "Editar", self.editar_funcionario,
                                          "accent", icon="✎")
            self.btn_editar.pack(side=LEFT, padx=5, pady=5, ipady=5)
        if self._puede("eliminar"):
            self.btn_desactivar = self._boton(action_bar, "Desactivar", self.desactivar_funcionario,
                                              "danger", icon="⊘")
            self.btn_desactivar.pack(side=LEFT, padx=5, pady=5, ipady=5)
        if self.usuario_rol in ("admin", "subadmin"):
            self.btn_restaurar = self._boton(action_bar, "Restaurar", self.restaurar_funcionario,
                                             "success", icon="↻")
            self.btn_restaurar.pack(side=LEFT, padx=5, pady=5, ipady=5)
        self.label_resultados = Label(action_bar, text="", font=(FONT, 9),
                                      bg=self.bg_card, fg=self.text_sec)
        self.label_resultados.pack(side=RIGHT, padx=10)

        # Treeview
        tree_frame = Frame(content, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        tree_frame.pack(fill=BOTH, expand=True)

        columns = ("Cédula", "Nombre", "Apellido", "Edad", "Teléfono")
        self.tree = self._crear_tabla(
            tree_frame, columns,
            titulos={"Cédula": "Cédula", "Teléfono": "Teléfono"},
            anchos={"Cédula": 120, "Nombre": 180, "Apellido": 180,
                    "Edad": 70, "Teléfono": 130},
            height=20, selectmode="browse", padx=5, pady=5,
        )
        self.tree.column("Cédula", anchor=CENTER)
        self.tree.column("Edad", anchor=CENTER)
        self.tree.column("Teléfono", anchor=CENTER)
        self.tree._vacio.config(text="No hay funcionarios para mostrar")

        self.tree.tag_configure("even", background=self.row_even)
        self.tree.tag_configure("odd", background=self.row_odd)
        self.tree.tag_configure("inactivo", background="#fbe4e6", foreground="#9aa6b8")
        self.tree.bind("<Double-1>", lambda e: self.ver_funcionario())
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._actualizar_acciones())
        if self._puede("eliminar"):
            self.tree.bind("<Delete>", lambda e: self.desactivar_funcionario())

        self._recargar_lista()
        self._actualizar_acciones()

    def cargar_en_tabla(self, filtro=None):
        for row in self.tree.get_children():
            self.tree.delete(row)
        if filtro:
            lista = [f for f in self.funcionarios
                     if (self.mostrar_inactivos or getattr(f, "activo", 1) == 1)
                     and self._coincide_busqueda(f, filtro)]
        else:
            lista = [f for f in self.funcionarios
                     if self.mostrar_inactivos or getattr(f, "activo", 1) == 1]
        for i, f in enumerate(lista):
            tag = "inactivo" if getattr(f, "activo", 1) == 0 else ("even" if i % 2 == 0 else "odd")
            nombre = f.nombre or ""; apellido = f.apellido or ""; cedula = f.cedula or ""
            edad = f.edad or ""; telefono = self._telefono_completo(f)
            self.tree.insert("", END, iid=cedula,
                             values=(self._cedula_visible(cedula), nombre, apellido, edad, telefono),
                             tags=(tag,))
        self._actualizar_vacio(self.tree, len(lista))
        if hasattr(self, "label_resultados"):
            plural = "s" if len(lista) != 1 else ""
            self.label_resultados.config(text=f"{len(lista)} funcionario{plural}")
        self._actualizar_acciones()

    def _programar_busqueda(self, event=None):
        if getattr(event, "keysym", None) == "Escape":
            self._cancelar_busqueda_programada()
            if hasattr(self, "input_busqueda"):
                self.input_busqueda.delete(0, END)
            self._recargar_lista(filtro=None)
            return
        self._cancelar_busqueda_programada()
        self._busqueda_after = self.root.after(180, self.buscar_funcionario)

    def _actualizar_acciones(self):
        if not hasattr(self, "tree"):
            return
        seleccion = self.tree.selection()
        cedula = seleccion[0] if seleccion else None
        func = None
        if cedula is not None:
            func = next((f for f in getattr(self, "funcionarios", [])
                         if f.cedula == cedula), None)
        activo = bool(getattr(func, "activo", 1)) if func is not None else False
        estados = (
            (getattr(self, "btn_ver", None), func is not None),
            (getattr(self, "btn_editar", None), func is not None and activo),
            (getattr(self, "btn_desactivar", None), func is not None and activo),
            (getattr(self, "btn_restaurar", None), func is not None and not activo),
        )
        for boton, habilitado in estados:
            if boton is None:
                continue
            try:
                if habilitado:
                    bg, hover = getattr(boton, "_variante", (self.primary, self.primary_hover))
                    boton.configure(state=NORMAL, bg=bg, fg=getattr(boton, "_fg", "white"),
                                    activebackground=hover, cursor="hand2")
                else:
                    boton.configure(state=DISABLED, bg="#d9dee7", fg="#8a95a6",
                                    activebackground="#d9dee7", disabledforeground="#8a95a6",
                                    cursor="arrow")
            except Exception:
                pass

    def _cedula_visible(self, cedula):
        valor = str(cedula or "").strip()
        if not valor or "-" in valor or not valor.isdigit():
            return valor
        return f"V-{valor}"

    def _coincide_busqueda(self, func, filtro):
        texto = (filtro or "").strip().lower()
        if not texto:
            return True
        cedula = str(getattr(func, "cedula", "") or "")
        visible = self._cedula_visible(cedula)
        if texto in (getattr(func, "nombre", "") or "").lower():
            return True
        if texto in (getattr(func, "apellido", "") or "").lower():
            return True
        if texto in cedula.lower() or texto in visible.lower():
            return True
        digitos = solo_digitos(texto)
        return bool(digitos) and solo_digitos(visible).startswith(digitos)

    def _recargar_lista(self, filtro=None):
        self.funcionarios = cargar_funcionarios(incluir_inactivos=True)
        if filtro is None and hasattr(self, "input_busqueda"):
            filtro = self.input_busqueda.get().strip()
        self.cargar_en_tabla(filtro=filtro or None)

    def toggle_inactivos(self):
        self.mostrar_inactivos = bool(self.mostrar_inactivos_var.get())
        self._recargar_lista()

    def buscar_funcionario(self):
        if not hasattr(self, "input_busqueda"):
            return
        try:
            if not self.input_busqueda.winfo_exists():
                return
        except Exception:
            return
        texto = self.input_busqueda.get().strip()
        self._recargar_lista(filtro=texto or None)

    def _telefono_completo(self, func):
        op = (getattr(func, "operadora", "") or "").strip()
        prefijo, abonado = dividir_telefono(getattr(func, "telefono", "") or "")
        if not prefijo and len(op) == 3 and op.isdigit():
            prefijo = op
        if prefijo and abonado:
            return f"{prefijo}-{abonado}"
        return abonado or (getattr(func, "telefono", "") or "")

    def ver_funcionario(self, cedula=None):
        self._formulario_activo = False
        if cedula is None:
            sel = self.tree.selection()
            if not sel: return
            cedula = sel[0]

        self._clear_imprimir_frame()

        for f in self.funcionarios:
            if f.cedula == cedula:
                func = f; break
        else:
            return

        self.limpiar_panel_principal()
        self._seccion_activa = "inicio"
        self.pagina_principal = Frame(self.panel_principal, bg=self.bg)
        self.pagina_principal.pack(fill=BOTH, expand=True)

        self.mostrar_panel_acciones()

        self._imprimir_content = Frame(self.pagina_principal, bg=self.bg)
        self._imprimir_content.pack(side=LEFT, fill=BOTH, expand=True, padx=20, pady=20)

        self._encabezado_pagina(
            self._imprimir_content, "Ficha del Funcionario",
            f"{func.nombre} {func.apellido} \u00b7 {self._cedula_visible(func.cedula)}",
            pady=(0, 10), ruta=["Inicio", "Funcionarios", "Ficha"],
        )

        activo = bool(getattr(func, "activo", 1))
        Label(self._imprimir_content, text="Activo" if activo else "Inactivo",
              font=(FONT, 9, "bold"), bg=self.success if activo else self.danger,
              fg="white", padx=10, pady=3).pack(anchor=W, pady=(0, 8))

        btn_frame = Frame(self._imprimir_content, bg=self.bg)
        btn_frame.pack(fill=X, pady=(0, 10))
        btn_left = Frame(btn_frame, bg=self.bg)
        btn_left.pack(side=LEFT)
        btn_right = Frame(btn_frame, bg=self.bg)
        btn_right.pack(side=RIGHT)

        content = Frame(self._imprimir_content, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        content.pack(fill=BOTH, expand=True)

        canvas = Canvas(content, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(content, orient=VERTICAL, command=canvas.yview)
        scroll_frame = Frame(canvas, bg=self.bg_card)

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor=NW)
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._ficha_canvas = canvas
        self._ficha_scroll_frame = scroll_frame
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win_id, width=e.width))

        Label(scroll_frame, text="Datos Personales", font=(FONT, 16, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(20, 5))
        Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 10))

        fields = [
            ("Cédula", self._cedula_visible(func.cedula)),
            ("Nombre", func.nombre),
            ("Apellido", func.apellido),
            ("Fecha de Nacimiento", func.fecha_nacimiento or ""),
            ("Edad", func.edad or ""),
            ("Género", getattr(func, "genero", "") or ""),
            ("Estado Civil", func.estado_civil or ""),
            ("Teléfono", self._telefono_completo(func)),
            ("Peso (kg)", func.peso or ""),
            ("Altura (cm)", func.altura or ""),
        ]
        self._crear_field_grid(scroll_frame, fields)

        if func.residencia_municipio or func.residencia_pueblo or func.residencia:
            Label(scroll_frame, text="Dirección", font=(FONT, 12, "bold"),
                  bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
            Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))
            self._crear_field_grid(scroll_frame, [
                ("Municipio", getattr(func, "residencia_municipio", "") or ""),
                ("Pueblo/Sector", getattr(func, "residencia_pueblo", "") or ""),
                ("Dirección", func.residencia or ""),
            ])

        Label(scroll_frame, text="Datos Laborales", font=(FONT, 12, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
        Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))

        laboral_fields = [
            ("Jerarquia", getattr(func, "jerarquia", "") or ""),
            ("Lugar de Servicio", self._lugar_servicio_visible(
                getattr(func, "lugar_presta_servicio", ""))),
            ("Tiempo de Servicio", getattr(func, "tiempo_servicio", "") or ""),
            ("Salario Mensual (Bs.)", getattr(func, "salario_mensual", "") or ""),
        ]
        self._crear_field_grid(scroll_frame, laboral_fields)

        Label(scroll_frame, text="Plan Vivienda", font=(FONT, 12, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
        Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))

        plan_fields = [
            ("Terreno Propio", getattr(func, "terreno_propio", "") or ""),
            ("Ubicación del Terreno", getattr(func, "ubicacion_terreno", "") or ""),
            ("Condición de Vivienda", getattr(func, "condicion_vivienda", "") or ""),
            ("Necesidad Habitacional", getattr(func, "necesidad_vivienda", "") or ""),
            ("Posee Vivienda", getattr(func, "posee_vivienda", "") or ""),
            ("Organismo Público", getattr(func, "organismo_publico", "") or ""),
            ("Especifique Organismo Público", getattr(func, "organismo_publico_otro", "") or ""),
            ("Organismo Privado", getattr(func, "organismo_privado", "") or ""),
            ("Especifique Organismo Privado", getattr(func, "organismo_privado_otro", "") or ""),
            ("Gestión Organismo Oficial", getattr(func, "gestion_organismo_oficial", "") or ""),
            ("Fecha de Gestión", getattr(func, "fecha_gestion", "") or ""),
        ]
        self._crear_field_grid(scroll_frame, plan_fields)

        Label(scroll_frame, text="Estado de la Vivienda", font=(FONT, 12, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
        Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))

        estado_fields = [
            ("Tenencia de Tierra", getattr(func, "tenencia_tierra", "") or ""),
            ("Especifique Tenencia", getattr(func, "tenencia_tierra_otra", "") or ""),
            ("Tiempo de Ocupación", getattr(func, "tiempo_ocupacion", "") or ""),
            ("Ambiente de Vivienda", getattr(func, "ambiente_vivienda", "") or ""),
            ("Servicios Disponibles", getattr(func, "servicio_vivienda_disponible", "") or ""),
            ("Materiales de Vivienda", getattr(func, "materiales_vivienda", "") or ""),
            ("Servicios de la Comunidad", getattr(func, "servicio_comunidad", "") or ""),
        ]
        self._crear_field_grid(scroll_frame, estado_fields)

        Label(scroll_frame, text="Balance Socio-Económico Familiar", font=(FONT, 12, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
        Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))

        bal_fields = [
            ("Ingreso del Trabajador", getattr(func, "ingreso_trabajador", "0") or "0"),
            ("Ingreso Familiar (adicional)", getattr(func, "ingreso_familiar_adicional", "0") or "0"),
            ("Total Ingreso Familiar (calculado)", getattr(func, "total_ingreso_familiar", "0") or "0"),
            ("Egreso del Grupo Familiar (suma rubros)", getattr(func, "egreso_grupo_familiar", "0") or "0"),
            ("Disponibilidad Económica (calculada)", getattr(func, "disponibilidad_economica", "0") or "0"),
        ]
        self._crear_field_grid(scroll_frame, bal_fields)

        egresos = getattr(func, "egresos_mensuales", None)
        if egresos is None:
            egresos = cargar_egresos(func.cedula)
        if egresos:
            Label(scroll_frame, text="Distribución del Ingreso Real Familiar", font=(FONT, 10, "bold"),
                  bg=self.bg_card, fg=self.text).pack(anchor=W, padx=25, pady=(8, 4))
            for e in egresos:
                monto = e.get("monto", "0")
                obs = e.get("observacion", "")
                txt = f"{e.get('rubro', '')}: {monto}" + (f"  ({obs})" if obs else "")
                Label(scroll_frame, text=txt, font=(FONT, 9),
                      bg=self.bg_card, fg=self.text, anchor=W).pack(anchor=W, padx=35, pady=1)

        if func.grupo_familiar:
            Label(scroll_frame, text="Grupo Familiar", font=(FONT, 12, "bold"),
                  bg=self.bg_card, fg=self.primary).pack(anchor=W, padx=20, pady=(12, 5))
            Frame(scroll_frame, bg=self.border, height=1).pack(fill=X, padx=20, pady=(0, 8))
            for i, fam in enumerate(func.grupo_familiar):
                Label(scroll_frame, text=f"Familiar {i+1}", font=(FONT, 10, "bold"),
                      bg=self.bg_card, fg=self.text).pack(anchor=W, padx=25, pady=(6, 0))
                self._crear_field_grid(scroll_frame, [
                    ("Nombre Completo", f"{fam.nombre or ''} {fam.apellido or ''}"),
                    ("Parentesco", fam.parentesco or ""),
                    ("Edad", fam.edad or ""),
                    ("Género", fam.genero or ""),
                    ("Estado Civil", fam.estado_civil or ""),
                    ("Nivel Educación", fam.nivel_educacion or ""),
                    ("Profesión/Oficio", fam.profesion_oficio or ""),
                    ("Lugar de Trabajo", fam.lugar_trabajo or ""),
                    ("Ingreso Mensual (Bs.)", self._monto_ficha(fam.ingreso_mensual)),
                    ("Observación", fam.observacion or ""),
                ])

        Label(scroll_frame, text="", bg=self.bg_card).pack(pady=10)

        self._boton(btn_left, "Imprimir Ficha", lambda: self.imprimir_ficha(func),
                    "primary", icon="⎙").pack(side=LEFT, padx=5, ipady=5)
        if self._puede("modificar") and activo:
            self._boton(btn_left, "Editar", lambda: self.editar_funcionario(cedula),
                        "warning", icon="✎").pack(side=LEFT, padx=5, ipady=5)
        if self._puede("eliminar") and activo:
            self._boton(btn_left, "Desactivar", lambda: self.desactivar_funcionario(cedula, self._imprimir_content),
                        "danger", icon="⊘").pack(side=LEFT, padx=5, ipady=5)
        if self.usuario_rol in ("admin", "subadmin") and not activo:
            self._boton(btn_left, "Restaurar", lambda: self.restaurar_funcionario(cedula, self._imprimir_content),
                        "success", icon="↻").pack(side=LEFT, padx=5, ipady=5)
        self._boton(btn_right, "Volver", self.mostrar_pagina_principal,
                    "muted", icon="←").pack(side=RIGHT, padx=5, ipady=5)

    def _clear_imprimir_frame(self):
        if hasattr(self, '_imprimir_content') and self._imprimir_content:
            try:
                self._imprimir_content.destroy()
            except: pass
        self._imprimir_content = None

    def _crear_field_grid(self, parent, fields):
        frame = Frame(parent, bg=self.bg_card)
        frame.pack(fill=X, padx=20)
        frame.columnconfigure(0, weight=1, uniform="ficha")
        frame.columnconfigure(1, weight=1, uniform="ficha")
        for i, (etiqueta, valor) in enumerate(fields):
            fila, columna = divmod(i, 2)
            card = Frame(frame, bg=self.bg_card, highlightbackground=self.border,
                         highlightthickness=1)
            padx = (0, 8) if columna == 0 else (8, 0)
            card.grid(row=fila, column=columna, sticky="nsew", padx=padx, pady=4)
            Label(card, text=etiqueta, font=(FONT, 8, "bold"),
                  bg=self.bg_card, fg=self.text_sec, anchor=W).pack(
                      fill=X, padx=10, pady=(7, 1))
            valor_label = Label(card, text=valor if valor else "-", font=(FONT, 10),
                                bg=self.bg_card, fg=self.text, anchor=W, justify=LEFT,
                                wraplength=340)
            valor_label.pack(fill=X, padx=10, pady=(0, 7))

            def ajustar_wrap(event, etiqueta=valor_label):
                etiqueta.configure(wraplength=max(180, event.width - 20))

            card.bind("<Configure>", ajustar_wrap, add="+")


    def _directorio_exportaciones(self):
        ruta = os.path.join(os.path.expanduser("~"), "SistemaPolicia", "exportaciones")
        os.makedirs(ruta, mode=0o700, exist_ok=True)
        try:
            os.chmod(ruta, 0o700)
        except Exception:
            pass
        return ruta

    def _proteger_archivo(self, ruta):
        try:
            if os.name != "nt":
                os.chmod(ruta, 0o600)
        except Exception:
            pass
        return ruta

    def _ruta_exportacion(self, func, extension):
        cedula = "".join(c if c.isalnum() else "_"
                         for c in str(getattr(func, "cedula", "") or "sin_cedula"))
        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        base = f"ficha_{cedula}_{marca}"
        directorio = self._directorio_exportaciones()
        ruta = os.path.join(directorio, f"{base}.{extension}")
        contador = 1
        while os.path.exists(ruta):
            ruta = os.path.join(directorio, f"{base}_{contador}.{extension}")
            contador += 1
        return ruta

    def _abrir_archivo(self, ruta):
        import platform
        import subprocess
        try:
            sistema = platform.system()
            if sistema == "Windows":
                os.startfile(ruta)
            elif sistema == "Darwin":
                subprocess.Popen(["open", ruta])
            else:
                subprocess.Popen(["xdg-open", ruta])
        except Exception:
            pass

    def _monto_ficha(self, valor):
        return self._formatear_monto(valor) or "0.00"

    def _lugar_servicio_visible(self, valor):
        detalle = (valor or "").strip()
        if not detalle:
            return ""
        nombre = lugar_por_detalle(detalle)
        if nombre == detalle:
            return detalle
        return f"{nombre} — {detalle}"

    def _secciones_ficha(self, func):
        secciones = [
            ("Datos Personales", [
                ("Cédula", self._cedula_visible(func.cedula)),
                ("Nombre", func.nombre or ""),
                ("Apellido", func.apellido or ""),
                ("Fecha Nacimiento", func.fecha_nacimiento or ""),
                ("Edad", func.edad or ""),
                ("Género", getattr(func, "genero", "") or ""),
                ("Estado Civil", func.estado_civil or ""),
                ("Teléfono", self._telefono_completo(func)),
                ("Peso (kg)", func.peso or ""),
                ("Altura (cm)", func.altura or ""),
                ("Municipio", getattr(func, "residencia_municipio", "") or ""),
                ("Pueblo/Sector", getattr(func, "residencia_pueblo", "") or ""),
                ("Dirección", func.residencia or ""),
            ]),
            ("Datos Laborales", [
                ("Jerarquia", func.jerarquia or ""),
                ("Lugar Servicio", self._lugar_servicio_visible(
                    func.lugar_presta_servicio)),
                ("Tiempo Servicio", func.tiempo_servicio or ""),
                ("Salario Mensual (Bs.)", self._monto_ficha(func.salario_mensual)),
            ]),
            ("Plan Vivienda", [
                ("Terreno Propio", func.terreno_propio or ""),
                ("Ubicación Terreno", func.ubicacion_terreno or ""),
                ("Condición Vivienda", func.condicion_vivienda or ""),
                ("Necesidad Vivienda", func.necesidad_vivienda or ""),
                ("Posee Vivienda", getattr(func, "posee_vivienda", "") or ""),
                ("Organismo Público", func.organismo_publico or ""),
                ("Especifique Organismo Público", getattr(func, "organismo_publico_otro", "") or ""),
                ("Organismo Privado", func.organismo_privado or ""),
                ("Especifique Organismo Privado", getattr(func, "organismo_privado_otro", "") or ""),
                ("Gestión Organismo", func.gestion_organismo_oficial or ""),
                ("Fecha Gestión", func.fecha_gestion or ""),
            ]),
            ("Estado Vivienda", [
                ("Tenencia Tierra", func.tenencia_tierra or ""),
                ("Especifique Tenencia", getattr(func, "tenencia_tierra_otra", "") or ""),
                ("Tiempo Ocupación", func.tiempo_ocupacion or ""),
                ("Ambiente", func.ambiente_vivienda or ""),
                ("Servicios", func.servicio_vivienda_disponible or ""),
                ("Materiales", func.materiales_vivienda or ""),
                ("Serv. Comunidad", func.servicio_comunidad or ""),
            ]),
            ("Balance Socio-Económico Familiar", [
                ("Ingreso del Trabajador", self._monto_ficha(getattr(func, "ingreso_trabajador", "0"))),
                ("Ingreso Familiar (adicional)", self._monto_ficha(getattr(func, "ingreso_familiar_adicional", "0"))),
                ("Total Ingreso Familiar", self._monto_ficha(getattr(func, "total_ingreso_familiar", "0"))),
                ("Egreso del Grupo Familiar", self._monto_ficha(getattr(func, "egreso_grupo_familiar", "0"))),
                ("Disponibilidad Económica", self._monto_ficha(getattr(func, "disponibilidad_economica", "0"))),
            ]),
        ]
        egresos = getattr(func, "egresos_mensuales", None)
        if egresos is None:
            egresos = cargar_egresos(func.cedula)
        if egresos:
            secciones.append(("Distribución del Ingreso", [
                (
                    e.get("rubro", "") or "",
                    self._monto_ficha(e.get("monto", "0"))
                    + (f" ({e.get('observacion')})" if e.get("observacion") else ""),
                )
                for e in egresos
            ]))
        if func.grupo_familiar:
            for i, fam in enumerate(func.grupo_familiar, start=1):
                secciones.append((f"Familiar {i}", [
                    ("Nombre", f"{fam.nombre or ''} {fam.apellido or ''}".strip()),
                    ("Parentesco", fam.parentesco or ""),
                    ("Edad", fam.edad or ""),
                    ("Género", fam.genero or ""),
                    ("Estado Civil", fam.estado_civil or ""),
                    ("Nivel Educación", fam.nivel_educacion or ""),
                    ("Profesión", fam.profesion_oficio or ""),
                    ("Lugar Trabajo", fam.lugar_trabajo or ""),
                    ("Ingreso Mensual (Bs.)", fam.ingreso_mensual or ""),
                    ("Observación", getattr(fam, "observacion", "") or ""),
                ]))
        return secciones

    def _lineas_ficha(self, func):
        lineas = [
            "FICHA DE FUNCIONARIO",
            "=" * 40,
            (
                f"Cédula: {self._cedula_visible(func.cedula)} | "
                f"Nombre: {func.nombre or ''} {func.apellido or ''}"
            ).strip(),
        ]
        for titulo, campos in self._secciones_ficha(func):
            lineas.append("")
            lineas.append(titulo.upper())
            for etiqueta, valor in campos:
                lineas.append(f"{etiqueta}: {valor if valor else '-'}")
        return lineas

    def exportar_pdf_ficha(self, func):
        try:
            from fpdf import FPDF
        except ImportError:
            self._mensaje("showerror","Error", "Falta instalar fpdf2. Ejecute: pip install fpdf2",
                                 parent=self.root)
            return None
        try:
            import platform
            pdf = FPDF()
            pdf.add_page()
            pdf.set_auto_page_break(auto=True, margin=15)
            fuente = "Courier"
            try:
                ruta_fuente = None
                if platform.system() == "Windows":
                    ruta_fuente = "C:\\Windows\\Fonts\\arial.ttf"
                elif platform.system() == "Linux":
                    ruta_fuente = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
                if ruta_fuente and os.path.exists(ruta_fuente):
                    pdf.add_font("CustomFont", "", ruta_fuente)
                    fuente = "CustomFont"
            except Exception:
                fuente = "Courier"
            pdf.set_font(fuente, "", 12)
            pdf.cell(0, 10, f"Ficha de Funcionario - {func.nombre} {func.apellido}",
                     new_x="LMARGIN", new_y="NEXT", align="C")
            pdf.ln(5)
            for titulo, campos in self._secciones_ficha(func):
                pdf.set_font(fuente, "", 11)
                pdf.cell(0, 8, titulo, new_x="LMARGIN", new_y="NEXT")
                for etiqueta, valor in campos:
                    pdf.set_font(fuente, "", 10)
                    pdf.multi_cell(0, 7, f"{etiqueta}: {valor if valor else '-'}",
                                   new_x="LMARGIN", new_y="NEXT")
                pdf.ln(3)
            ruta = self._ruta_exportacion(func, "pdf")
            pdf.output(ruta)
            self._proteger_archivo(ruta)
            self._abrir_archivo(ruta)
            self._mensaje("showinfo","Exportado", f"PDF guardado en:\n{ruta}", parent=self.root)
            return ruta
        except Exception as e:
            self._mensaje("showerror","Error", f"No se pudo generar el PDF:\n{e}", parent=self.root)
            return None

    def guardar_txt_ficha(self, func):
        lineas = self._lineas_ficha(func)
        try:
            ruta = self._ruta_exportacion(func, "txt")
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write("\n".join(lineas))
            self._proteger_archivo(ruta)
            self._abrir_archivo(ruta)
            self._mensaje("showinfo","Exportado", f"TXT guardado en:\n{ruta}", parent=self.root)
            return ruta
        except Exception as e:
            self._mensaje("showerror","Error", f"No se pudo guardar el archivo:\n{e}", parent=self.root)
            return None

    def _cerrar_menu_exportacion(self, menu=None):
        actual = self._menu_exportacion
        objetivo = menu if menu is not None else actual
        if objetivo is not None:
            try:
                objetivo.grab_release()
            except Exception:
                pass
            try:
                objetivo.destroy()
            except Exception:
                pass
        if actual is objetivo:
            self._menu_exportacion = None

    def imprimir_ficha(self, func):
        def imprimir():
            import platform, subprocess, tempfile, threading
            content = "\n".join(self._lineas_ficha(func))
            try:
                tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
                tmp.write(content)
                tmp.close()
                self._proteger_archivo(tmp.name)
                try:
                    if platform.system() == "Windows":
                        proceso = subprocess.Popen(["notepad", "/p", tmp.name])
                    else:
                        proceso = subprocess.Popen(["lpr", tmp.name])
                except Exception:
                    try:
                        os.unlink(tmp.name)
                    except OSError:
                        pass
                    raise

                def limpiar():
                    try:
                        proceso.wait()
                    finally:
                        try:
                            os.unlink(tmp.name)
                        except OSError:
                            pass

                threading.Thread(target=limpiar, daemon=True).start()
            except Exception as e:
                self._mensaje("showerror","Error", f"No se pudo imprimir:\n{e}")

        self._cerrar_menu_exportacion()
        menu = Menu(self.root, tearoff=0, font=(FONT, 10), bg=self.bg_card, fg=self.text, activebackground=self.primary, activeforeground="white")
        self._menu_exportacion = menu
        menu.add_command(label="Imprimir (Sistema)", command=imprimir)
        menu.add_command(label="Exportar PDF", command=lambda: self.exportar_pdf_ficha(func))
        menu.add_command(label="Guardar TXT", command=lambda: self.guardar_txt_ficha(func))
        try:
            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        except Exception:
            self._cerrar_menu_exportacion(menu)
            raise

    def desactivar_funcionario(self, cedula=None, frame_actual=None):
        if not self._puede("eliminar"):
            self._mensaje("showwarning","Permisos", "Su rol no tiene permiso para desactivar registros", parent=self.root)
            return
        if cedula is None:
            sel = self.tree.selection()
            if not sel: return
            cedula = sel[0]
        if self._mensaje("askyesno","Confirmar", "Desea desactivar este funcionario? (quedara oculto pero sus datos se conservan)", parent=self.root):
            eliminar_funcionario(cedula, usuario=self.usuario_actual)
            if frame_actual:
                self.mostrar_pagina_principal()
            else:
                self._recargar_lista()

    def restaurar_funcionario(self, cedula=None, frame_actual=None):
        if not self._puede("eliminar"):
            self._mensaje("showwarning","Permisos", "Su rol no tiene permiso para restaurar registros", parent=self.root)
            return
        if cedula is None:
            sel = self.tree.selection()
            if not sel: return
            cedula = sel[0]
        if self._mensaje("askyesno","Confirmar", "Desea restaurar este funcionario?", parent=self.root):
            restaurar_funcionario(cedula, usuario=self.usuario_actual)
            if frame_actual:
                self.mostrar_pagina_principal()
            else:
                self._recargar_lista()

    def mostrar_registrar_usuario(self, funcionario=None):
        if not self._formulario_permitido(editando=bool(funcionario)):
            self._mensaje("showwarning",
                "Permisos", "Su rol no tiene permiso para usar este formulario",
                parent=self.root)
            return
        self._seccion_activa = "nuevo"
        self._formulario_activo = True
        self._formulario_dirty = False
        self.editando_cedula = funcionario.cedula if funcionario else None
        self.limpiar_panel_principal()
        self.pagina_principal = Frame(self.panel_principal, bg=self.bg)
        self.pagina_principal.pack(fill=BOTH, expand=True)

        self.mostrar_panel_acciones()

        content = Frame(self.pagina_principal, bg=self.bg)
        content.pack(side=LEFT, fill=BOTH, expand=True, padx=20, pady=20)

        if funcionario:
            titulo = f"Editar Funcionario: {funcionario.nombre} {funcionario.apellido}"
            subtitulo = "Modifique los datos del funcionario"
        else:
            titulo = "Registrar Funcionario"
            subtitulo = "Complete todos los datos del funcionario"

        self._encabezado_pagina(content, titulo, subtitulo, pady=(0, 10),
                                ruta=["Inicio", "Funcionarios", titulo.split(":")[0]])

        nota = Frame(content, bg="#fff8e6", highlightbackground=self.accent, highlightthickness=1)
        nota.pack(fill=X, pady=(0, 12))
        Label(nota, text="*", font=(FONT, 12, "bold"), bg="#fff8e6",
              fg=self.danger).pack(side=LEFT, padx=(10, 4), pady=5)
        Label(nota, text="Campos obligatorios", font=(FONT, 9),
              bg="#fff8e6", fg=self.text).pack(side=LEFT)
        Label(nota, text="**", font=(FONT, 11, "bold"), bg="#fff8e6",
              fg=self.accent).pack(side=LEFT, padx=(14, 4))
        Label(nota, text="Obligatorio según la opción seleccionada", font=(FONT, 9),
              bg="#fff8e6", fg=self.text).pack(side=LEFT)
        Label(nota, text="Sin marca: opcional", font=(FONT, 9),
              bg="#fff8e6", fg=self.text_sec).pack(side=LEFT, padx=(14, 10))

        footer = Frame(content, bg=self.bg)
        footer.pack(side=BOTTOM, fill=X, pady=(10, 0))
        Frame(footer, bg=self.border, height=1).pack(fill=X, pady=(0, 8))
        acciones = Frame(footer, bg=self.bg)
        acciones.pack(fill=X)

        notebook = ttk.Notebook(content, height=360)
        notebook.pack(fill=BOTH, expand=True)
        self.notebook = notebook

        self.tab_personales = Frame(notebook, bg=self.bg_card)
        self.tab_laborales = Frame(notebook, bg=self.bg_card)
        self.tab_vivienda_plan = Frame(notebook, bg=self.bg_card)
        self.tab_vivienda_estado = Frame(notebook, bg=self.bg_card)
        self.tab_familiares = Frame(notebook, bg=self.bg_card)
        self.tab_balance = Frame(notebook, bg=self.bg_card)

        notebook.add(self.tab_personales, text="Personales")
        notebook.add(self.tab_laborales, text="Laborales")
        notebook.add(self.tab_vivienda_plan, text="Plan Vivienda")
        notebook.add(self.tab_vivienda_estado, text="Estado Vivienda")
        notebook.add(self.tab_familiares, text="Familiares")
        notebook.add(self.tab_balance, text="Balance")

        self._crear_tab_personales()
        self._crear_tab_laborales()
        self._crear_tab_plan_vivienda()
        self._crear_tab_estado_vivienda()
        self._crear_tab_familiares()
        self._crear_tab_balance()

        self._boton(acciones, "Limpiar Campos", self.limpiar_campos,
                    "warning", icon="⌫").pack(side=LEFT, padx=(0, 6), ipady=3)
        self._boton(acciones, "Cancelar", self._cancelar_formulario,
                    "muted", icon="✕").pack(side=LEFT, ipady=3)
        Label(acciones, text="Ctrl+S guardar   ·   Esc cancelar",
              font=(FONT, 9), bg=self.bg, fg=self.text_sec).pack(side=LEFT, padx=12)
        self._boton(acciones, "Guardar Funcionario", self.guardar_funcionario,
                    "success", icon="✓",
                    font=(FONT, 10, "bold")).pack(side=RIGHT, ipady=3)

        self._instalar_deteccion_cambios()

    def _edad_desde_fecha_nacimiento(self, valor):
        try:
            d, m, a = str(valor or "").strip().split("/")
            nac = date(int(a), int(m), int(d))
            hoy = date.today()
            return hoy.year - nac.year - ((hoy.month, hoy.day) < (nac.month, nac.day))
        except Exception:
            return None

    def _calcular_edad(self, event=None):
        edad = self._edad_desde_fecha_nacimiento(self.input_fecha_nacimiento.get())
        if edad is None:
            return
        self.input_edad.config(state=NORMAL)
        self.input_edad.delete(0, END)
        self.input_edad.insert(0, str(edad))
        self.input_edad.config(state="readonly")

    def _crear_date_picker(self, parent, on_change=None, width=None):
        frame = Frame(parent, bg=self.bg_card)
        var = StringVar(master=frame)
        habilitado = {"valor": True}

        opciones = {"width": width} if width is not None else {}
        entry = ttk.Entry(frame, textvariable=var, font=(FONT, 11), state="readonly",
                          style="TEntry", takefocus=0, cursor="hand2", **opciones)
        if width is None:
            entry.pack(side=LEFT, fill=X, expand=True, ipady=2)
        else:
            entry.pack(side=LEFT, ipady=2)

        boton = Button(frame, text="...", font=(FONT, 10, "bold"), bg=self.accent, fg=self.primary,
                       activebackground=self.accent_hover, relief="flat", borderwidth=0,
                       cursor="hand2")
        boton.pack(side=LEFT, padx=(4, 0), ipady=3, ipadx=6)

        meses = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                 "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

        def get_val():
            return var.get()

        def set_val(val, disparar=False):
            s = str(val or "").strip()
            if not s:
                var.set("")
                return
            fecha = None
            for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
                try:
                    fecha = datetime.strptime(s, formato).date()
                    break
                except ValueError:
                    continue
            if fecha is None or fecha > date.today():
                var.set("")
                self._mensaje("showwarning", "Fecha no válida",
                              f"No se pudo cargar la fecha '{s}'. Use DD/MM/AAAA y una fecha no futura.",
                              parent=self.root)
                return
            var.set(f"{fecha.day:02d}/{fecha.month:02d}/{fecha.year:04d}")
            if disparar:
                self._marcar_dirty()
                if on_change:
                    on_change()

        def abrir():
            if not habilitado["valor"]:
                return
            hoy = date.today()
            base = var.get()
            sel = hoy
            if "/" in base:
                try:
                    dd, mm, aa = [int(x) for x in base.split("/")]
                    sel = date(aa, mm, dd)
                except Exception:
                    sel = hoy
            estado = {"anio": sel.year, "mes": sel.month}

            top = Toplevel(self.root)
            top.title("Seleccionar fecha")
            top.transient(self.root)
            top.resizable(False, False)
            top.configure(bg=self.bg_card)

            cab = Frame(top, bg=self.bg_card)
            cab.pack(fill=X, padx=10, pady=(10, 4))
            Button(cab, text="<", font=(FONT, 10, "bold"), bg=self.bg_card, fg=self.text,
                   relief="flat", borderwidth=0, cursor="hand2",
                   command=lambda: mover(-1)).pack(side=LEFT, padx=2)
            lbl = Label(cab, text="", font=(FONT, 11, "bold"), bg=self.bg_card, fg=self.text)
            lbl.pack(side=LEFT, expand=True)
            Button(cab, text=">", font=(FONT, 10, "bold"), bg=self.bg_card, fg=self.text,
                   relief="flat", borderwidth=0, cursor="hand2",
                   command=lambda: mover(1)).pack(side=RIGHT, padx=2)

            yrow = Frame(top, bg=self.bg_card)
            yrow.pack(fill=X, padx=10, pady=(0, 6))
            Label(yrow, text="Año:", font=(FONT, 10), bg=self.bg_card, fg=self.text).pack(side=LEFT)
            spin = Spinbox(yrow, from_=1900, to=hoy.year, width=6, font=(FONT, 10),
                           relief="solid", borderwidth=1)
            spin.pack(side=LEFT, padx=(4, 0))

            grid = Frame(top, bg=self.bg_card)
            grid.pack(padx=10, pady=(0, 6))

            def elegir(dia):
                set_val(f"{dia:02d}/{estado['mes']:02d}/{estado['anio']}", disparar=True)
                top.destroy()

            def render():
                lbl.config(text=f"{meses[estado['mes']]} {estado['anio']}")
                spin.delete(0, END)
                spin.insert(0, str(estado["anio"]))
                for w in grid.winfo_children():
                    w.destroy()
                for i, nombre in enumerate(["Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"]):
                    Label(grid, text=nombre, font=(FONT, 9, "bold"), bg=self.bg_card,
                          fg=self.text_sec, width=3).grid(row=0, column=i, padx=1, pady=1)
                cal = calendar.Calendar(firstweekday=0)
                for r, semana in enumerate(cal.monthdayscalendar(estado["anio"], estado["mes"]), start=1):
                    for c, dia in enumerate(semana):
                        if dia == 0:
                            Label(grid, text="", bg=self.bg_card, width=3).grid(row=r, column=c)
                            continue
                        fecha = date(estado["anio"], estado["mes"], dia)
                        futuro = fecha > hoy
                        Button(grid, text=str(dia), font=(FONT, 9), width=3,
                               relief="flat", borderwidth=0, cursor="hand2",
                               bg=self.bg_card, fg=self.text_sec if futuro else self.text,
                               state="disabled" if futuro else "normal",
                               command=lambda d=dia: elegir(d)).grid(row=r, column=c, padx=1, pady=1)

            def mover(delta):
                m = estado["mes"] + delta
                a = estado["anio"]
                if m < 1:
                    m, a = 12, a - 1
                elif m > 12:
                    m, a = 1, a + 1
                if a < 1900:
                    a, m = 1900, 1
                if (a, m) > (hoy.year, hoy.month):
                    return
                estado["mes"], estado["anio"] = m, a
                render()

            def set_anio(val):
                try:
                    a = int(val)
                except Exception:
                    a = estado["anio"]
                a = max(1900, min(a, hoy.year))
                mes_antes = estado["mes"]
                if a == hoy.year and estado["mes"] > hoy.month:
                    estado["mes"] = hoy.month
                if a == estado["anio"] and estado["mes"] == mes_antes:
                    spin.delete(0, END)
                    spin.insert(0, str(a))
                    return
                estado["anio"] = a
                render()

            spin.config(command=lambda: set_anio(spin.get()))
            spin.bind("<Return>", lambda e: set_anio(spin.get()))
            spin.bind("<FocusOut>", lambda e: set_anio(spin.get()))

            pie = Frame(top, bg=self.bg_card)
            pie.pack(fill=X, padx=10, pady=(0, 10))
            def ir_hoy():
                estado["anio"], estado["mes"] = hoy.year, hoy.month
                render()
            Button(pie, text="Hoy", font=(FONT, 10), bg=self.bg_card, fg=self.text,
                   relief="solid", borderwidth=1, cursor="hand2", command=ir_hoy).pack(side=LEFT, ipady=2, ipadx=8)
            Button(pie, text="Cerrar", font=(FONT, 10), bg=self.bg_card, fg=self.text,
                   relief="solid", borderwidth=1, cursor="hand2", command=top.destroy).pack(side=RIGHT, ipady=2, ipadx=8)

            render()
            top.bind("<Escape>", lambda e: top.destroy())
            _activar_modal(top)

        boton.config(command=abrir)

        def set_enabled(valor):
            habilitado["valor"] = bool(valor)
            entry.configure(state="readonly" if valor else "disabled")
            boton.configure(state="normal" if valor else "disabled")

        frame.get = get_val
        frame.set = set_val
        frame.delete = lambda *a: var.set("")
        frame.insert = lambda idx, val: set_val(val)
        frame.config = lambda **kw: None
        frame.abrir = abrir
        frame.set_enabled = set_enabled
        frame.entry = entry
        frame.boton = boton

        return frame

    def _validar_cedula(self, propuesto):
        texto = str(propuesto or "").strip().upper()
        if len(texto) >= 2 and texto[0] in "VEJ" and texto[1] in "- .":
            texto = texto[2:]
        elif texto[:1] in "VEJ" and texto[1:2].isdigit():
            texto = texto[1:]
        return all(c.isdigit() or c == "." for c in texto) and len(solo_digitos(texto)) <= 8

    def _validar_nombre(self, propuesto):
        return all(c.isalpha() or c.isspace() or c in "'-." for c in propuesto)

    def _validar_telefono(self, propuesto):
        return all(c.isdigit() or c == "-" for c in propuesto) and len(solo_digitos(propuesto)) <= 7

    def _formatear_telefono(self, valor):
        d = solo_digitos(valor)[:7]
        return f"{d[:3]}-{d[3:]}" if len(d) > 3 else d

    def _formatear_telefono_event(self, event=None):
        valor = self.input_telefono.get()
        fmt = self._formatear_telefono(valor)
        if valor != fmt:
            self.input_telefono.delete(0, END)
            self.input_telefono.insert(0, fmt)

    def _validar_decimal(self, propuesto, max_ent, max_dec):
        if propuesto == "":
            return True
        p = propuesto.replace(",", ".")
        if p.count(".") > 1 or any(c not in "0123456789." for c in p):
            return False
        entero, _, decimales = p.partition(".")
        if not entero:
            return False
        return len(entero) <= max_ent and len(decimales) <= max_dec

    def _validar_peso(self, propuesto):
        return self._validar_decimal(propuesto, 3, 1)

    def _validar_altura(self, propuesto):
        if propuesto == "":
            return True
        if not propuesto.isdigit() or len(propuesto) > 3:
            return False
        return len(propuesto) < 3 or 50 <= int(propuesto) <= 250

    def _normalizar_decimal(self, entry):
        valor = entry.get().strip().replace(",", ".")
        if valor != entry.get():
            entry.delete(0, END)
            entry.insert(0, valor)
        return valor

    def _validar_ingreso(self, propuesto):
        return self._validar_decimal(propuesto, 10, 2)

    def _validar_entero_0_5(self, propuesto):
        return propuesto == "" or (propuesto.isdigit() and 0 <= int(propuesto) <= 5)

    def _valor_ambiente(self, valor):
        valor = (valor or "").strip()
        if valor.isdigit() and 0 <= int(valor) <= 5:
            return str(int(valor))
        return ""

    def _normalizar_monto(self, valor):
        v = (valor or "").strip().replace(",", ".")
        return v[:-1] if v.endswith(".") else v

    def _formatear_monto(self, valor):
        valor = self._normalizar_monto(valor)
        if not valor:
            return valor
        try:
            return f"{float(valor):.2f}"
        except (TypeError, ValueError):
            return valor

    def _normalizar_monto_entry(self, entry):
        valor = self._formatear_monto(entry.get())
        if valor != entry.get():
            entry.delete(0, END)
            entry.insert(0, valor)
        return valor

    def _montos_balance_para_guardar(self):
        for key in ("ingreso_trabajador", "ingreso_familiar_adicional"):
            self._normalizar_monto_entry(self._bal_entries[key])
        self._recalcular_balance()
        egresos = []
        for iid in self._bal_tree.get_children():
            _, monto, observacion = self._bal_tree.item(iid, "values")
            egresos.append({
                "rubro": iid,
                "monto": self._formatear_monto(monto) or "0",
                "observacion": str(observacion or ""),
            })
        claves = ("ingreso_trabajador", "ingreso_familiar_adicional",
                  "total_ingreso_familiar", "egreso_grupo_familiar",
                  "disponibilidad_economica")
        montos = tuple(
            self._normalizar_monto(self._bal_entries[key].get().strip()) or "0"
            for key in claves
        )
        return montos, egresos

    def _normalizar_tiempo_servicio(self, valor):
        v = (valor or "").strip()
        if not v:
            return ""
        if v.isdigit():
            n = int(v)
            if 1 <= n <= 35:
                return f"{n} año" if n == 1 else f"{n} años"
            return ""
        return v

    def _validar_edad_familiar(self, propuesto):
        if propuesto == "":
            return True
        return (
            propuesto.isascii()
            and propuesto.isdigit()
            and len(propuesto) <= 3
            and 1 <= int(propuesto) <= 120
        )

    def _edad_familiar_valida(self, valor):
        valor = str(valor or "").strip()
        return valor == "" or self._validar_edad_familiar(valor)

    def _normalizar_edad_familiar(self, valor):
        valor = str(valor or "").strip()
        if not valor or not self._edad_familiar_valida(valor):
            return ""
        return str(int(valor))

    def _faltantes_detallados(self):
        faltantes = []

        def requerir(valor, etiqueta, tab, widget=None):
            if not str(valor or "").strip():
                faltantes.append((etiqueta, tab, widget))

        def texto(entrada):
            return (entrada.get() or "").strip()

        def radio_widget(nombre):
            botones = getattr(self, nombre, None) or []
            return botones[0].master if botones else None

        fecha_widget = getattr(self.input_fecha_nacimiento, "entry", self.input_fecha_nacimiento)

        if not self.editando_cedula:
            requerir(solo_digitos(texto(self.input_cedula)),
                     "Datos personales: Cédula", "personales", self.input_cedula)
        requerir(texto(self.input_nombre), "Datos personales: Nombres", "personales", self.input_nombre)
        requerir(texto(self.input_apellido), "Datos personales: Apellidos", "personales", self.input_apellido)
        fecha_nacimiento = texto(self.input_fecha_nacimiento)
        requerir(fecha_nacimiento, "Datos personales: Fecha de nacimiento",
                 "personales", fecha_widget)
        if fecha_nacimiento:
            edad = self._edad_desde_fecha_nacimiento(fecha_nacimiento)
            if edad is None:
                faltantes.append(("Datos personales: Fecha de nacimiento invalida",
                                  "personales", fecha_widget))
            elif edad < EDAD_MINIMA_FUNCIONARIO:
                faltantes.append((f"Datos personales: Edad minima ({EDAD_MINIMA_FUNCIONARIO} años)",
                                  "personales", fecha_widget))
        requerir(self.input_genero.get(), "Datos personales: Género",
                 "personales", self.input_genero)
        requerir(self.input_estado_civil.get(), "Datos personales: Estado civil",
                 "personales", self.input_estado_civil)
        telefono_digitos = solo_digitos(texto(self.input_telefono))
        requerir(telefono_digitos, "Datos personales: Teléfono",
                 "personales", self.input_telefono)
        if telefono_digitos and len(telefono_digitos) != 7:
            faltantes.append(("Datos personales: Teléfono (7 dígitos)",
                              "personales", self.input_telefono))
        requerir(self.input_operadora.get(), "Datos personales: Operadora",
                 "personales", self.input_operadora)
        requerir(self.input_residencia_municipio.get(),
                 "Datos personales: Municipio de residencia",
                 "personales", self.input_residencia_municipio)
        requerir(texto(self.input_residencia), "Datos personales: Dirección de residencia",
                 "personales", self.input_residencia)

        requerir(self.input_jerarquia.get(), "Datos laborales: Jerarquia",
                 "laborales", self.input_jerarquia)
        requerir(self.input_lugar_servicio.get(), "Datos laborales: Lugar de servicio",
                 "laborales", self.input_lugar_servicio)
        requerir(self.input_tiempo_servicio.get(), "Datos laborales: Tiempo de servicio",
                 "laborales", self.input_tiempo_servicio)
        salario = self._normalizar_monto(texto(self.input_ingreso_mensual))
        if not salario:
            faltantes.append(("Datos laborales: Ingreso mensual", "laborales",
                              self.input_ingreso_mensual))
        elif not self._validar_decimal(salario, 10, 2):
            faltantes.append(("Datos laborales: Ingreso mensual (numero valido)", "laborales",
                              self.input_ingreso_mensual))

        terreno = (self.posee_terreno.get() or "").strip()
        vivienda = (self.posee_vivienda.get() or "").strip()
        gestion = (self.gestion_organismo.get() or "").strip()
        requerir(terreno, "Plan Vivienda: Terreno propio", "plan",
                 radio_widget("_radios_posee_terreno"))
        requerir(vivienda, "Plan Vivienda: Posee vivienda", "plan",
                 radio_widget("_radios_posee_vivienda"))
        requerir(self.necesidad_habiacion.get(), "Plan Vivienda: Necesidad habitacional",
                 "plan", radio_widget("_radios_necesidad"))
        requerir(gestion, "Plan Vivienda: Gestión de organismo", "plan",
                 radio_widget("_radios_gestion"))
        if terreno == "SI":
            requerir(self.input_municipio.get(), "Plan Vivienda: Municipio del terreno",
                     "plan", self.input_municipio)
            if self.input_pueblo.cget("values"):
                requerir(self.input_pueblo.get(), "Plan Vivienda: Pueblo del terreno",
                         "plan", self.input_pueblo)
            requerir(texto(self.input_ubicacion_terreno),
                     "Plan Vivienda: Ubicación del terreno",
                     "plan", self.input_ubicacion_terreno)
        if vivienda == "SI":
            requerir(self.input_condicion_vivienda.get(),
                     "Plan Vivienda: Condición de la vivienda",
                     "plan", self.input_condicion_vivienda)
        if gestion == "SI":
            publico = (self.organismo_publico.get() or "").strip()
            privado = (self.organismo_privado.get() or "").strip()
            if publico == "NO":
                publico = ""
            if privado == "NO":
                privado = ""
            if not publico and not privado:
                faltantes.append(("Plan Vivienda: Organismo publico o privado", "plan",
                                  radio_widget("_radios_organismo_publico")))
            if publico == "Otra" and not texto(self.input_organismo_publico_otro):
                faltantes.append(("Plan Vivienda: Especifique organismo publico", "plan",
                                  self.input_organismo_publico_otro))
            if privado == "Otra" and not texto(self.input_organismo_privado_otro):
                faltantes.append(("Plan Vivienda: Especifique organismo privado", "plan",
                                  self.input_organismo_privado_otro))
            requerir(texto(self.input_fecha_gestion), "Plan Vivienda: Fecha de gestion",
                     "plan", getattr(self.input_fecha_gestion, "entry", self.input_fecha_gestion))

        tenencia = (self.tenencia_tierra.get() or "").strip()
        requerir(tenencia, "Estado Vivienda: Tenencia de tierra", "estado",
                 radio_widget("_radios_tenencia_tierra"))
        if tenencia == "Otra" and not texto(self.input_tenencia_tierra_otra):
            faltantes.append(("Estado Vivienda: Especifique tenencia de tierra", "estado",
                              self.input_tenencia_tierra_otra))
        requerir(texto(self.input_tiempo_ocupacion), "Estado Vivienda: Tiempo de ocupacion",
                 "estado", self.input_tiempo_ocupacion)
        for clave, etiqueta in (
            ("num_sala", "Sala"),
            ("num_sala_comedor", "Sala-Comedor"),
            ("num_cocina", "Cocina"),
            ("num_cocina_comedor", "Cocina-Comedor"),
            ("num_bano", "Baño"),
            ("num_dormitorio", "Dormitorios"),
        ):
            requerir(texto(self._estado_entries[clave]),
                     f"Estado Vivienda: Ambientes - {etiqueta}",
                     "estado", self._estado_entries[clave])
        if (self._serv_vars["serv_otro"].get() or "").strip() == "SI":
            requerir(texto(self._estado_entries["serv_especifico"]),
                     "Estado Vivienda: Especifique servicio otros",
                     "estado", self._estado_entries["serv_especifico"])

        def monto_requerido(entrada, etiqueta):
            valor = self._normalizar_monto(entrada.get())
            if not valor:
                faltantes.append((etiqueta, "balance", entrada))
            elif not self._validar_decimal(valor, 10, 2):
                faltantes.append((f"{etiqueta} (numero valido)", "balance", entrada))

        monto_requerido(self._bal_entries["ingreso_trabajador"],
                        "Balance: Ingreso del trabajador")
        monto_requerido(self._bal_entries["ingreso_familiar_adicional"],
                        "Balance: Ingreso familiar adicional")

        for idx, (_, inputs) in enumerate(self.familiares_panels, start=1):
            requerir(texto(inputs["nombre"]), f"Familiar #{idx}: Nombres",
                     "familiares", inputs["nombre"])
            requerir(texto(inputs["apellido"]), f"Familiar #{idx}: Apellidos",
                     "familiares", inputs["apellido"])
            requerir(inputs["parentesco"].get(), f"Familiar #{idx}: Parentesco",
                     "familiares", inputs["parentesco"])
            edad = texto(inputs["edad"])
            if edad and not self._edad_familiar_valida(edad):
                faltantes.append((f"Familiar #{idx}: Edad (1 a 120)", "familiares",
                                  inputs["edad"]))

        return faltantes

    def _faltantes_obligatorios(self):
        return [mensaje for mensaje, _, _ in self._faltantes_detallados()]

    def _etiqueta(self, parent, texto, obligatorio=False, condicional=False, **opciones):
        bg = opciones.pop("bg", self.bg_card)
        width = opciones.pop("width", None)
        font_texto = opciones.get("font", (FONT, 10))
        contenedor = Frame(parent, bg=bg)

        marca = "*" if obligatorio else ("**" if condicional else "")
        Label(contenedor, text=texto, bg=bg, **opciones).pack(side=LEFT)

        font_marca = font_texto
        if marca:
            color = self.danger if obligatorio else self.accent
            if isinstance(font_marca, tuple) and len(font_marca) >= 2:
                font_marca = (font_marca[0], font_marca[1], "bold")
            else:
                font_marca = (FONT, 10, "bold")
            Label(contenedor, text=marca, font=font_marca, bg=bg, fg=color).pack(side=LEFT, padx=(2, 4))

        if width is not None:
            try:
                fuente = tkfont.Font(font=font_texto)
                ancho = fuente.measure("0" * int(width))
                alto = fuente.metrics("linespace") + 6
                if marca:
                    ancho_marca = tkfont.Font(font=font_marca).measure(marca)
                    ancho = max(ancho, fuente.measure(texto) + ancho_marca + 12)
            except Exception:
                ancho = int(width) * 8
                alto = 24
            contenedor.configure(width=ancho, height=alto)
            contenedor.pack_propagate(False)

        return contenedor

    def _crear_tab_personales(self):
        p = self.tab_personales

        canvas = Canvas(p, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(p, orient=VERTICAL, command=canvas.yview)
        sf = Frame(canvas, bg=self.bg_card)
        sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=sf, anchor=NW)

        def _resize_canvas(event):
            canvas.itemconfig(win_id, width=event.width)

        canvas.bind("<Configure>", _resize_canvas)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._registrar_canvas("personales", canvas)

        p = sf
        for i in range(14):
            p.grid_rowconfigure(i, pad=6)
        for i in range(3):
            p.grid_columnconfigure(i, weight=1, uniform="personales", pad=10)

        Label(p, text="Datos Personales", font=(FONT, 13, "bold"),
              bg=self.bg_card, fg=self.primary).grid(
            row=0, column=0, columnspan=3, sticky=W, pady=(15, 8), padx=(4, 0))

        def etiqueta(fila, col, texto, obligatorio=False, colspan=1):
            self._etiqueta(p, texto, obligatorio=obligatorio, font=(FONT, 10),
                           fg=self.text).grid(
                row=fila, column=col, columnspan=colspan, sticky=W,
                pady=(6, 2), padx=(0, 10))

        def campo(fila, col, texto, obligatorio=False, colspan=1, **opciones):
            etiqueta(fila, col, texto, obligatorio=obligatorio, colspan=colspan)
            widget = self._entrada(p, **opciones)
            widget.grid(row=fila + 1, column=col, columnspan=colspan,
                        sticky=EW, padx=(0, 10), ipady=2)
            return widget

        def combo(fila, col, texto, valores, obligatorio=False, colspan=1, **opciones):
            etiqueta(fila, col, texto, obligatorio=obligatorio, colspan=colspan)
            widget = self._combo(p, valores, **opciones)
            widget.grid(row=fila + 1, column=col, columnspan=colspan,
                        sticky=EW, padx=(0, 10), ipady=2)
            return widget

        # Fila 1: cedula, nombres y apellidos
        etiqueta(1, 0, "Cédula:", obligatorio=True)
        ced_frame = Frame(p, bg=self.bg_card, highlightbackground=self.border, highlightthickness=1)
        ced_frame.grid(row=2, column=0, sticky=EW, padx=(0, 10))
        Label(ced_frame, text="V-", font=(FONT, 11, "bold"), bg=self.bg_card,
              fg=self.text).pack(side=LEFT, padx=(6, 2))
        self.input_cedula = Entry(
            ced_frame, font=(FONT, 11), relief="flat", borderwidth=0, highlightthickness=0,
            validate="key", validatecommand=(self.root.register(self._validar_cedula), "%P"))
        self.input_cedula.pack(side=LEFT, fill=X, expand=True, ipady=3)

        self.input_nombre = campo(
            1, 1, "Nombres:", obligatorio=True,
            validate="key", validatecommand=(self.root.register(self._validar_nombre), "%P"))
        self.input_apellido = campo(
            1, 2, "Apellidos:", obligatorio=True,
            validate="key", validatecommand=(self.root.register(self._validar_nombre), "%P"))

        # Fila 2: fecha de nacimiento, edad y peso
        etiqueta(3, 0, "Fecha Nacimiento:", obligatorio=True)
        self.input_fecha_nacimiento = self._crear_date_picker(p, on_change=self._calcular_edad)
        self.input_fecha_nacimiento.grid(row=4, column=0, sticky=EW, padx=(0, 10))

        etiqueta(3, 1, "Edad:")
        self.input_edad = ttk.Entry(p, font=(FONT, 11), state="readonly",
                                    style="Readonly.TEntry", takefocus=0,
                                    cursor="arrow")
        self.input_edad.grid(row=4, column=1, sticky=EW, padx=(0, 10), ipady=2)

        self.input_peso = campo(
            3, 2, "Peso (kg):",
            validate="key", validatecommand=(self.root.register(self._validar_peso), "%P"))
        self.input_peso.bind("<FocusOut>", lambda e: self._normalizar_decimal(self.input_peso))

        # Fila 3: altura, estado civil y genero
        self.input_altura = campo(
            5, 0, "Altura (cm):",
            validate="key", validatecommand=(self.root.register(self._validar_altura), "%P"))
        self.input_altura.bind("<FocusOut>", lambda e: self._normalizar_decimal(self.input_altura))

        self.input_estado_civil = combo(
            5, 1, "Estado Civil:", valores_catalogo("estado_civil"), obligatorio=True)
        self.input_genero = combo(
            5, 2, "Género:", ["Masculino", "Femenino"], obligatorio=True)

        # Fila 4: operadora y telefono
        prefijos = [op["prefijo"] for op in cargar_operadoras()]
        orden = ["412", "422", "414", "424", "416", "426"]
        prefijos = [x for x in orden if x in prefijos] + [x for x in prefijos if x not in orden]
        self.input_operadora = combo(7, 0, "Operadora:", prefijos, obligatorio=True, width=7)

        etiqueta(7, 1, "Teléfono:", obligatorio=True, colspan=2)
        self.input_telefono = self._entrada(
            p, validate="key",
            validatecommand=(self.root.register(self._validar_telefono), "%P"))
        self.input_telefono.grid(row=8, column=1, columnspan=2, sticky=EW,
                                 padx=(0, 10), ipady=2)
        self.input_telefono.bind("<FocusOut>", self._formatear_telefono_event)
        self.input_telefono.bind("<Return>", self._formatear_telefono_event)

        # Dirección
        Label(p, text="Dirección", font=(FONT, 12, "bold"), bg=self.bg_card,
              fg=self.primary).grid(row=9, column=0, columnspan=3, sticky=W,
                                    pady=(14, 2), padx=(4, 0))
        Frame(p, bg=self.border, height=1).grid(row=10, column=0, columnspan=3,
                                                sticky=EW, padx=(4, 10), pady=(0, 2))

        self.input_residencia_municipio = combo(
            11, 0, "Municipio:", valores_catalogo("municipio"), obligatorio=True)
        self.input_residencia_municipio.bind("<<ComboboxSelected>>", self._filtrar_pueblos_residencia)

        self.input_residencia_pueblo = combo(11, 1, "Pueblo/Sector:", [])

        etiqueta(13, 0, "Dirección:", obligatorio=True, colspan=3)
        self.input_residencia = self._entrada(p)
        self.input_residencia.grid(row=14, column=0, columnspan=3, sticky=EW,
                                   padx=(0, 10), ipady=2)

    def _crear_tab_laborales(self):
        p = self.tab_laborales
        for i in range(5):
            p.grid_rowconfigure(i, pad=8)
        for i in range(2):
            p.grid_columnconfigure(i, weight=1, uniform="laborales", pad=15)

        Label(p, text="Datos Laborales", font=(FONT, 13, "bold"),
              bg=self.bg_card, fg=self.primary).grid(
            row=0, column=0, columnspan=2, sticky=W, pady=(15, 8), padx=(4, 0))

        def etiqueta(fila, col, texto, obligatorio=False):
            self._etiqueta(p, texto, obligatorio=obligatorio, font=(FONT, 10),
                           fg=self.text).grid(row=fila, column=col, sticky=W,
                                              pady=(6, 2), padx=(4, 12))

        etiqueta(1, 0, "Jerarquia:", obligatorio=True)
        self.input_jerarquia = self._combo(p, valores_catalogo("jerarquia"))
        self.input_jerarquia.grid(row=2, column=0, sticky=EW, padx=(4, 12), ipady=2)

        etiqueta(1, 1, "Tiempo Servicio:", obligatorio=True)
        opciones_tiempo = [f"{n} año" if n == 1 else f"{n} años" for n in range(1, 36)]
        self.input_tiempo_servicio = self._combo(p, opciones_tiempo)
        self.input_tiempo_servicio.grid(row=2, column=1, sticky=EW, padx=(4, 12), ipady=2)

        etiqueta(3, 0, "Lugar Servicio:", obligatorio=True)
        self.input_lugar_servicio = self._combo(p, valores_catalogo("lugar_servicio"))
        self.input_lugar_servicio.grid(row=4, column=0, sticky=EW, padx=(4, 12), ipady=2)

        etiqueta(3, 1, "Ingreso Mensual (Bs.):", obligatorio=True)
        self.input_ingreso_mensual = self._entrada(
            p, validate="key",
            validatecommand=(self.root.register(self._validar_ingreso), "%P"))
        self.input_ingreso_mensual.grid(row=4, column=1, sticky=EW, padx=(4, 12), ipady=2)
        self.input_ingreso_mensual.bind(
            "<FocusOut>", lambda e: self._normalizar_monto_entry(self.input_ingreso_mensual))

    def _crear_tab_plan_vivienda(self):
        p = self.tab_vivienda_plan

        self.posee_terreno = StringVar(value="NO")
        self.posee_vivienda = StringVar(value="NO")
        self.necesidad_habiacion = StringVar(value="Vivienda")
        self.gestion_organismo = StringVar(value="NO")
        self.organismo_publico = StringVar(value="NO")
        self.organismo_privado = StringVar(value="NO")
        self._opciones_organismo_publico = ["NO", "Gobernacion", "INAVI", "Malariologia", "Otra"]
        self._opciones_organismo_privado = ["NO", "Entidad Bancaria", "Empresa Promotora", "Otra"]

        canvas = Canvas(p, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(p, orient=VERTICAL, command=canvas.yview)
        scroll_frame = Frame(canvas, bg=self.bg_card)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor=NW)
        def _resize_canvas(event):
            canvas.itemconfig(win_id, width=event.width)
        canvas.bind("<Configure>", _resize_canvas)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._registrar_canvas("plan", canvas)

        self._plan_entries = {}
        def combobox_row(parent, label, valores, es_readonly=True, obligatorio=False,
                         condicional=False, ancho=30):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=3)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=20, anchor=W).pack(side=LEFT)
            kwargs = {"width": ancho}
            if es_readonly:
                kwargs["state"] = "readonly"
            cb = self._combo(r, valores, **kwargs)
            cb.pack(side=LEFT, ipady=2)
            return cb

        def entry_row(parent, label, obligatorio=False, condicional=False, ancho=30):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=3)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=20, anchor=W).pack(side=LEFT)
            e = self._entrada(r, width=ancho)
            e.pack(side=LEFT, ipady=2)
            return r, e

        def seccion(parent, titulo):
            return self._tarjeta_seccion(parent, titulo, pack_pady=(6, 6))

        def radio_group(parent, label, var, options, obligatorio=False, condicional=False):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=3)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=20, anchor=W).pack(side=LEFT)
            botones = []
            for val in options:
                rb = ttk.Radiobutton(r, text=val, variable=var, value=val)
                rb.pack(side=LEFT, padx=5)
                botones.append(rb)
            return botones

        sf = scroll_frame

        f = seccion(sf, "Terreno")
        self._radios_posee_terreno = radio_group(
            f, "Terreno Propio:", self.posee_terreno, ["SI", "NO"], obligatorio=True)
        
        municipios = valores_catalogo("municipio")
        self.input_municipio = combobox_row(f, "Municipio:", municipios, condicional=True)
        self.input_pueblo = combobox_row(f, "Pueblo/Sector:", [], condicional=True)
        self.input_municipio.bind("<<ComboboxSelected>>", self._filtrar_pueblos)
        self.input_ubicacion_terreno = entry_row(
            f, "Ubicación Terreno:", condicional=True, ancho=40)[1]

        f = seccion(sf, "Vivienda")
        self._radios_posee_vivienda = radio_group(
            f, "Posee Vivienda:", self.posee_vivienda, ["SI", "NO"], obligatorio=True)
        self.input_condicion_vivienda = combobox_row(f, "Condición:", valores_catalogo("condicion_vivienda"), condicional=True)

        f = seccion(sf, "Necesidad Habitacional")
        self._radios_necesidad = radio_group(
            f, "Necesidad:", self.necesidad_habiacion,
            ["Vivienda", "Construccion", "Sustitucion", "Mejoramiento"], obligatorio=True)

        f = seccion(sf, "Gestión Organismo Oficial")
        self._radios_gestion = radio_group(
            f, "Gestión:", self.gestion_organismo, ["SI", "NO"], obligatorio=True)
        Label(f, text="Si la gestion es SI, indique al menos un organismo publico o privado.",
              font=(FONT, 9), bg=self.bg_card, fg=self.text_sec).pack(anchor=W, pady=(0, 4))
        self._radios_organismo_publico = radio_group(
            f, "Organismo Público:", self.organismo_publico,
            self._opciones_organismo_publico, condicional=True)
        self._fila_organismo_publico_otro, self.input_organismo_publico_otro = entry_row(f, "Especifique:", condicional=True)
        self._fila_organismo_publico_otro.pack_forget()
        self._radios_organismo_privado = radio_group(
            f, "Organismo Privado:", self.organismo_privado,
            self._opciones_organismo_privado, condicional=True)
        self._fila_organismo_privado_otro, self.input_organismo_privado_otro = entry_row(f, "Especifique:", condicional=True)
        self._fila_organismo_privado_otro.pack_forget()

        f = seccion(sf, "Fecha")
        r = Frame(f, bg=self.bg_card)
        r.pack(fill=X, pady=3)
        self._etiqueta(r, "Fecha Gestión:", condicional=True, font=(FONT, 10), fg=self.text,
                       width=20, anchor=W).pack(side=LEFT)
        self._plan_entries["fecha_gestion"] = self._crear_date_picker(r, width=16)
        self._plan_entries["fecha_gestion"].pack(side=LEFT, ipady=3)

        self.input_fecha_gestion = self._plan_entries["fecha_gestion"]

        for var in (self.posee_terreno, self.posee_vivienda, self.gestion_organismo):
            var.trace_add("write", self._actualizar_dependencias_plan_vivienda)
        self.organismo_publico.trace_add("write", self._actualizar_especificaciones_organismos)
        self.organismo_privado.trace_add("write", self._actualizar_especificaciones_organismos)
        self._actualizar_dependencias_plan_vivienda()

    def _actualizar_dependencias_plan_vivienda(self, *_):
        terreno = (self.posee_terreno.get() or "").strip().upper() == "SI"
        vivienda = (self.posee_vivienda.get() or "").strip().upper() == "SI"
        gestion = (self.gestion_organismo.get() or "").strip().upper() == "SI"

        self.input_municipio.configure(state="readonly" if terreno else "disabled")
        self.input_pueblo.configure(state="readonly" if terreno else "disabled")
        self.input_ubicacion_terreno.configure(state="normal" if terreno else "disabled")
        self.input_condicion_vivienda.configure(state="readonly" if vivienda else "disabled")

        if not terreno:
            self.input_municipio.set("")
            self._filtrar_pueblos()
            self._limpiar_entry(self.input_ubicacion_terreno)
        if not vivienda:
            self.input_condicion_vivienda.set("")

        radios = (getattr(self, "_radios_organismo_publico", []) +
                  getattr(self, "_radios_organismo_privado", []))
        for rb in radios:
            rb.configure(state="normal" if gestion else "disabled")
        if not gestion:
            if self.organismo_publico.get() not in ("", "NO"):
                self.organismo_publico.set("")
            if self.organismo_privado.get() not in ("", "NO"):
                self.organismo_privado.set("")
            self._limpiar_entry(self.input_organismo_publico_otro)
            self._limpiar_entry(self.input_organismo_privado_otro)
            self.input_fecha_gestion.delete(0, END)
        self.input_fecha_gestion.set_enabled(gestion)
        self._actualizar_especificaciones_organismos()

    def _limpiar_entry(self, entrada):
        self._set_entry_text(entrada, "")

    def _set_entry_text(self, entrada, valor):
        estado = str(entrada.cget("state"))
        entrada.configure(state="normal")
        entrada.delete(0, END)
        entrada.insert(0, valor or "")
        entrada.configure(state=estado)

    def _actualizar_especificaciones_organismos(self, *_):
        gestion = (self.gestion_organismo.get() or "").strip().upper() == "SI"
        publico = (self.organismo_publico.get() or "").strip() == "Otra"
        privado = (self.organismo_privado.get() or "").strip() == "Otra"

        def _toggle(fila, entrada, visible, after=None):
            if visible and gestion:
                entrada.configure(state="normal")
                if not fila.winfo_ismapped():
                    if after is not None:
                        fila.pack(fill=X, pady=3, after=after)
                    else:
                        fila.pack(fill=X, pady=3)
            else:
                fila.pack_forget()
                try:
                    entrada.delete(0, END)
                except Exception:
                    pass
                entrada.configure(state="disabled")

        after_publico = self._radios_organismo_publico[0].master if self._radios_organismo_publico else None
        _toggle(self._fila_organismo_publico_otro, self.input_organismo_publico_otro, publico, after_publico)
        _toggle(self._fila_organismo_privado_otro, self.input_organismo_privado_otro, privado)

    def _crear_tab_estado_vivienda(self):
        p = self.tab_vivienda_estado
        self.tenencia_tierra = StringVar(value="NO")
        self._opciones_tenencia_tierra_otra = ["Alquilada", "Terreno Familiar"]
        self._opciones_tiempo_ocupacion = [
            "Menos de 1 año", "De 1 a 3 años", "De 3 a 5 años",
            "De 5 a 10 años", "Más de 10 años",
        ]

        canvas = Canvas(p, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(p, orient=VERTICAL, command=canvas.yview)
        scroll_frame = Frame(canvas, bg=self.bg_card)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor=NW)

        def _resize_canvas(event):
            canvas.itemconfig(win_id, width=event.width)

        canvas.bind("<Configure>", _resize_canvas)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._registrar_canvas("estado", canvas)

        self._estado_entries = {}
        sf = scroll_frame

        Label(sf, text="Estado de la Vivienda", font=(FONT, 13, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, pady=(15, 8), padx=19)

        def entry_row(parent, label, numerico=False, obligatorio=False, condicional=False,
                      ancho=30):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=2)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=22, anchor=W).pack(side=LEFT)
            e = self._entrada(r, width=ancho)
            if numerico:
                e.configure(validate="key",
                            validatecommand=(self.root.register(self._validar_entero_0_5), "%P"))
            e.pack(side=LEFT, ipady=2)
            return e

        def combobox_row(parent, label, valores, obligatorio=False, condicional=False,
                         ancho=30):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=2)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=22, anchor=W).pack(side=LEFT)
            cb = self._combo(r, valores, width=ancho)
            cb.pack(side=LEFT, ipady=2)
            return cb

        def radio_group(parent, label, var, options, obligatorio=False, condicional=False):
            r = Frame(parent, bg=self.bg_card)
            r.pack(fill=X, pady=2)
            self._etiqueta(r, label, obligatorio=obligatorio, condicional=condicional,
                           font=(FONT, 10), fg=self.text, width=22, anchor=W).pack(side=LEFT)
            botones = []
            for val in options:
                rb = ttk.Radiobutton(r, text=val, variable=var, value=val)
                rb.pack(side=LEFT, padx=5)
                botones.append(rb)
            return botones

        f = self._tarjeta_seccion(sf, "Tenencia de Tierra")
        self._radios_tenencia_tierra = radio_group(
            f, "Tipo:", self.tenencia_tierra,
            ["NO", "Propia", "Proceso Pago", "Cedida", "Invadida", "Otra"], obligatorio=True)
        self._estado_entries["tenencia_tierra_otra"] = combobox_row(
            f, "Especifique:", self._opciones_tenencia_tierra_otra, condicional=True)

        f = self._tarjeta_seccion(sf, "Ocupación")
        self._estado_entries["tiempo_ocupacion"] = combobox_row(
            f, "Tiempo de Ocupación:", self._opciones_tiempo_ocupacion, obligatorio=True)

        f = self._tarjeta_seccion(sf, "Ambientes")
        Label(f, text="Solo números enteros del 0 al 5", font=(FONT, 9),
              bg=self.bg_card, fg=self.text_sec, anchor=W).pack(fill=X, pady=(0, 6))

        grilla_ambientes = Frame(f, bg=self.bg_card)
        grilla_ambientes.pack(fill=X)
        for col in range(3):
            grilla_ambientes.grid_columnconfigure(col, weight=1, uniform="ambientes", pad=10)

        ambientes = [
            ("num_sala", "Sala:", True),
            ("num_sala_comedor", "Sala-Comedor:", True),
            ("num_cocina", "Cocina:", True),
            ("num_cocina_comedor", "Cocina-Comedor:", True),
            ("num_bano", "Baño:", True),
            ("num_dormitorio", "Dormitorios:", True),
            ("num_lavadero", "Lavadero:", False),
            ("num_patio_terraza", "Patio / Terraza:", False),
            ("num_frente_porche", "Frente / Porche:", False),
            ("num_garaje_estacionamiento", "Garaje / Estacionamiento:", False),
            ("num_deposito_almacen", "Depósito / Almacén:", False),
        ]

        for idx, (clave, label, obligatorio) in enumerate(ambientes):
            celda = Frame(grilla_ambientes, bg=self.bg_card)
            celda.grid(row=idx // 3, column=idx % 3, sticky=EW, pady=3, padx=(0, 8))
            self._etiqueta(celda, label, obligatorio=obligatorio, font=(FONT, 9),
                           fg=self.text).pack(anchor=W)
            e = self._entrada(celda, width=8, justify=CENTER,
                              validate="key",
                              validatecommand=(self.root.register(self._validar_entero_0_5), "%P"))
            e.pack(anchor=W, pady=(1, 0), ipady=1)
            self._estado_entries[clave] = e

        self._serv_vars = {}
        f = self._tarjeta_seccion(sf, "Servicios de la Vivienda")
        grilla_serv = Frame(f, bg=self.bg_card)
        grilla_serv.pack(fill=X)
        for col in range(2):
            grilla_serv.grid_columnconfigure(col, weight=1, uniform="servicios", pad=8)

        def serv_check(label, key, fila, col):
            r = Frame(grilla_serv, bg=self.bg_card)
            r.grid(row=fila, column=col, sticky=EW, pady=2, padx=(0, 8))
            var = StringVar(value="NO")
            self._serv_vars[key] = var
            Label(r, text=label, font=(FONT, 10), bg=self.bg_card, fg=self.text,
                  width=18, anchor=W).pack(side=LEFT)
            for val in ("SI", "NO"):
                ttk.Radiobutton(r, text=val, variable=var, value=val).pack(side=LEFT, padx=4)
            var.trace_add("write", lambda *args, k=key: self._actualizar_serv_ninguno(k))

        servicios = [
            ("Agua Potable:", "serv_agua"),
            ("Red Cloaca:", "serv_cloaca"),
            ("Alumbrado:", "serv_alumbrado"),
            ("Aseo Público:", "serv_aseo"),
            ("Teléfono:", "serv_telefono"),
            ("Ninguno:", "serv_ninguno"),
            ("Otros:", "serv_otro"),
        ]
        for idx, (label, key) in enumerate(servicios):
            serv_check(label, key, idx // 2, idx % 2)

        self._estado_entries["serv_especifico"] = entry_row(
            f, "Especifique:", condicional=True)

        self._mat_pared_vars = {}
        self._mat_techo_vars = {}
        self._mat_piso_vars = {}
        self._mat_serv_com_vars = {}

        f_mat = self._tarjeta_seccion(sf, "Materiales y Servicios de la Comunidad")

        def check_row(label, options, store, indice):
            if indice:
                Frame(f_mat, bg=self.border, height=1).pack(fill=X, pady=(6, 0))
            r = Frame(f_mat, bg=self.bg_card)
            r.pack(fill=X, pady=(6, 2))
            Frame(r, bg=self.accent, width=3).pack(side=LEFT, fill=Y, padx=(0, 8))
            Label(r, text=label, font=(FONT, 10, "bold"), bg=self.bg_card,
                  fg=self.text, width=18, anchor=W).pack(side=LEFT)
            opciones = Frame(r, bg=self.bg_card)
            opciones.pack(side=LEFT, fill=X, expand=True)
            for i, val in enumerate(options):
                var = IntVar()
                ttk.Checkbutton(opciones, text=val, variable=var).grid(
                    row=i // 3, column=i % 3, sticky=W, padx=(0, 10), pady=2)
                store[val] = var

        check_row("Pared:", ["Bloque", "Madera", "Zinc", "Bahareque", "Carton"],
                  self._mat_pared_vars, 0)
        check_row("Techo:", ["Platabanda", "Asbesto", "Madera", "Zinc", "Otro"],
                  self._mat_techo_vars, 1)
        check_row("Piso:", ["Cemento", "Ceramica", "Madera", "Vinil", "Tierra", "Otro"],
                  self._mat_piso_vars, 2)
        check_row("Serv. Comunidad:",
                  ["Agua potable", "Red cloacal", "Alumbrado", "Aseo Urbano",
                   "Telefono", "Transporte", "Ninguno"],
                  self._mat_serv_com_vars, 3)

        self.input_tenencia_tierra_otra = self._estado_entries["tenencia_tierra_otra"]
        self.input_tiempo_ocupacion = self._estado_entries["tiempo_ocupacion"]
        self.input_num_sala = self._estado_entries["num_sala"]
        self.input_num_sala_comedor = self._estado_entries["num_sala_comedor"]
        self.input_num_cocina = self._estado_entries["num_cocina"]
        self.input_num_cocina_comedor = self._estado_entries["num_cocina_comedor"]
        self.input_num_bano = self._estado_entries["num_bano"]
        self.input_num_dormitorio = self._estado_entries["num_dormitorio"]
        self.input_num_lavadero = self._estado_entries["num_lavadero"]
        self.input_num_patio_terraza = self._estado_entries["num_patio_terraza"]
        self.input_num_frente_porche = self._estado_entries["num_frente_porche"]
        self.input_num_garaje_estacionamiento = self._estado_entries["num_garaje_estacionamiento"]
        self.input_num_deposito_almacen = self._estado_entries["num_deposito_almacen"]

        self.tenencia_tierra.trace_add("write", self._actualizar_tenencia_tierra)
        self._actualizar_tenencia_tierra()
        self._serv_vars["serv_otro"].trace_add("write", self._actualizar_serv_especifico)
        self._actualizar_serv_especifico()

    def _actualizar_serv_especifico(self, *_):
        entrada = self._estado_entries.get("serv_especifico")
        if entrada is None:
            return
        fila = entrada.master
        if (self._serv_vars["serv_otro"].get() or "").strip() == "SI":
            if not fila.winfo_ismapped():
                fila.pack(fill=X, pady=2)
            entrada.configure(state="normal")
        else:
            fila.pack_forget()
            entrada.delete(0, END)
            entrada.configure(state="disabled")

    def _actualizar_serv_ninguno(self, key, *_):
        if getattr(self, "_cargando_servicios", False):
            return
        variables = getattr(self, "_serv_vars", {})
        ninguno = variables.get("serv_ninguno")
        if ninguno is None:
            return
        if key == "serv_ninguno":
            if ninguno.get() == "SI":
                for otra_key, var in variables.items():
                    if otra_key != "serv_ninguno" and var.get() != "NO":
                        var.set("NO")
        elif variables.get(key) is not None:
            if variables[key].get() == "SI" and ninguno.get() == "SI":
                ninguno.set("NO")

    def _actualizar_tenencia_tierra(self, *_):
        es_otra = (self.tenencia_tierra.get() or "").strip() == "Otra"
        fila = self.input_tenencia_tierra_otra.master
        if es_otra:
            if not fila.winfo_ismapped():
                fila.pack(fill=X, pady=2)
            self.input_tenencia_tierra_otra.configure(state="readonly")
        else:
            fila.pack_forget()
            self.input_tenencia_tierra_otra.set("")
            self.input_tenencia_tierra_otra.configure(state="disabled")

    def _crear_tab_balance(self):
        p = self.tab_balance

        canvas = Canvas(p, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(p, orient=VERTICAL, command=canvas.yview)
        scroll_frame = Frame(canvas, bg=self.bg_card)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor=NW)

        def _resize_canvas(event):
            canvas.itemconfig(win_id, width=event.width)

        canvas.bind("<Configure>", _resize_canvas)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._registrar_canvas("balance", canvas)

        sf = scroll_frame
        Label(sf, text="Balance Socio-Económico Familiar", font=(FONT, 13, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, pady=(15, 4), padx=19)

        info_box = Frame(sf, bg=self.readonly_bg, highlightbackground=self.border, highlightthickness=1)
        info_box.pack(fill=X, padx=19, pady=(0, 10))
        Label(info_box, text="• Escribe los ingresos del trabajador y familiares adicionales.\n• Registra los gastos haciendo doble clic en cada rubro de la tabla inferior.\n• Los totales y la disponibilidad se calculan automáticamente.",
              font=(FONT, 9), bg=self.readonly_bg, fg=self.text, justify=LEFT).pack(anchor=W, padx=12, pady=8)

        self._bal_entries = {}

        def fila_monto(parent, fila, label, key, obligatorio=False, readonly=False):
            self._etiqueta(parent, label, obligatorio=obligatorio, font=(FONT, 10),
                           fg=self.text).grid(row=fila, column=0, sticky=W,
                                              pady=4, padx=(0, 10))
            widget = Entry(parent, font=(FONT, 11), width=20, justify=RIGHT,
                           relief="solid", borderwidth=1,
                           highlightbackground=self.border, highlightthickness=1,
                           highlightcolor=self.accent)
            if readonly:
                widget.configure(state="readonly", readonlybackground=self.readonly_bg,
                                 fg=self.text_sec, takefocus=0, cursor="arrow")
            widget.grid(row=fila, column=1, sticky=W, ipady=3)
            self._bal_entries[key] = widget
            if not readonly:
                widget.bind("<KeyRelease>", self._programar_recalculo)
                widget.bind("<FocusOut>", lambda e, w=widget: (
                    self._normalizar_monto_entry(w), self._programar_recalculo()))
            return widget

        f = self._tarjeta_seccion(sf, "Ingresos")
        grid = Frame(f, bg=self.bg_card)
        grid.pack(fill=X)
        fila_monto(grid, 0, "Ingreso del trabajador:", "ingreso_trabajador", obligatorio=True)
        fila_monto(grid, 1, "Ingreso familiar (adicional):", "ingreso_familiar_adicional",
                   obligatorio=True)
        fila_monto(grid, 2, "Total ingreso familiar (automático):", "total_ingreso_familiar", readonly=True)
        fila_monto(grid, 3, "Egreso del grupo familiar (suma tabla):", "egreso_grupo_familiar", readonly=True)
        fila_monto(grid, 4, "Disponibilidad económica (automática):", "disponibilidad_economica",
                   readonly=True)

        for key in ("total_ingreso_familiar", "egreso_grupo_familiar", "disponibilidad_economica"):
            entry = self._bal_entries[key]
            entry.config(state=NORMAL)
            entry.delete(0, END)
            entry.insert(0, "0.00")
            entry.config(state="readonly", readonlybackground=self.readonly_bg)
        for key in ("ingreso_trabajador", "ingreso_familiar_adicional"):
            self._bal_entries[key].insert(0, "0.00")

        pie = Frame(f, bg=self.bg_card)
        pie.pack(fill=X, pady=(8, 0))
        Label(pie, text="Los campos en gris se calculan automáticamente.",
              font=(FONT, 9), bg=self.bg_card, fg=self.text_sec).pack(side=LEFT)
        self._boton(pie, "Actualizar totales", self._recalcular_balance,
                    "primary", icon="↻").pack(side=RIGHT, ipady=2)

        f = self._tarjeta_seccion(sf, "Distribución del Ingreso Real Familiar (Egresos Mensuales)")
        Label(f, text="Doble clic sobre un rubro para registrar monto y observación. El total de egresos se actualiza solo.",
              font=(FONT, 9), bg=self.bg_card, fg=self.text_sec).pack(anchor=W, pady=(0, 6))
        cols = ("Rubro", "Monto", "Observación")
        tree = self._crear_tabla(
            f, cols,
            titulos={"Rubro": "Rubro", "Monto": "Monto (Bs.)", "Observación": "Observación"},
            anchos={"Rubro": 230, "Monto": 110, "Observación": 300},
            height=12, padx=2, pady=4,
        )
        tree.column("Monto", anchor=E)
        self._bal_tree = tree

        for rubro in RUBROS_EGRESO:
            tree.insert("", "end", iid=rubro, values=(rubro, "0.00", ""))

        def _editar_egreso(event=None):
            sel = tree.selection()
            if sel:
                self._abrir_editor_egreso(tree, sel[0])

        tree.bind("<Double-1>", _editar_egreso)

        self.input_ingreso_trabajador = self._bal_entries["ingreso_trabajador"]
        self.input_ingreso_familiar_adicional = self._bal_entries["ingreso_familiar_adicional"]
        self.input_total_ingreso_familiar = self._bal_entries["total_ingreso_familiar"]
        self.input_egreso_grupo_familiar = self._bal_entries["egreso_grupo_familiar"]
        self.input_disponibilidad_economica = self._bal_entries["disponibilidad_economica"]

    def _abrir_editor_egreso(self, tree, rubro):
        monto_actual, obs_actual = tree.item(rubro, "values")[1], tree.item(rubro, "values")[2]
        win = self._ventana_modal(f"Egreso — {rubro}", 400, 180,
                                  resizable=False, modal=True)
        Label(win, text=rubro, font=(FONT, 12, "bold"),
              bg=self.bg_card, fg=self.primary).pack(pady=(15, 10))
        r1 = Frame(win, bg=self.bg_card); r1.pack(fill=X, padx=15)
        Label(r1, text="Monto:", font=(FONT, 10), bg=self.bg_card, fg=self.text, width=12, anchor=W).pack(side=LEFT)
        e_monto = Entry(r1, font=(FONT, 11), relief="solid", borderwidth=1)
        e_monto.pack(side=LEFT, fill=X, expand=True, ipady=3)
        e_monto.insert(0, monto_actual)
        r2 = Frame(win, bg=self.bg_card); r2.pack(fill=X, padx=15, pady=(8, 0))
        Label(r2, text="Observación:", font=(FONT, 10), bg=self.bg_card, fg=self.text, width=12, anchor=W).pack(side=LEFT)
        e_obs = Entry(r2, font=(FONT, 11), relief="solid", borderwidth=1)
        e_obs.pack(side=LEFT, fill=X, expand=True, ipady=3)
        e_obs.insert(0, obs_actual)

        def _guardar():
            valor = e_monto.get().strip()
            if not self._validar_decimal(valor, 10, 2):
                self._mensaje("showwarning",
                    "Monto inválido",
                    "Ingrese un monto positivo con hasta 2 decimales (ej.: 1500 o 1500,50).",
                    parent=win,
                )
                return
            monto = self._formatear_monto(valor) or "0.00"
            tree.item(rubro, values=(rubro, monto, e_obs.get().strip()))
            self._marcar_dirty()
            self._recalcular_balance()
            win.destroy()

        Button(win, text="Guardar", font=(FONT, 10, "bold"), bg=self.success, fg="white",
               relief="flat", borderwidth=0, cursor="hand2", command=_guardar).pack(pady=12, ipady=4)
        win.bind("<Return>", lambda e: _guardar())
        win.bind("<Escape>", lambda e: win.destroy())
        e_monto.focus_set()

    def _programar_recalculo(self, *_):
        if not hasattr(self, "_bal_tree"):
            return
        if self._recalculo_after is not None:
            try:
                self.root.after_cancel(self._recalculo_after)
            except Exception:
                pass
        self._recalculo_after = self.root.after(250, self._recalcular_balance)

    def _recalcular_balance(self):
        self._recalculo_after = None
        if not hasattr(self, "_bal_tree"):
            return
        try:
            if not self._bal_tree.winfo_exists():
                return
        except Exception:
            return
        total_ingreso, egreso_total, disponibilidad = calcular_balance(
            self._bal_entries["ingreso_trabajador"].get(),
            self._bal_entries["ingreso_familiar_adicional"].get(),
            [self._bal_tree.item(iid, "values")[1] for iid in self._bal_tree.get_children()],
        )
        for key, val in (
            ("total_ingreso_familiar", total_ingreso),
            ("egreso_grupo_familiar", egreso_total),
            ("disponibilidad_economica", disponibilidad),
        ):
            entry = self._bal_entries[key]
            entry.config(state=NORMAL)
            entry.delete(0, END)
            entry.insert(0, f"{float(val):.2f}")
            entry.config(state="readonly", readonlybackground=self.readonly_bg)

    def _crear_tab_familiares(self):
        p = self.tab_familiares
        self.familiares_panels = []

        Label(p, text="Grupo Familiar", font=(FONT, 13, "bold"),
              bg=self.bg_card, fg=self.primary).pack(anchor=W, pady=(15, 3), padx=19)
        Label(p, text="Agregue los familiares del funcionario", font=(FONT, 10),
              bg=self.bg_card, fg=self.text_sec).pack(anchor=W, padx=19, pady=(0, 3))
        Label(p, text="Nombres, Apellidos y Parentesco (marcados con *) son obligatorios. "
                      "Edad es opcional (1–120).", font=(FONT, 9), bg=self.bg_card,
              fg=self.text_sec).pack(anchor=W, padx=19, pady=(0, 8))

        footer_fam = Frame(p, bg=self.bg)
        footer_fam.pack(side=BOTTOM, fill=X, padx=19, pady=(8, 12))
        self._boton(footer_fam, "Agregar Familiar", self.crear_nuevo_panel_familiar,
                    "primary", icon="＋").pack(side=LEFT, ipady=3)

        canvas_container = Frame(p, bg=self.bg_card)
        canvas_container.pack(fill=BOTH, expand=True, padx=19)

        canvas = Canvas(canvas_container, bg=self.bg_card, highlightthickness=0)
        scroll = ttk.Scrollbar(canvas_container, orient=VERTICAL, command=canvas.yview)
        self.familiares_container = Frame(canvas, bg=self.bg_card)
        self.familiares_container.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=self.familiares_container, anchor=NW)

        def _resize_fam(event):
            canvas.itemconfig(win_id, width=event.width)

        canvas.bind("<Configure>", _resize_fam)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self._habilitar_scroll(canvas)
        self._registrar_canvas("familiares", canvas)

        self.empty_label = Label(
            self.familiares_container,
            text="No hay familiares agregados. Presione 'Agregar Familiar'.",
            font=(FONT, 10), bg=self.bg_card, fg=self.text_sec)
        self.empty_label.pack(pady=30)

    def _set_combo_preservando(self, combo, valor):
        valor = (valor or "").strip()
        if valor:
            actuales = list(combo.cget("values"))
            if valor not in actuales:
                combo.configure(values=actuales + [valor])
        combo.set(valor)

    def crear_nuevo_panel_familiar(self):
        self.empty_label.pack_forget()
        idx = len(self.familiares_panels)

        card = Frame(self.familiares_container, bg=self.bg_card,
                     highlightbackground=self.border, highlightthickness=1)
        card.pack(fill=X, pady=5)

        header = Frame(card, bg=self.primary)
        header.pack(fill=X)

        titulo = Label(header, text=f"Familiar #{idx + 1}", font=(FONT, 10, "bold"),
                       bg=self.primary, fg="white", padx=10)
        titulo.pack(side=LEFT, pady=4)

        boton_cerrar = Button(header, text="\u2715", font=(FONT, 9, "bold"),
                              bg=self.danger, fg="white", activebackground=self.danger_hover,
                              activeforeground="white", relief="flat", borderwidth=0,
                              cursor="hand2", command=lambda c=card: self._borrar_familiar(c))
        boton_cerrar.pack(side=RIGHT, padx=(0, 6), pady=2, ipadx=4)

        boton_colapsar = Button(header, text="\u25be", font=(FONT, 10, "bold"),
                                bg=self.primary, fg="white", activebackground=self.primary_hover,
                                activeforeground="white", relief="flat", borderwidth=0,
                                cursor="hand2")
        boton_colapsar.pack(side=RIGHT, padx=4, pady=2, ipadx=4)

        body = Frame(card, bg=self.bg_card)
        body.pack(fill=X, padx=12, pady=8)

        def alternar(event=None):
            if body.winfo_ismapped():
                body.pack_forget()
                boton_colapsar.config(text="\u25b8")
            else:
                body.pack(fill=X, padx=12, pady=8)
                boton_colapsar.config(text="\u25be")

        boton_colapsar.config(command=alternar)
        titulo.bind("<Button-1>", alternar)
        header.bind("<Double-1>", alternar)

        inputs = {}

        def make_campo(fila, label, col, colspan=1, obligatorio=False):
            self._etiqueta(body, label, obligatorio=obligatorio, font=(FONT, 9),
                           fg=self.text).grid(row=fila, column=col, sticky=W,
                                              padx=(0, 2), pady=(2, 1))
            e = self._entrada(body)
            e.grid(row=fila + 1, column=col, columnspan=colspan, sticky=EW,
                   padx=(0, 10), ipady=1)
            return e

        def make_combobox(fila, label, col, valores, colspan=1, obligatorio=False):
            self._etiqueta(body, label, obligatorio=obligatorio, font=(FONT, 9),
                           fg=self.text).grid(row=fila, column=col, sticky=W,
                                              padx=(0, 2), pady=(2, 1))
            cb = self._combo(body, valores)
            cb.grid(row=fila + 1, column=col, columnspan=colspan, sticky=EW,
                    padx=(0, 10), ipady=1)
            return cb

        inputs["nombre"] = make_campo(0, "Nombres:", 0, obligatorio=True)
        inputs["nombre"].config(
            validate="key",
            validatecommand=(self.root.register(self._validar_nombre), "%P"))
        inputs["apellido"] = make_campo(0, "Apellidos:", 2, obligatorio=True)
        inputs["apellido"].config(
            validate="key",
            validatecommand=(self.root.register(self._validar_nombre), "%P"))
        inputs["parentesco"] = make_combobox(
            0, "Parentesco:", 4, valores_catalogo("parentesco"), obligatorio=True)
        inputs["edad"] = make_campo(2, "Edad:", 0)
        inputs["edad"].config(
            validate="key",
            validatecommand=(self.root.register(self._validar_edad_familiar), "%P"))
        inputs["genero"] = make_combobox(2, "Género:", 2, ["Masculino", "Femenino"])
        inputs["estado_civil"] = make_combobox(
            2, "Estado Civil:", 4, valores_catalogo("estado_civil"))
        inputs["nivel_educacion"] = make_combobox(
            4, "Nivel Educación:", 0, valores_catalogo("nivel_educacion"))
        inputs["profesion"] = make_combobox(
            4, "Profesión/Oficio:", 2, valores_catalogo("profesion"))
        inputs["lugar_trabajo"] = make_campo(4, "Lugar Trabajo:", 4)
        inputs["ingreso_mensual"] = make_campo(6, "Ingreso Mensual (Bs.):", 0)
        inputs["ingreso_mensual"].config(
            validate="key",
            validatecommand=(self.root.register(self._validar_ingreso), "%P"))
        inputs["ingreso_mensual"].bind(
            "<FocusOut>",
            lambda e, w=inputs["ingreso_mensual"]: self._normalizar_monto_entry(w))
        inputs["observacion"] = make_campo(6, "Observación:", 2, colspan=3)

        for i in range(8):
            body.grid_rowconfigure(i, pad=2)
        for i in range(6):
            body.grid_columnconfigure(i, weight=1)

        card._titulo = titulo
        card._body = body
        card._toggle = boton_colapsar
        self.familiares_panels.append((card, inputs))
        self._vincular_dirty(card)
        self._marcar_dirty()

    def _renumerar_familiares(self):
        for i, (card, _) in enumerate(self.familiares_panels, start=1):
            titulo = getattr(card, "_titulo", None)
            if titulo is not None:
                titulo.config(text=f"Familiar #{i}")

    def _borrar_familiar(self, card, confirmar=True):
        idx = next((i for i, (c, _) in enumerate(self.familiares_panels) if c is card), None)
        if idx is None:
            return
        if confirmar and not self._mensaje("askyesno",
                "Eliminar familiar", "¿Eliminar este familiar del grupo?", parent=self.root):
            return
        card.destroy()
        self.familiares_panels.pop(idx)
        self._marcar_dirty()
        self._renumerar_familiares()
        if not self.familiares_panels:
            self.empty_label.pack(pady=30)

    def borrar_panel_familiar(self, idx):
        if 0 <= idx < len(self.familiares_panels):
            card, _ = self.familiares_panels[idx]
            self._borrar_familiar(card, confirmar=False)

    def _filtrar_pueblos(self, event=None):
        mun = self.input_municipio.get().strip()
        pueblos = [p["valor"] for p in cargar_catalogo("pueblo") if p["detalle"] == mun]
        self.input_pueblo.configure(values=pueblos)
        self.input_pueblo.set("")

    def _filtrar_pueblos_residencia(self, event=None):
        mun = self.input_residencia_municipio.get().strip()
        pueblos = [p["valor"] for p in cargar_catalogo("pueblo") if p["detalle"] == mun]
        self.input_residencia_pueblo.configure(values=pueblos)
        self.input_residencia_pueblo.set("")

    def guardar_funcionario(self):
        if not self._formulario_permitido(editando=bool(self.editando_cedula)):
            self._mensaje("showwarning",
                "Permisos", "Su rol no tiene permiso para guardar funcionarios",
                parent=self.root)
            return
        cedula = self.editando_cedula or normalizar_cedula(self.input_cedula.get())

        self._normalizar_monto_entry(self.input_ingreso_mensual)
        self._normalizar_monto_entry(self._bal_entries["ingreso_trabajador"])
        self._normalizar_monto_entry(self._bal_entries["ingreso_familiar_adicional"])

        detalles = self._faltantes_detallados()
        if detalles:
            self._ir_a_faltante(detalles[0])
            self._mensaje("showwarning",
                "Datos incompletos o invalidos",
                "Complete o corrija los siguientes datos:\n\n"
                + "\n".join(f"- {mensaje}" for mensaje, _, _ in detalles),
                parent=self.root,
            )
            return

        if not self.editando_cedula:
            existentes = cargar_funcionarios(incluir_inactivos=True)
            for ex in existentes:
                if normalizar_cedula(ex.cedula) == cedula:
                    self._mensaje("showwarning","Error", f"La cedula {cedula} ya existe en el sistema", parent=self.root)
                    return

        telefono = solo_digitos(self.input_telefono.get())

        altura = self.input_altura.get().strip()
        if altura:
            altura = normalizar_altura_cm(altura)
            if not altura.isdigit() or not 50 <= int(altura) <= 250:
                self._mensaje("showwarning", "Altura inválida",
                              "Ingrese la altura en centímetros (50 a 250).",
                              parent=self.root)
                return

        peso = self.input_peso.get().strip().replace(",", ".")

        f = Funcionario(
            cedula, self.input_nombre.get().strip(), self.input_apellido.get().strip(),
            self.input_fecha_nacimiento.get().strip(), self.input_edad.get().strip(),
            telefono, peso, altura, self.input_estado_civil.get().strip(),
            self.input_residencia.get().strip()
        )
        f.operadora = self.input_operadora.get().strip()
        f.genero = self.input_genero.get().strip()
        f.residencia_municipio = self.input_residencia_municipio.get().strip()
        f.residencia_pueblo = self.input_residencia_pueblo.get().strip()
        f.municipio = self.input_municipio.get().strip()
        f.pueblo = self.input_pueblo.get().strip()
        f.condicion_vivienda = self.input_condicion_vivienda.get().strip()

        f.datos_laborales(
            self.input_jerarquia.get().strip(), detalle_de_lugar(self.input_lugar_servicio.get().strip()),
            self.input_tiempo_servicio.get().strip(), self._normalizar_monto(self.input_ingreso_mensual.get())
        )
        f.plan_vivienda(
            self.posee_terreno.get(),
            self.input_ubicacion_terreno.get().strip() if self.posee_terreno.get() == "SI" else "",
            self.input_condicion_vivienda.get().strip(),
            self.input_municipio.get().strip(), self.input_pueblo.get().strip(),
            self.necesidad_habiacion.get(),
            self.organismo_publico.get() if self.gestion_organismo.get() == "SI" else "NO",
            self.organismo_privado.get() if self.gestion_organismo.get() == "SI" else "NO",
            self.gestion_organismo.get(), self.input_fecha_gestion.get().strip(),
            self.input_organismo_publico_otro.get().strip() if self.organismo_publico.get() == "Otra" else "",
            self.input_organismo_privado_otro.get().strip() if self.organismo_privado.get() == "Otra" else ""
        )

        ambiente = (f"Sala:{self.input_num_sala.get()}, Sala-Comedor:{self.input_num_sala_comedor.get()}, "
                    f"Cocina:{self.input_num_cocina.get()}, Cocina-Comedor:{self.input_num_cocina_comedor.get()}, "
                    f"Bano:{self.input_num_bano.get()}, Dormitorios:{self.input_num_dormitorio.get()}, "
                    f"Lavadero:{self.input_num_lavadero.get()}, Patio / Terraza:{self.input_num_patio_terraza.get()}, "
                    f"Frente / Porche:{self.input_num_frente_porche.get()}, "
                    f"Garaje / Estacionamiento:{self.input_num_garaje_estacionamiento.get()}, "
                    f"Depósito / Almacén:{self.input_num_deposito_almacen.get()}")

        servicios = (f"Agua:{self._serv_vars['serv_agua'].get()}, Cloaca:{self._serv_vars['serv_cloaca'].get()}, "
                     f"Alumbrado:{self._serv_vars['serv_alumbrado'].get()}, Aseo:{self._serv_vars['serv_aseo'].get()}, "
                     f"Telefono:{self._serv_vars['serv_telefono'].get()}, Ninguno:{self._serv_vars['serv_ninguno'].get()}, "
                     f"Otros:{self._serv_vars['serv_otro'].get()}, Especifique:{self._estado_entries['serv_especifico'].get()}")

        def _checked(store):
            return ", ".join(k for k, v in store.items() if v.get())

        materiales = f"Pared: {_checked(self._mat_pared_vars)} | Techo: {_checked(self._mat_techo_vars)} | Piso: {_checked(self._mat_piso_vars)}"
        serv_comunidad = _checked(self._mat_serv_com_vars)

        f.estado_vivienda(self.tenencia_tierra.get(), ambiente, self.input_tiempo_ocupacion.get().strip(),
                          servicios, materiales, serv_comunidad)
        f.posee_vivienda = self.posee_vivienda.get()
        f.tenencia_tierra_otra = self.input_tenencia_tierra_otra.get().strip()

        # Balance socio-económico (recalcula totales antes de guardar)
        montos, egresos = self._montos_balance_para_guardar()
        f.balance_socioeconomico(*montos, egresos)

        for panel, inputs in self.familiares_panels:
            fam = Familiar(
                inputs["nombre"].get().strip(), inputs["apellido"].get().strip(),
                inputs["parentesco"].get().strip(), self._normalizar_edad_familiar(inputs["edad"].get()),
                inputs["genero"].get().strip(), inputs["estado_civil"].get().strip(),
                inputs["nivel_educacion"].get().strip(), inputs["profesion"].get().strip(),
                inputs["lugar_trabajo"].get().strip(), self._normalizar_monto(inputs["ingreso_mensual"].get()),
                inputs["observacion"].get().strip()
            )
            f.agregar_familiar(fam)

        f.activo = 1
        if self.editando_cedula:
            original = cargar_funcionarios(incluir_inactivos=True, cedula=cedula)
            if not original:
                self._mensaje("showerror","Error",
                              "El funcionario que está editando ya no existe.", parent=self.root)
                return
            f.activo = original[0].activo
            accion = "MODIFICAR"
        else:
            accion = "CREAR"
        try:
            guardar_funcionarios(
                [f],
                usuario=self.usuario_actual,
                accion=accion,
                detalle=f"Funcionario {f.nombre} {f.apellido} - Cédula {f.cedula}",
            )
        except Exception as e:
            self._mensaje("showerror","Error", f"No se pudo guardar el funcionario:\n{e}", parent=self.root)
            return

        self.editando_cedula = None
        self._formulario_dirty = False
        self._mensaje("showinfo","Exito", "Funcionario guardado correctamente", parent=self.root)
        self.mostrar_pagina_principal()

    def limpiar_campos(self):
        self.mostrar_registrar_usuario()

    def editar_funcionario(self, cedula=None):
        if not self._formulario_permitido(editando=True):
            self._mensaje("showwarning",
                "Permisos", "Su rol no tiene permiso para modificar funcionarios",
                parent=self.root)
            return
        if cedula is None:
            sel = self.tree.selection()
            if not sel: return
            cedula = sel[0]
        for f in self.funcionarios:
            if f.cedula == cedula:
                self._cargar_datos_en_formulario(f)
                return

    def _cargar_datos_en_formulario(self, f):
        self.mostrar_registrar_usuario(funcionario=f)

        self.input_cedula.config(state=NORMAL)
        self.input_cedula.delete(0, END)
        self.input_cedula.insert(0, solo_digitos(f.cedula)[:8])
        self.input_cedula.config(state="readonly")

        self.input_nombre.delete(0, END); self.input_nombre.insert(0, f.nombre)
        self.input_apellido.delete(0, END); self.input_apellido.insert(0, f.apellido)
        self.input_fecha_nacimiento.delete(0, END); self.input_fecha_nacimiento.insert(0, f.fecha_nacimiento)
        self._calcular_edad()

        prefijo, abonado = dividir_telefono(f.telefono)
        op_guardada = (getattr(f, "operadora", "") or "").strip()
        if not (len(op_guardada) == 3 and op_guardada.isdigit()):
            op_guardada = prefijo
        self.input_operadora.set(op_guardada)
        self.input_telefono.delete(0, END)
        self.input_telefono.insert(0, self._formatear_telefono(abonado))

        self.input_peso.delete(0, END); self.input_peso.insert(0, f.peso)
        self.input_altura.delete(0, END); self.input_altura.insert(0, normalizar_altura_cm(f.altura))
        self.input_estado_civil.set(f.estado_civil)
        self.input_genero.set(getattr(f, "genero", "") or "")
        self.input_municipio.set(f.municipio or "")
        self._filtrar_pueblos()
        self.input_pueblo.set(f.pueblo or "")
        self.input_condicion_vivienda.set(f.condicion_vivienda or "")
        self.input_residencia.delete(0, END); self.input_residencia.insert(0, f.residencia)
        self.input_residencia_municipio.set(getattr(f, "residencia_municipio", "") or "")
        self._filtrar_pueblos_residencia()
        self.input_residencia_pueblo.set(getattr(f, "residencia_pueblo", "") or "")

        self.input_jerarquia.set(getattr(f, "jerarquia", ""))
        self.input_tiempo_servicio.set(self._normalizar_tiempo_servicio(getattr(f, "tiempo_servicio", "")))
        self.input_lugar_servicio.set(lugar_por_detalle(getattr(f, "lugar_presta_servicio", "")))
        self.input_ingreso_mensual.delete(0, END)
        self.input_ingreso_mensual.insert(0, self._normalizar_monto(getattr(f, "salario_mensual", "")))

        self.posee_terreno.set(getattr(f, "terreno_propio", "") or "NO")
        self.posee_vivienda.set(getattr(f, "posee_vivienda", "") or "NO")
        self.necesidad_habiacion.set(getattr(f, "necesidad_vivienda", "") or "Vivienda")
        self.gestion_organismo.set(getattr(f, "gestion_organismo_oficial", "") or "NO")
        self.organismo_publico.set(getattr(f, "organismo_publico", "") or "NO")
        self.organismo_privado.set(getattr(f, "organismo_privado", "") or "NO")
        self._set_entry_text(self.input_organismo_publico_otro, getattr(f, "organismo_publico_otro", "") or "")
        self._set_entry_text(self.input_organismo_privado_otro, getattr(f, "organismo_privado_otro", "") or "")
        self.input_municipio.set(f.municipio or "")
        self._filtrar_pueblos()
        self.input_pueblo.set(f.pueblo or "")
        self._set_entry_text(self.input_ubicacion_terreno,
                             getattr(f, "ubicacion_terreno", "") or "")
        self.input_condicion_vivienda.set(f.condicion_vivienda or "")
        self.input_fecha_gestion.delete(0, END); self.input_fecha_gestion.insert(0, f.fecha_gestion or "")
        self._actualizar_dependencias_plan_vivienda()

        tenencia = getattr(f, "tenencia_tierra", "") or "NO"
        self.tenencia_tierra.set(tenencia)
        otro = (getattr(f, "tenencia_tierra_otra", "") or "").strip()
        if tenencia != "Otra":
            otro = ""
        self._set_combo_preservando(self.input_tenencia_tierra_otra, otro)
        self._set_combo_preservando(
            self.input_tiempo_ocupacion,
            (getattr(f, "tiempo_ocupacion", "") or "").strip(),
        )
        self._actualizar_tenencia_tierra()

        # Restaurar ambientes desde el string "Sala:2, Sala-Comedor:1, ..."
        amb_map = {
            "Sala": "input_num_sala", "Sala-Comedor": "input_num_sala_comedor",
            "Cocina": "input_num_cocina", "Cocina-Comedor": "input_num_cocina_comedor",
            "Bano": "input_num_bano", "Dormitorios": "input_num_dormitorio",
            "Lavadero": "input_num_lavadero", "Patio / Terraza": "input_num_patio_terraza",
            "Frente / Porche": "input_num_frente_porche",
            "Garaje / Estacionamiento": "input_num_garaje_estacionamiento",
            "Depósito / Almacén": "input_num_deposito_almacen",
        }
        raw_amb = getattr(f, "ambiente_vivienda", "") or ""
        for part in raw_amb.split(", "):
            if ":" not in part:
                continue
            key, val = part.split(":", 1)
            attr = amb_map.get(key.strip())
            if attr:
                w = getattr(self, attr)
                w.delete(0, END)
                normalizado = self._valor_ambiente(val)
                if normalizado:
                    w.insert(0, normalizado)

        self._cargando_servicios = True
        if getattr(f, "servicio_vivienda_disponible", ""):
            for part in f.servicio_vivienda_disponible.split(", "):
                if ":" not in part: continue
                key, val = part.split(":", 1)
                key_map = {"Agua":"serv_agua","Cloaca":"serv_cloaca","Alumbrado":"serv_alumbrado",
                           "Aseo":"serv_aseo","Telefono":"serv_telefono","Ninguno":"serv_ninguno","Otros":"serv_otro"}
                k = key_map.get(key)
                if k in self._serv_vars:
                    self._serv_vars[k].set(val.strip())
                elif k == "serv_especifico" or key == "Especifique":
                    self._estado_entries["serv_especifico"].delete(0, END)
                    self._estado_entries["serv_especifico"].insert(0, val.strip())
        self._cargando_servicios = False
        self._actualizar_serv_especifico()

        def _set_checkboxes_by_section(store, raw, section):
            if not raw:
                return
            for chunk in raw.split(" | "):
                if ":" not in chunk:
                    continue
                name, vals = chunk.split(":", 1)
                if name.strip() != section:
                    continue
                for v in vals.split(", "):
                    v = v.strip()
                    if v in store:
                        store[v].set(1)

        raw_mat = getattr(f, "materiales_vivienda", "") or ""
        _set_checkboxes_by_section(self._mat_pared_vars, raw_mat, "Pared")
        _set_checkboxes_by_section(self._mat_techo_vars, raw_mat, "Techo")
        _set_checkboxes_by_section(self._mat_piso_vars, raw_mat, "Piso")
        raw_com = getattr(f, "servicio_comunidad", "") or ""
        if raw_com:
            for v in raw_com.split(", "):
                v = v.strip()
                if v in self._mat_serv_com_vars:
                    self._mat_serv_com_vars[v].set(1)

        # Balance socio-económico
        for key in ("ingreso_trabajador", "ingreso_familiar_adicional",
                    "total_ingreso_familiar", "egreso_grupo_familiar", "disponibilidad_economica"):
            entry = self._bal_entries[key]
            entry.config(state=NORMAL)
            entry.delete(0, END)
            valor = getattr(f, key, "0") or "0"
            if key in ("ingreso_trabajador", "ingreso_familiar_adicional"):
                valor = self._formatear_monto(valor)
            entry.insert(0, valor)
            if key in ("total_ingreso_familiar", "egreso_grupo_familiar",
                       "disponibilidad_economica"):
                entry.config(state="readonly", readonlybackground=self.readonly_bg)

        for iid in self._bal_tree.get_children():
            self._bal_tree.item(iid, values=(iid, "0", ""))
        for e in (getattr(f, "egresos_mensuales", None) or cargar_egresos(f.cedula)):
            rubro = e.get("rubro", "")
            if rubro in self._bal_tree.get_children() or rubro in RUBROS_EGRESO:
                if self._bal_tree.exists(rubro):
                    self._bal_tree.item(rubro, values=(rubro, e.get("monto", "0"), e.get("observacion", "")))
        self._recalcular_balance()

        edades_invalidas = []
        for idx, fam in enumerate(getattr(f, "grupo_familiar", None) or [], start=1):
            self.crear_nuevo_panel_familiar()
            panel, inputs = self.familiares_panels[-1]
            inputs["nombre"].delete(0, END); inputs["nombre"].insert(0, fam.nombre)
            inputs["apellido"].delete(0, END); inputs["apellido"].insert(0, fam.apellido)
            self._set_combo_preservando(inputs["parentesco"], fam.parentesco)
            edad = str(fam.edad or "").strip()
            if edad and not self._edad_familiar_valida(edad):
                edades_invalidas.append(str(idx))
                edad = ""
            else:
                edad = self._normalizar_edad_familiar(edad)
            inputs["edad"].delete(0, END); inputs["edad"].insert(0, edad)
            self._set_combo_preservando(inputs["genero"], fam.genero)
            self._set_combo_preservando(inputs["estado_civil"], fam.estado_civil)
            self._set_combo_preservando(inputs["nivel_educacion"], fam.nivel_educacion)
            self._set_combo_preservando(inputs["profesion"], fam.profesion_oficio)
            inputs["lugar_trabajo"].delete(0, END); inputs["lugar_trabajo"].insert(0, fam.lugar_trabajo)
            inputs["ingreso_mensual"].delete(0, END); inputs["ingreso_mensual"].insert(0, self._normalizar_monto(fam.ingreso_mensual))
            inputs["observacion"].delete(0, END); inputs["observacion"].insert(0, fam.observacion)

        self._formulario_dirty = False
        if edades_invalidas:
            self._mensaje("showwarning",
                "Edad familiar invalida",
                "Se dejaron vacias las edades invalidas de los familiares: "
                + ", ".join(edades_invalidas)
                + ". Corrijalas si corresponde.",
                parent=self.root,
            )

    def cerrar_sesion(self):
        if not self._confirmar_descartar():
            return
        self._cancelar_temporizadores()
        self.usuario_actual = None
        self.usuario_rol = None
        self.funcionarios = []
        self.familiares_panels = []
        self._formulario_activo = False
        self._formulario_dirty = False
        self.editando_cedula = None
        self.mostrar_inactivos = False
        self.inicio_sesion()

    def _contar_uso_catalogo(self, tipo, valor, detalle=""):
        usados = 0
        for f in cargar_funcionarios(incluir_inactivos=True):
            if tipo == "estado_civil":
                if (f.estado_civil or "").strip().lower() == valor.lower():
                    usados += 1
            elif tipo == "jerarquia":
                if (getattr(f, "jerarquia", "") or "").strip().lower() == valor.lower():
                    usados += 1
            elif tipo == "lugar_servicio":
                actual = (getattr(f, "lugar_presta_servicio", "") or "").strip().lower()
                if actual and actual in (detalle.lower(), valor.lower()):
                    usados += 1
            elif tipo == "condicion_vivienda":
                if (getattr(f, "condicion_vivienda", "") or "").strip().lower() == valor.lower():
                    usados += 1
            elif tipo == "municipio":
                if ((getattr(f, "municipio", "") or "").strip().lower() == valor.lower()
                        or (getattr(f, "residencia_municipio", "") or "").strip().lower() == valor.lower()):
                    usados += 1
            elif tipo == "pueblo":
                if ((getattr(f, "pueblo", "") or "").strip().lower() == valor.lower()
                        or (getattr(f, "residencia_pueblo", "") or "").strip().lower() == valor.lower()):
                    usados += 1
            for fam in (getattr(f, "grupo_familiar", None) or []):
                if tipo == "parentesco":
                    if (fam.parentesco or "").strip().lower() == valor.lower():
                        usados += 1
                elif tipo == "nivel_educacion":
                    if (fam.nivel_educacion or "").strip().lower() == valor.lower():
                        usados += 1
                elif tipo == "profesion":
                    if (fam.profesion_oficio or "").strip().lower() == valor.lower():
                        usados += 1
        return usados

    def _pueblos_del_municipio(self, valor):
        buscado = (valor or "").strip().lower()
        return [
            registro["valor"]
            for registro in cargar_catalogo("pueblo")
            if (registro.get("detalle") or "").strip().lower() == buscado
        ]

    def _contar_uso_operadora(self, prefijo):
        usados = 0
        for f in cargar_funcionarios(incluir_inactivos=True):
            op = (getattr(f, "operadora", "") or "").strip()
            pre, _ = dividir_telefono(getattr(f, "telefono", "") or "")
            op_valido = len(op) == 3 and op.isdigit()
            if op == prefijo or (not op_valido and pre == prefijo):
                usados += 1
        return usados

    def abrir_catalogos(self):
        if not self._sesion_valida():
            self.inicio_sesion()
            return
        if self.usuario_rol not in ("admin", "subadmin"):
            self._mensaje("showwarning",
                "Permisos", "Solo administradores pueden gestionar catálogos",
                parent=self.root)
            return
        if getattr(self, "_formulario_dirty", False):
            self._mensaje("showwarning", "Cambios sin guardar",
                          "Guarde o descarte el formulario antes de modificar catálogos.",
                          parent=self.root)
            return
        win = self._ventana_modal("Gestión de Catálogos", 920, 540, modal=True)
        win.minsize(760, 460)
        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Destroy>", lambda e, w=win: self._recargar_formulario_tras_catalogos()
                 if e.widget is w else None)

        pie = Frame(win, bg=self.bg_card)
        pie.pack(side=BOTTOM, fill=X, pady=(0, 10))
        Button(pie, text="Cerrar", font=(FONT, 10), bg=self.text_sec, fg="white",
               relief="flat", borderwidth=0, cursor="hand2", command=win.destroy).pack(ipady=4)

        cuerpo = Frame(win, bg=self.bg_card)
        cuerpo.pack(fill=BOTH, expand=True, padx=10, pady=(10, 4))

        nav = Frame(cuerpo, bg=self.bg_card)
        nav.pack(side=LEFT, fill=Y, padx=(0, 8))
        lista = Listbox(nav, font=(FONT, 10), activestyle="none", width=22,
                        bg=self.bg_card, fg=self.text, borderwidth=0,
                        highlightthickness=1, highlightbackground=self.border,
                        selectbackground=self.selected_bg,
                        selectforeground=self.primary, exportselection=False)
        lista.pack(fill=BOTH, expand=True)

        contenedor = Frame(cuerpo, bg=self.bg_card)
        contenedor.pack(side=LEFT, fill=BOTH, expand=True)
        contenedor.grid_rowconfigure(0, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        paginas = []
        self._catalog_nav = lista
        self._catalog_pages = paginas
        self._catalogo_activo = 0

        def mostrar_pagina(indice=None):
            if indice is None:
                seleccion = lista.curselection()
                if not seleccion:
                    return
                indice = seleccion[0]
            if not 0 <= indice < len(paginas):
                return
            paginas[indice].tkraise()
            self._catalogo_activo = indice
            lista.selection_clear(0, END)
            lista.selection_set(indice)
            lista.activate(indice)
            lista.see(indice)

        lista.bind("<<ListboxSelect>>", lambda e: mostrar_pagina())

        def crear_pagina(titulo):
            pagina = Frame(contenedor, bg=self.bg_card)
            pagina.grid(row=0, column=0, sticky="nsew")
            paginas.append(pagina)
            lista.insert(END, titulo)
            return pagina

        def pedir_datos(titulo, campos, mensaje_detalle="La dirección es obligatoria."):
            dlg = self._ventana_modal(
                f"Agregar a {titulo}", 460, 250 if len(campos) > 1 else 210,
                resizable=False, parent=win, modal=True,
            )

            entradas = {}
            for i, campo in enumerate(campos):
                clave, etiqueta = campo[0], campo[1]
                opciones = campo[2] if len(campo) > 2 else None
                Label(dlg, text=etiqueta, font=(FONT, 10), bg=self.bg_card, fg=self.text).grid(
                    row=i, column=0, sticky=W, padx=(12, 6), pady=(12 if i == 0 else 6, 2))
                if opciones:
                    entry = ttk.Combobox(dlg, values=opciones, state="readonly",
                                         font=(FONT, 11), width=30)
                else:
                    entry = Entry(dlg, font=(FONT, 11), relief="solid", borderwidth=1,
                                  highlightbackground=self.border, highlightthickness=1, width=32)
                entry.grid(row=i, column=1, sticky=EW, padx=(6, 12),
                           pady=(12 if i == 0 else 6, 2), ipady=3)
                entradas[clave] = entry
            dlg.grid_columnconfigure(1, weight=1)

            resultado = {"ok": False}

            def guardar():
                valores = {k: e.get().strip() for k, e in entradas.items()}
                if "valor" in valores and not valores["valor"]:
                    self._mensaje("showwarning","Error", "El valor es obligatorio.", parent=dlg)
                    return
                if "detalle" in valores and not valores["detalle"]:
                    self._mensaje("showwarning","Error", mensaje_detalle, parent=dlg)
                    return
                if "prefijo" in valores:
                    if not valores["prefijo"]:
                        self._mensaje("showwarning","Error", "El prefijo es obligatorio.", parent=dlg)
                        return
                    if len(valores["prefijo"]) != 3 or not valores["prefijo"].isdigit():
                        self._mensaje("showwarning","Error", "El prefijo debe tener exactamente 3 dígitos.", parent=dlg)
                        return
                    if not valores.get("operadora"):
                        self._mensaje("showwarning","Error", "El nombre de la operadora es obligatorio.", parent=dlg)
                        return
                resultado.update(valores)
                resultado["ok"] = True
                dlg.destroy()

            def cancelar():
                dlg.destroy()

            dlg.bind("<Return>", lambda e: guardar())
            dlg.bind("<Escape>", lambda e: cancelar())

            barra = Frame(dlg, bg=self.bg_card)
            barra.grid(row=len(campos), column=0, columnspan=2, sticky=EW, padx=12, pady=(8, 12))
            Button(barra, text="Guardar", font=(FONT, 10), bg=self.success, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2", command=guardar).pack(
                       side=LEFT, padx=(0, 6), ipady=4)
            Button(barra, text="Cancelar", font=(FONT, 10), bg=self.text_sec, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2", command=cancelar).pack(side=LEFT, ipady=4)

            entradas[list(entradas)[0]].focus_set()
            dlg.wait_window()
            _activar_modal(win)
            return resultado if resultado["ok"] else None

        def crear_tab_catalogo(tipo, titulo):
            tab = crear_pagina(titulo)
            es_pueblo = tipo == "pueblo"
            es_profesion = tipo == "profesion"
            con_detalle = tipo in ("lugar_servicio", "pueblo", "profesion")

            cols = ("valor", "detalle") if con_detalle else ("valor",)
            titulos = {
                "valor": "Pueblo/Sector" if es_pueblo
                else ("Profesión/Oficio" if es_profesion
                      else ("Estación" if con_detalle else "Valor"))
            }
            anchos = {"valor": 620}
            if con_detalle:
                titulos["detalle"] = (
                    "Municipio" if es_pueblo
                    else ("Categoría" if es_profesion else "Dirección")
                )
                anchos = ({"valor": 320, "detalle": 300} if es_profesion
                          else {"valor": 190, "detalle": 430})
            tree = self._crear_tabla(
                tab, cols, titulos=titulos, anchos=anchos,
                height=12, padx=10, pady=(10, 4),
            )

            def refrescar():
                for item in tree.get_children():
                    tree.delete(item)
                registros = cargar_catalogo(tipo)
                for reg in registros:
                    if con_detalle:
                        tree.insert("", "end", iid=reg["valor"],
                                    values=(reg["valor"], reg["detalle"] or ""))
                    else:
                        tree.insert("", "end", iid=reg["valor"], values=(reg["valor"],))
                self._actualizar_vacio(tree, len(registros))

            def agregar():
                if es_pueblo:
                    municipios = valores_catalogo("municipio")
                    if not municipios:
                        self._mensaje("showwarning",
                            "Error",
                            "Registre al menos un municipio antes de agregar pueblos.",
                            parent=win,
                        )
                        return
                    campos = [("valor", "Pueblo/Sector:"),
                              ("detalle", "Municipio:", municipios)]
                    mensaje_detalle = "El municipio es obligatorio."
                elif es_profesion:
                    campos = [("valor", "Profesión/Oficio:"),
                              ("detalle", "Categoría:")]
                    mensaje_detalle = "La categoría es obligatoria."
                elif con_detalle:
                    campos = [("valor", "Valor:"), ("detalle", "Dirección:")]
                    mensaje_detalle = "El municipio es obligatorio."
                else:
                    campos = [("valor", "Valor:")]
                    mensaje_detalle = ""
                datos = pedir_datos(
                    titulo, campos,
                    mensaje_detalle=mensaje_detalle,
                )
                if not datos:
                    return
                valor = datos["valor"]
                detalle = datos.get("detalle", "")
                existentes = cargar_catalogo(tipo)
                if any((r["valor"] or "").strip().lower() == valor.lower() for r in existentes):
                    self._mensaje("showwarning","Error", f"'{valor}' ya existe en {titulo}.", parent=win)
                    return
                if es_pueblo:
                    municipio = next(
                        (m for m in valores_catalogo("municipio")
                         if m.lower() == detalle.lower()),
                        None,
                    )
                    if municipio is None:
                        self._mensaje("showwarning",
                            "Error",
                            "El municipio indicado no existe en el catálogo.",
                            parent=win,
                        )
                        return
                    detalle = municipio
                elif tipo == "lugar_servicio" and any(
                    (r["detalle"] or "").strip().lower() == detalle.lower()
                    for r in existentes
                ):
                    self._mensaje("showwarning","Error", "La dirección ya está registrada.", parent=win)
                    return
                try:
                    agregar_catalogo(tipo, valor, detalle, usuario=self.usuario_actual)
                except Exception as e:
                    self._mensaje("showerror","Error", str(e), parent=win)
                    return
                refrescar()
                self._mensaje("showinfo","Listo", f"'{valor}' agregado.", parent=win)

            def eliminar():
                sel = tree.selection()
                if not sel:
                    self._mensaje("showwarning","Error", "Seleccione un valor para eliminar.", parent=win)
                    return
                valor = sel[0]
                detalle = ""
                for reg in cargar_catalogo(tipo):
                    if reg["valor"] == valor:
                        detalle = reg["detalle"] or ""
                        break
                if tipo == "municipio":
                    asociados = self._pueblos_del_municipio(valor)
                    if asociados:
                        muestra = ", ".join(asociados[:8])
                        if len(asociados) > 8:
                            muestra += ", ..."
                        self._mensaje("showwarning",
                            "No se puede eliminar",
                            f"'{valor}' tiene {len(asociados)} pueblo(s)/sector(es) "
                            f"asociado(s):\n{muestra}\n\n"
                            "Elimine o reasigne esos pueblos antes de eliminarlo.",
                            parent=win)
                        return
                usados = self._contar_uso_catalogo(tipo, valor, detalle)
                if usados:
                    self._mensaje("showwarning",
                        "No se puede eliminar",
                        f"'{valor}' está asignado a {usados} funcionario(s).\n"
                        "Cambie esos registros antes de eliminarlo.",
                        parent=win)
                    return
                if not self._mensaje("askyesno","Confirmar", f"¿Eliminar '{valor}'?", parent=win):
                    return
                try:
                    eliminar_catalogo(tipo, valor, usuario=self.usuario_actual)
                except ValueError as exc:
                    self._mensaje("showwarning", "No se puede eliminar", str(exc), parent=win)
                    return
                refrescar()

            barra = Frame(tab, bg=self.bg_card)
            barra.pack(fill=X, padx=10, pady=(0, 10))
            Button(barra, text="Agregar", font=(FONT, 10), bg=self.success, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2", command=agregar).pack(
                       side=LEFT, padx=(0, 6), ipady=4)
            Button(barra, text="Eliminar", font=(FONT, 10), bg=self.danger, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2", command=eliminar).pack(side=LEFT, ipady=4)

            refrescar()

        crear_tab_catalogo("estado_civil", "Estado Civil")
        crear_tab_catalogo("jerarquia", "Jerarquía")
        crear_tab_catalogo("lugar_servicio", "Estaciones Policiales")
        crear_tab_catalogo("parentesco", "Parentesco")
        crear_tab_catalogo("nivel_educacion", "Nivel de Educación")
        crear_tab_catalogo("profesion", "Profesiones y Oficios")
        crear_tab_catalogo("condicion_vivienda", "Condición Vivienda")
        crear_tab_catalogo("municipio", "Municipios")
        crear_tab_catalogo("pueblo", "Pueblos/Sectores")

        tab_op = crear_pagina("Operadoras")
        tree_op = self._crear_tabla(
            tab_op, ("prefijo", "operadora"),
            titulos={"prefijo": "Prefijo", "operadora": "Operadora"},
            anchos={"prefijo": 120, "operadora": 480},
            height=12, padx=10, pady=(10, 4),
        )

        def refrescar_op():
            for item in tree_op.get_children():
                tree_op.delete(item)
            operadoras = sorted(cargar_operadoras(), key=lambda x: x["prefijo"])
            for op in operadoras:
                tree_op.insert("", "end", iid=op["prefijo"],
                               values=(op["prefijo"], op["operadora"]))
            self._actualizar_vacio(tree_op, len(operadoras))

        def agregar_op():
            datos = pedir_datos("Operadoras", [("prefijo", "Prefijo:"), ("operadora", "Operadora:")])
            if not datos:
                return
            prefijo = datos["prefijo"]
            operadora = datos["operadora"]
            if any(op["prefijo"] == prefijo for op in cargar_operadoras()):
                self._mensaje("showwarning","Error", f"El prefijo {prefijo} ya existe.", parent=win)
                return
            try:
                agregar_operadora(prefijo, operadora, usuario=self.usuario_actual)
            except Exception as e:
                self._mensaje("showerror","Error", str(e), parent=win)
                return
            refrescar_op()
            self._mensaje("showinfo","Listo", f"Operadora {operadora} agregada.", parent=win)

        def eliminar_op():
            sel = tree_op.selection()
            if not sel:
                self._mensaje("showwarning","Error", "Seleccione una operadora para eliminar.", parent=win)
                return
            prefijo = sel[0]
            usados = self._contar_uso_operadora(prefijo)
            if usados:
                self._mensaje("showwarning",
                    "No se puede eliminar",
                    f"El prefijo {prefijo} está asignado a {usados} funcionario(s).\n"
                    "Cambie esos registros antes de eliminarlo.",
                    parent=win)
                return
            if not self._mensaje("askyesno","Confirmar", f"¿Eliminar el prefijo {prefijo}?", parent=win):
                return
            try:
                eliminar_operadora(prefijo, usuario=self.usuario_actual)
            except ValueError as exc:
                self._mensaje("showwarning", "No se puede eliminar", str(exc), parent=win)
                return
            refrescar_op()

        barra_op = Frame(tab_op, bg=self.bg_card)
        barra_op.pack(fill=X, padx=10, pady=(0, 10))
        Button(barra_op, text="Agregar", font=(FONT, 10), bg=self.success, fg="white",
               relief="flat", borderwidth=0, cursor="hand2", command=agregar_op).pack(
                   side=LEFT, padx=(0, 6), ipady=4)
        Button(barra_op, text="Eliminar", font=(FONT, 10), bg=self.danger, fg="white",
               relief="flat", borderwidth=0, cursor="hand2", command=eliminar_op).pack(side=LEFT, ipady=4)

        refrescar_op()
        mostrar_pagina(0)

    def gestionar_usuarios(self):
        if not self._sesion_valida():
            self.inicio_sesion()
            return
        if self.usuario_rol != "admin":
            self._mensaje("showwarning",
                "Permisos", "Solo el administrador puede gestionar usuarios", parent=self.root)
            return

        win = self._ventana_modal("Gestión de Usuarios", 500, 400, modal=True)
        win.bind("<Escape>", lambda e: win.destroy())

        Label(win, text="Usuarios del Sistema", font=(FONT, 14, "bold"),
              bg=self.bg_card, fg=self.primary).pack(pady=(15, 10))

        btn_frame = Frame(win, bg=self.bg_card)
        btn_frame.pack(side=BOTTOM, fill=X, padx=15, pady=10)

        frame = Frame(win, bg=self.bg_card)
        frame.pack(fill=BOTH, expand=True, padx=15)

        columns = ("Usuario", "Rol")
        tree = self._crear_tabla(
            frame, columns,
            titulos={"Usuario": "Usuario", "Rol": "Rol"},
            anchos={"Usuario": 200, "Rol": 150},
            height=8, padx=0, pady=0,
        )

        def cargar_usuarios():
            for item in tree.get_children():
                tree.delete(item)
            usuarios = obtener_usuarios()
            for u in usuarios:
                tree.insert("", "end", iid=u["username"], values=(u["username"], u["rol"]))
            self._actualizar_vacio(tree, len(usuarios))

        cargar_usuarios()

        def agregar_usuario():
            dlg = self._ventana_modal("Agregar Usuario", 500, 260,
                                      resizable=False, parent=win, modal=True)

            entradas = {}
            campos = (("username", "Usuario:"), ("password", "Contraseña:"))
            for i, (clave, etiqueta) in enumerate(campos):
                Label(dlg, text=etiqueta, font=(FONT, 10), bg=self.bg_card,
                      fg=self.text).grid(row=i, column=0, sticky=W, padx=(12, 6),
                                        pady=(12 if i == 0 else 6, 2))
                entry = Entry(dlg, font=(FONT, 11), relief="solid", borderwidth=1,
                              highlightbackground=self.border, highlightthickness=1,
                              width=28, show="*" if clave == "password" else "")
                entry.grid(row=i, column=1, sticky=EW, padx=(6, 12),
                           pady=(12 if i == 0 else 6, 2), ipady=3)
                entradas[clave] = entry

            Label(dlg, text="Rol:", font=(FONT, 10), bg=self.bg_card, fg=self.text).grid(
                row=len(campos), column=0, sticky=W, padx=(12, 6), pady=(6, 2))
            rol_var = StringVar(value="viewer")
            combo_rol = ttk.Combobox(dlg, values=list(ROLES.keys()), textvariable=rol_var,
                                     state="readonly", font=(FONT, 11), width=26)
            combo_rol.grid(row=len(campos), column=1, sticky=EW, padx=(6, 12),
                           pady=(6, 2), ipady=3)
            dlg.grid_columnconfigure(1, weight=1)

            resultado = {"ok": False}

            def guardar():
                username = entradas["username"].get().strip()
                password = entradas["password"].get()
                rol = rol_var.get().strip()
                if not username:
                    self._mensaje("showwarning","Error", "El usuario es obligatorio.", parent=dlg)
                    return
                if not password:
                    self._mensaje("showwarning","Error", "La contraseña es obligatoria.", parent=dlg)
                    return
                if len(password) < 6:
                    self._mensaje("showwarning","Error", "La contraseña debe tener al menos 6 caracteres.", parent=dlg)
                    return
                if rol not in ROLES:
                    self._mensaje("showwarning","Error", "Seleccione un rol válido.", parent=dlg)
                    return
                if any(u["username"].lower() == username.lower() for u in obtener_usuarios()):
                    self._mensaje("showwarning","Error", f"El usuario '{username}' ya existe.", parent=dlg)
                    return
                try:
                    crear_usuario(username, password, rol, usuario=self.usuario_actual)
                except Exception as e:
                    self._mensaje("showerror","Error", f"No se pudo crear el usuario:\n{e}", parent=dlg)
                    return
                resultado["ok"] = True
                dlg.destroy()

            barra = Frame(dlg, bg=self.bg_card)
            barra.grid(row=len(campos) + 1, column=0, columnspan=2, sticky=EW,
                       padx=12, pady=(10, 12))
            Button(barra, text="Guardar", font=(FONT, 10), bg=self.success, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2",
                   command=guardar).pack(side=LEFT, padx=(0, 6), ipady=4)
            Button(barra, text="Cancelar", font=(FONT, 10), bg=self.text_sec, fg="white",
                   relief="flat", borderwidth=0, cursor="hand2",
                   command=dlg.destroy).pack(side=LEFT, ipady=4)
            dlg.bind("<Return>", lambda e: guardar())
            dlg.bind("<Escape>", lambda e: dlg.destroy())

            entradas["username"].focus_set()
            dlg.wait_window()
            _activar_modal(win)
            if resultado["ok"]:
                cargar_usuarios()
                self._mensaje("showinfo","Listo", "Usuario agregado correctamente.", parent=win)

        def eliminar_usuario_ui():
            sel = tree.selection()
            if not sel:
                self._mensaje("showwarning","Error", "Seleccione un usuario para eliminar.", parent=win)
                return
            username = sel[0]
            if es_usuario_protegido(username):
                self._mensaje("showwarning",
                    "No permitido",
                    "Los usuarios base del sistema no se pueden eliminar: "
                    + ", ".join(sorted(USUARIOS_PROTEGIDOS)) + ".",
                    parent=win)
                return
            if username == self.usuario_actual:
                self._mensaje("showwarning",
                    "No permitido", "No puede eliminar el usuario con el que inició sesión.",
                    parent=win)
                return
            if not self._mensaje("askyesno",
                    "Confirmar", f"¿Eliminar el usuario '{username}'?", parent=win):
                return
            try:
                eliminado = eliminar_usuario(username, usuario=self.usuario_actual)
            except Exception as e:
                self._mensaje("showerror","Error", f"No se pudo eliminar el usuario:\n{e}", parent=win)
                return
            if not eliminado:
                self._mensaje("showwarning",
                    "No permitido", "No se puede eliminar este usuario.", parent=win)
                return
            cargar_usuarios()

        Button(btn_frame, text="Agregar", font=(FONT, 10), bg=self.success, fg="white",
               relief="flat", borderwidth=0, cursor="hand2",
               command=agregar_usuario).pack(side=LEFT, padx=5, ipady=4)
        Button(btn_frame, text="Eliminar", font=(FONT, 10), bg=self.danger, fg="white",
               relief="flat", borderwidth=0, cursor="hand2",
               command=eliminar_usuario_ui).pack(side=LEFT, padx=5, ipady=4)
        Button(btn_frame, text="Cerrar", font=(FONT, 10), bg=self.text_sec, fg="white",
               relief="flat", borderwidth=0, cursor="hand2",
               command=win.destroy).pack(side=RIGHT, padx=5, ipady=4)

    def ver_auditoria(self):
        if not self._sesion_valida():
            self.inicio_sesion()
            return
        if self.usuario_rol not in ("admin", "subadmin"):
            self._mensaje("showwarning",
                "Permisos", "Su rol no tiene permiso para ver la auditoría",
                parent=self.root)
            return
        win = self._ventana_modal("Registro de Auditoría", 700, 500, modal=True)
        win.bind("<Escape>", lambda e: win.destroy())

        Label(win, text="Auditoría del Sistema", font=(FONT, 14, "bold"),
              bg=self.bg_card, fg=self.primary).pack(pady=(15, 10))

        Button(win, text="Cerrar", font=(FONT, 10), bg=self.text_sec, fg="white",
               relief="flat", borderwidth=0, cursor="hand2",
               command=win.destroy).pack(side=BOTTOM, pady=(0, 15), ipady=4)

        frame = Frame(win, bg=self.bg_card)
        frame.pack(fill=BOTH, expand=True, padx=15, pady=(0, 10))

        columns = ("Fecha", "Usuario", "Acción", "Detalle")
        tree = self._crear_tabla(
            frame, columns,
            titulos={"Fecha": "Fecha", "Usuario": "Usuario",
                     "Acción": "Acción", "Detalle": "Detalle"},
            anchos={"Fecha": 160, "Usuario": 100, "Acción": 100, "Detalle": 300},
            height=20, padx=0, pady=0,
        )

        registros = obtener_auditoria(200)
        for reg in registros:
            tree.insert("", "end", values=(reg["fecha"], reg["usuario"], reg["accion"], reg["detalle"]))
        self._actualizar_vacio(tree, len(registros))


if __name__ == "__main__":
    _activar_dpi()
    root = Tk()
    app = UI(root)
    root.mainloop()
