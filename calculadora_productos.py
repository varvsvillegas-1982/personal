import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os

# ─────────────────────────────────────────────
#  TEMA DE COLORES
# ─────────────────────────────────────────────
BG       = "#1e1e2e"
PANEL    = "#2a2a3e"
ACCENT   = "#7c3aed"
ACCENT2  = "#a78bfa"
GREEN    = "#22c55e"
RED      = "#ef4444"
YELLOW   = "#f59e0b"
TEXT     = "#e2e8f0"
SUBTEXT  = "#94a3b8"
BORDER   = "#3f3f5a"
IVA_RATE = 0.13


class CostoItem(tk.Frame):
    """Fila editable de un costo individual."""

    def __init__(self, parent, nombre="", valor=0.0, on_delete=None, on_change=None):
        super().__init__(parent, bg=PANEL)
        self.on_delete = on_delete
        self.on_change = on_change

        self.nombre_var = tk.StringVar(value=nombre)
        self.valor_var  = tk.StringVar(value=f"{valor:.2f}" if valor else "")

        self.nombre_var.trace_add("write", lambda *_: self._changed())
        self.valor_var.trace_add("write",  lambda *_: self._changed())

        e_nombre = tk.Entry(self, textvariable=self.nombre_var, width=22,
                            bg=BG, fg=TEXT, insertbackground=TEXT,
                            relief="flat", font=("Segoe UI", 10))
        e_nombre.pack(side="left", padx=(0, 6), ipady=4)

        tk.Label(self, text="₡", bg=PANEL, fg=SUBTEXT,
                 font=("Segoe UI", 10)).pack(side="left")

        e_valor = tk.Entry(self, textvariable=self.valor_var, width=12,
                           bg=BG, fg=ACCENT2, insertbackground=TEXT,
                           relief="flat", font=("Segoe UI", 10, "bold"),
                           justify="right")
        e_valor.pack(side="left", padx=(2, 8), ipady=4)

        btn = tk.Button(self, text="✕", command=self._delete,
                        bg=PANEL, fg=RED, relief="flat",
                        font=("Segoe UI", 9, "bold"), cursor="hand2",
                        activebackground=PANEL, activeforeground=RED, bd=0)
        btn.pack(side="left")

    def _delete(self):
        if self.on_delete:
            self.on_delete(self)

    def _changed(self):
        if self.on_change:
            self.on_change()

    def get_nombre(self):
        return self.nombre_var.get().strip()

    def get_valor(self):
        try:
            return float(self.valor_var.get().replace(",", "."))
        except ValueError:
            return 0.0


class SeccionCostos(tk.LabelFrame):
    """Sección con lista dinámica de ítems de costo."""

    def __init__(self, parent, titulo, items_default=None, on_change=None):
        super().__init__(parent, text=f"  {titulo}  ",
                         bg=PANEL, fg=ACCENT2,
                         font=("Segoe UI", 10, "bold"),
                         relief="flat", bd=1,
                         highlightbackground=BORDER,
                         highlightthickness=1)
        self.on_change = on_change
        self.items: list[CostoItem] = []

        self.container = tk.Frame(self, bg=PANEL)
        self.container.pack(fill="x", padx=10, pady=(4, 6))

        btn = tk.Button(self, text="+ Agregar ítem",
                        command=self.agregar_item,
                        bg=ACCENT, fg="white", relief="flat",
                        font=("Segoe UI", 9, "bold"), cursor="hand2",
                        activebackground=ACCENT2, activeforeground="white",
                        padx=10, pady=3)
        btn.pack(anchor="w", padx=10, pady=(0, 8))

        for nombre, valor in (items_default or []):
            self.agregar_item(nombre, valor)

    def agregar_item(self, nombre="", valor=0.0):
        item = CostoItem(self.container, nombre, valor,
                         on_delete=self._eliminar,
                         on_change=self.on_change)
        item.pack(fill="x", pady=2)
        self.items.append(item)
        if self.on_change:
            self.on_change()

    def _eliminar(self, item):
        item.destroy()
        self.items.remove(item)
        if self.on_change:
            self.on_change()

    def total(self):
        return sum(i.get_valor() for i in self.items)

    def exportar(self):
        return [(i.get_nombre(), i.get_valor()) for i in self.items]


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Calculadora de Productos Personalizados")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.geometry("820x780")

        self._construir_ui()
        self.calcular()

    # ──────────────────────────────────────────
    #  CONSTRUCCIÓN DE LA INTERFAZ
    # ──────────────────────────────────────────
    def _construir_ui(self):
        # ── Encabezado ──
        header = tk.Frame(self, bg=ACCENT, padx=16, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="🎨  Calculadora de Costos & Precios",
                 bg=ACCENT, fg="white",
                 font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Label(header, text="Tazas y productos personalizados",
                 bg=ACCENT, fg="#c4b5fd",
                 font=("Segoe UI", 10)).pack(side="left", padx=16)

        # ── Barra de botones ──
        toolbar = tk.Frame(self, bg=BG, pady=6)
        toolbar.pack(fill="x", padx=12)
        for txt, cmd in [("💾 Guardar", self.guardar),
                         ("📂 Cargar",  self.cargar),
                         ("🗑 Limpiar", self.limpiar)]:
            tk.Button(toolbar, text=txt, command=cmd,
                      bg=PANEL, fg=TEXT, relief="flat",
                      font=("Segoe UI", 9), cursor="hand2",
                      activebackground=BORDER, padx=10, pady=4).pack(side="left", padx=3)

        # ── Canvas + Scrollbar (área principal) ──
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=12, pady=4)

        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self.scroll_frame = tk.Frame(canvas, bg=BG)
        win = canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")

        def _on_resize(e):
            canvas.itemconfig(win, width=e.width)
        canvas.bind("<Configure>", _on_resize)

        def _on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        self.scroll_frame.bind("<Configure>", _on_frame_configure)

        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))
        canvas.bind_all("<Button-4>",   lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>",   lambda e: canvas.yview_scroll( 1, "units"))

        self._construir_formulario(self.scroll_frame)

    def _construir_formulario(self, parent):
        pad = {"padx": 8, "pady": 6, "fill": "x"}

        # ── Nombre del producto ──
        row = tk.Frame(parent, bg=BG)
        row.pack(**pad)
        tk.Label(row, text="Nombre del producto:", bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0,8))
        self.nombre_var = tk.StringVar(value="Taza personalizada")
        tk.Entry(row, textvariable=self.nombre_var, width=34,
                 bg=PANEL, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=("Segoe UI", 10),
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER).pack(side="left", ipady=5)

        # ── Cantidad a producir ──
        row2 = tk.Frame(parent, bg=BG)
        row2.pack(**pad)
        tk.Label(row2, text="Cantidad a producir:", bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0,8))
        self.cantidad_var = tk.StringVar(value="1")
        self.cantidad_var.trace_add("write", lambda *_: self.calcular())
        tk.Entry(row2, textvariable=self.cantidad_var, width=8,
                 bg=PANEL, fg=ACCENT2, insertbackground=TEXT,
                 relief="flat", font=("Segoe UI", 10, "bold"),
                 justify="center",
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER).pack(side="left", ipady=5)
        tk.Label(row2, text="unidades", bg=BG, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left", padx=6)

        # ── Secciones de costos ──
        self.sec_materiales = SeccionCostos(
            parent, "Materiales", on_change=self.calcular,
            items_default=[("Taza en blanco", 1500),
                           ("Tinta / sublimación", 300),
                           ("Papel transfer", 150)])
        self.sec_materiales.pack(**pad)

        self.sec_mano_obra = SeccionCostos(
            parent, "Mano de obra", on_change=self.calcular,
            items_default=[("Diseño", 500),
                           ("Impresión y prensado", 400)])
        self.sec_mano_obra.pack(**pad)

        self.sec_empaque = SeccionCostos(
            parent, "Empaque & Envío", on_change=self.calcular,
            items_default=[("Caja / bolsa", 200),
                           ("Envío / transporte", 0)])
        self.sec_empaque.pack(**pad)

        self.sec_fijos = SeccionCostos(
            parent, "Costos fijos (por unidad)", on_change=self.calcular,
            items_default=[("Electricidad", 80),
                           ("Plataformas / comisiones", 0)])
        self.sec_fijos.pack(**pad)

        self.sec_otros = SeccionCostos(
            parent, "Otros costos", on_change=self.calcular)
        self.sec_otros.pack(**pad)

        # ── Margen de ganancia ──
        margen_frame = tk.Frame(parent, bg=PANEL,
                                highlightbackground=BORDER, highlightthickness=1)
        margen_frame.pack(**pad)
        inner = tk.Frame(margen_frame, bg=PANEL, padx=12, pady=10)
        inner.pack(fill="x")
        tk.Label(inner, text="Margen de ganancia deseado:",
                 bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        self.margen_var = tk.StringVar(value="40")
        self.margen_var.trace_add("write", lambda *_: self.calcular())

        tk.Scale(inner, from_=1, to=200, orient="horizontal",
                 variable=self.margen_var,
                 bg=PANEL, fg=TEXT, troughcolor=BG,
                 highlightthickness=0, length=200,
                 command=lambda _: self.calcular()).pack(side="left", padx=12)

        self.lbl_margen = tk.Label(inner, text="40 %",
                                   bg=PANEL, fg=YELLOW,
                                   font=("Segoe UI", 13, "bold"), width=7)
        self.lbl_margen.pack(side="left")

        # ── Panel de resultados ──
        self._construir_resultados(parent)

    def _lbl_resultado(self, parent, etiqueta, color=TEXT, grande=False):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", padx=16, pady=3)
        font_lbl = ("Segoe UI", 10)
        font_val = ("Segoe UI", 13 if grande else 11, "bold")
        lbl = tk.Label(row, text=etiqueta, bg=PANEL, fg=SUBTEXT, font=font_lbl, anchor="w")
        lbl.pack(side="left")
        val = tk.Label(row, text="—", bg=PANEL, fg=color, font=font_val, anchor="e")
        val.pack(side="right")
        return val

    def _construir_resultados(self, parent):
        tk.Frame(parent, bg=BORDER, height=2).pack(fill="x", pady=8)

        res = tk.LabelFrame(parent, text="  RESUMEN DE PRECIOS  ",
                            bg=PANEL, fg=ACCENT2,
                            font=("Segoe UI", 11, "bold"),
                            relief="flat", bd=1,
                            highlightbackground=ACCENT,
                            highlightthickness=1)
        res.pack(fill="x", padx=8, pady=6)

        tk.Frame(res, bg=PANEL, height=6).pack()

        self.lbl_costo_unit  = self._lbl_resultado(res, "Costo de producción por unidad:")
        self.lbl_costo_total = self._lbl_resultado(res, "Costo total (todas las unidades):")

        tk.Frame(res, bg=BORDER, height=1).pack(fill="x", padx=16, pady=6)

        self.lbl_precio_base = self._lbl_resultado(res, "Precio de venta (sin IVA):", ACCENT2)
        self.lbl_ganancia    = self._lbl_resultado(res, "Ganancia neta por unidad:", GREEN)
        self.lbl_ganancia_pct= self._lbl_resultado(res, "Rentabilidad real:", GREEN)

        tk.Frame(res, bg=BORDER, height=1).pack(fill="x", padx=16, pady=6)

        self.lbl_iva         = self._lbl_resultado(res, f"IVA ({IVA_RATE*100:.0f}%):", YELLOW)
        self.lbl_precio_iva  = self._lbl_resultado(res, "PRECIO FINAL AL CLIENTE (con IVA):",
                                                   "white", grande=True)

        tk.Frame(res, bg=PANEL, height=8).pack()

        # ── Nota explicativa ──
        nota = tk.Label(res,
                        text="* El precio final ya incluye el IVA 13% que el cliente paga.",
                        bg=PANEL, fg=SUBTEXT, font=("Segoe UI", 8, "italic"))
        nota.pack(pady=(0, 8))

    # ──────────────────────────────────────────
    #  LÓGICA DE CÁLCULO
    # ──────────────────────────────────────────
    def calcular(self, *_):
        try:
            cantidad = max(1, int(self.cantidad_var.get()))
        except ValueError:
            cantidad = 1

        try:
            margen = float(self.margen_var.get())
        except ValueError:
            margen = 0.0

        self.lbl_margen.config(text=f"{margen:.0f} %")

        # Costos por unidad
        costo_u = (self.sec_materiales.total() +
                   self.sec_mano_obra.total()  +
                   self.sec_empaque.total()    +
                   self.sec_fijos.total()      +
                   self.sec_otros.total())

        costo_total = costo_u * cantidad

        # Precio de venta sin IVA
        precio_sin_iva = costo_u * (1 + margen / 100)

        # IVA y precio final
        iva         = precio_sin_iva * IVA_RATE
        precio_iva  = precio_sin_iva + iva

        # Ganancia
        ganancia    = precio_sin_iva - costo_u
        rent_pct    = (ganancia / costo_u * 100) if costo_u > 0 else 0

        def fmt(v): return f"₡ {v:,.2f}"

        self.lbl_costo_unit .config(text=fmt(costo_u))
        self.lbl_costo_total.config(text=fmt(costo_total))
        self.lbl_precio_base.config(text=fmt(precio_sin_iva))
        self.lbl_ganancia   .config(text=fmt(ganancia))
        self.lbl_ganancia_pct.config(text=f"{rent_pct:.1f} %")
        self.lbl_iva        .config(text=fmt(iva))
        self.lbl_precio_iva .config(text=fmt(precio_iva))

    # ──────────────────────────────────────────
    #  GUARDAR / CARGAR / LIMPIAR
    # ──────────────────────────────────────────
    def _estado(self):
        return {
            "nombre":   self.nombre_var.get(),
            "cantidad": self.cantidad_var.get(),
            "margen":   self.margen_var.get(),
            "materiales": self.sec_materiales.exportar(),
            "mano_obra":  self.sec_mano_obra.exportar(),
            "empaque":    self.sec_empaque.exportar(),
            "fijos":      self.sec_fijos.exportar(),
            "otros":      self.sec_otros.exportar(),
        }

    def guardar(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
            title="Guardar producto")
        if not ruta:
            return
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(self._estado(), f, ensure_ascii=False, indent=2)
        messagebox.showinfo("Guardado", f"Producto guardado en:\n{ruta}")

    def cargar(self):
        ruta = filedialog.askopenfilename(
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
            title="Cargar producto")
        if not ruta or not os.path.exists(ruta):
            return
        with open(ruta, "r", encoding="utf-8") as f:
            d = json.load(f)

        self.nombre_var.set(d.get("nombre", ""))
        self.cantidad_var.set(d.get("cantidad", "1"))
        self.margen_var.set(d.get("margen", "40"))

        for sec, key in [(self.sec_materiales, "materiales"),
                         (self.sec_mano_obra,  "mano_obra"),
                         (self.sec_empaque,    "empaque"),
                         (self.sec_fijos,      "fijos"),
                         (self.sec_otros,      "otros")]:
            for item in sec.items[:]:
                item.destroy()
            sec.items.clear()
            for nombre, valor in d.get(key, []):
                sec.agregar_item(nombre, valor)

        self.calcular()

    def limpiar(self):
        if not messagebox.askyesno("Limpiar", "¿Borrar todos los datos?"):
            return
        self.nombre_var.set("Nuevo producto")
        self.cantidad_var.set("1")
        self.margen_var.set("40")
        for sec in [self.sec_materiales, self.sec_mano_obra,
                    self.sec_empaque, self.sec_fijos, self.sec_otros]:
            for item in sec.items[:]:
                item.destroy()
            sec.items.clear()
        self.calcular()


if __name__ == "__main__":
    app = App()
    app.mainloop()
