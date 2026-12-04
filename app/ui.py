from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from .modelo import ProblemaTransporte, formular_pl, fmt_num
from .solvers import resolver_todos, ResultadoMetodo


BG = "#0f172a"
CARD = "#ffffff"
MUTED = "#64748b"
ACCENT = "#2563eb"
OK = "#16a34a"
BAD = "#dc2626"
WARN = "#d97706"


class TransporteApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Modelo de Transporte - Programación Lineal")
        self.root.geometry("1500x920")
        self.root.minsize(1250, 760)
        self.root.configure(bg=BG)

        self.m_var = tk.StringVar(value="3")
        self.n_var = tk.StringVar(value="4")
        self.status_var = tk.StringVar(value="Ingrese datos y presione Resolver.")
        self.balance_var = tk.StringVar(value="—")
        self.mejor_var = tk.StringVar(value="—")

        self.cost_entries = []
        self.oferta_entries = []
        self.demanda_entries = []
        self.resultados = []
        self.problema_actual = None

        self._build_ui()
        self._build_grid()
        self._cargar_ejemplo()

    def _build_ui(self):
        style = ttk.Style()
        try: style.theme_use("clam")
        except Exception: pass
        style.configure("Treeview", font=("Consolas", 9), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

        header = tk.Frame(self.root, bg="#020617", padx=16, pady=12)
        header.pack(fill=tk.X)
        tk.Label(header, text="Modelo de Transporte • Programación Lineal", bg="#020617", fg="white", font=("Segoe UI", 20, "bold")).pack(side=tk.LEFT)
        right = tk.Frame(header, bg="#020617")
        right.pack(side=tk.RIGHT)
        self.badge_balance = self._badge(right, "BALANCE", self.balance_var, "#334155")
        self.badge_balance.pack(side=tk.LEFT, padx=4)
        self.badge_mejor = self._badge(right, "MENOR COSTO", self.mejor_var, "#0f766e")
        self.badge_mejor.pack(side=tk.LEFT, padx=4)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left = tk.Frame(body, bg=BG, width=520)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left.pack_propagate(False)
        rightp = tk.Frame(body, bg=BG)
        rightp.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._build_left(left)
        self._build_right(rightp)

        status = tk.Frame(self.root, bg="#111827", padx=10, pady=7)
        status.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Label(status, textvariable=self.status_var, bg="#111827", fg="#e5e7eb", font=("Segoe UI", 10), anchor="w").pack(fill=tk.X)

    def _badge(self, parent, label, var, color):
        f = tk.Frame(parent, bg=color, padx=10, pady=6)
        tk.Label(f, text=label, bg=color, fg="#cbd5e1", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(f, textvariable=var, bg=color, fg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        f._color = color
        return f

    def _set_badge(self, badge, color):
        badge.configure(bg=color)
        for w in badge.winfo_children():
            w.configure(bg=color)

    def _build_left(self, parent):
        dims = tk.Frame(parent, bg=CARD, padx=10, pady=10)
        dims.pack(fill=tk.X, pady=(0, 8))
        tk.Label(dims, text="1. Dimensiones y datos", bg=CARD, fg="#0f172a", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=6, sticky="w")
        tk.Label(dims, text="Orígenes (m)", bg=CARD).grid(row=1, column=0, sticky="w", pady=(8,0))
        tk.Entry(dims, textvariable=self.m_var, width=5, justify="center").grid(row=1, column=1, padx=4, pady=(8,0))
        tk.Label(dims, text="Destinos (n)", bg=CARD).grid(row=1, column=2, sticky="w", pady=(8,0))
        tk.Entry(dims, textvariable=self.n_var, width=5, justify="center").grid(row=1, column=3, padx=4, pady=(8,0))
        tk.Button(dims, text="Crear tabla", command=self._build_grid, bg=ACCENT, fg="white", relief="flat", padx=8).grid(row=1, column=4, padx=6, pady=(8,0))
        tk.Button(dims, text="Ejemplo", command=self._cargar_ejemplo, bg="#0ea5e9", fg="white", relief="flat", padx=8).grid(row=1, column=5, padx=2, pady=(8,0))

        grid_card = tk.Frame(parent, bg=CARD, padx=10, pady=10)
        grid_card.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        tk.Label(grid_card, text="2. Costos, oferta y demanda", bg=CARD, fg="#0f172a", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.grid_container = tk.Frame(grid_card, bg=CARD)
        self.grid_container.pack(fill=tk.BOTH, expand=True, pady=(8,0))

        actions = tk.Frame(parent, bg=CARD, padx=10, pady=10)
        actions.pack(fill=tk.X)
        tk.Label(actions, text="3. Acciones", bg=CARD, fg="#0f172a", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        btns = tk.Frame(actions, bg=CARD)
        btns.pack(fill=tk.X, pady=(8,0))
        tk.Button(btns, text="▶ Resolver (3 métodos)", command=self.resolver, bg=OK, fg="white", relief="flat", padx=10, pady=6, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Button(btns, text="Balancear", command=self.balancear, bg=WARN, fg="white", relief="flat", padx=10, pady=6).pack(side=tk.LEFT, padx=6)
        tk.Button(btns, text="Limpiar", command=self.limpiar, bg="#64748b", fg="white", relief="flat", padx=10, pady=6).pack(side=tk.LEFT)
        btns2 = tk.Frame(actions, bg=CARD)
        btns2.pack(fill=tk.X, pady=(6,0))
        tk.Button(btns2, text="Exportar TXT", command=self.exportar_txt, bg="#334155", fg="white", relief="flat", padx=10, pady=5).pack(side=tk.LEFT)

    def _build_right(self, parent):
        nb = ttk.Notebook(parent)
        nb.pack(fill=tk.BOTH, expand=True)
        self.nb = nb

        self.tab_modelo = tk.Frame(nb, bg=CARD)
        self.tab_comp = tk.Frame(nb, bg=CARD)
        nb.add(self.tab_modelo, text="Modelo PL")
        nb.add(self.tab_comp, text="Comparación")

        # modelo
        tk.Label(self.tab_modelo, text="Formulación automática del modelo PL", bg=CARD, fg="#0f172a", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=8)
        self.modelo_text = tk.Text(self.tab_modelo, wrap="none", font=("Consolas", 10), bg="#f8fafc", fg="#0f172a", relief="flat", padx=10, pady=10)
        sy = ttk.Scrollbar(self.tab_modelo, orient="vertical", command=self.modelo_text.yview)
        sx = ttk.Scrollbar(self.tab_modelo, orient="horizontal", command=self.modelo_text.xview)
        self.modelo_text.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.modelo_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0), pady=(0,10))
        sy.pack(side=tk.LEFT, fill=tk.Y, pady=(0,10))
        sx.pack(side=tk.BOTTOM, fill=tk.X)

        # comparación
        self.comp_frame = tk.Frame(self.tab_comp, bg=CARD)
        self.comp_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.comp_tree = self._make_comp_tree(self.comp_frame)
        self.detalle_text = tk.Text(self.tab_comp, wrap="word", font=("Consolas", 9), bg="#f8fafc", fg="#0f172a", relief="flat", height=12, padx=8, pady=8)
        self.detalle_text.pack(fill=tk.BOTH, expand=False, padx=10, pady=(0,10))

        # tabs por método
        self.method_tabs = {}
        for name in ["Esquina Noroeste", "Costo Mínimo", "Vogel (VAM)"]:
            tab = tk.Frame(nb, bg=CARD)
            nb.add(tab, text=name)
            self.method_tabs[name] = self._build_method_tab(tab, name)

    def _make_comp_tree(self, parent):
        cols = ("metodo", "variables", "z", "basicas", "degenerada")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=5)
        for c, t, w in [("metodo","Algoritmo",180),("variables","Asignaciones Xij (no nulas)",520),("z","Z total",120),("basicas","Básicas",80),("degenerada","Degenerada",90)]:
            tree.heading(c, text=t); tree.column(c, width=w, anchor="center" if c!="variables" else "w")
        tree.pack(fill=tk.X, pady=(0,8))
        return tree

    def _build_method_tab(self, tab, name):
        tk.Label(tab, text=f"Resultados - {name}", bg=CARD, fg="#0f172a", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=8)
        top = tk.Frame(tab, bg=CARD)
        top.pack(fill=tk.BOTH, expand=True, padx=10)
        left = tk.Frame(top, bg=CARD)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right = tk.Frame(top, bg=CARD)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0))

        tk.Label(left, text="Matriz de asignación X = [x_ij]", bg=CARD, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tree_x = ttk.Treeview(left, show="headings", height=8)
        tree_x.pack(fill=tk.BOTH, expand=True, pady=(4,8))
        tk.Label(left, text="Costos por asignación c_ij * x_ij", bg=CARD, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tree_c = ttk.Treeview(left, columns=("asig","x","c","cx"), show="headings", height=8)
        for c,t,w in [("asig","Asignación",200),("x","x_ij",80),("c","c_ij",80),("cx","c_ij*x_ij",100)]:
            tree_c.heading(c,text=t); tree_c.column(c,width=w,anchor="center")
        tree_c.pack(fill=tk.BOTH, expand=True, pady=(4,0))

        tk.Label(right, text="Procedimiento paso a paso", bg=CARD, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        pasos = tk.Text(right, wrap="word", font=("Consolas", 9), bg="#f8fafc", relief="flat", padx=8, pady=8)
        pasos.pack(fill=tk.BOTH, expand=True, pady=(4,8))
        tk.Label(right, text="Observaciones / validaciones", bg=CARD, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        obs = tk.Text(right, wrap="word", font=("Consolas", 9), bg="#fff7ed", relief="flat", padx=8, pady=8, height=8)
        obs.pack(fill=tk.X, pady=(4,10))
        return {"tree_x": tree_x, "tree_c": tree_c, "pasos": pasos, "obs": obs}

    # ---- grid ----
    def _build_grid(self):
        for w in self.grid_container.winfo_children():
            w.destroy()
        try:
            m = max(1, min(12, int(self.m_var.get())))
            n = max(1, min(12, int(self.n_var.get())))
        except ValueError:
            messagebox.showerror("Error", "m y n deben ser enteros."); return
        self.m_var.set(str(m)); self.n_var.set(str(n))
        self.cost_entries = [[None]*n for _ in range(m)]
        self.oferta_entries = [None]*m
        self.demanda_entries = [None]*n

        # headers
        tk.Label(self.grid_container, text="", bg=CARD).grid(row=0, column=0)
        for j in range(n):
            tk.Label(self.grid_container, text=f"D{j+1}", bg=CARD, font=("Segoe UI", 9, "bold")).grid(row=0, column=j+1)
        tk.Label(self.grid_container, text="Oferta", bg=CARD, font=("Segoe UI", 9, "bold"), fg=ACCENT).grid(row=0, column=n+1)

        for i in range(m):
            tk.Label(self.grid_container, text=f"O{i+1}", bg=CARD, font=("Segoe UI", 9, "bold")).grid(row=i+1, column=0)
            for j in range(n):
                e = tk.Entry(self.grid_container, width=6, justify="center")
                e.grid(row=i+1, column=j+1, padx=2, pady=2)
                e.insert(0, "0")
                self.cost_entries[i][j] = e
            eo = tk.Entry(self.grid_container, width=7, justify="center", bg="#eff6ff")
            eo.grid(row=i+1, column=n+1, padx=4, pady=2)
            eo.insert(0, "0")
            self.oferta_entries[i] = eo

        tk.Label(self.grid_container, text="Demanda", bg=CARD, font=("Segoe UI", 9, "bold"), fg=ACCENT).grid(row=m+1, column=0)
        for j in range(n):
            ed = tk.Entry(self.grid_container, width=6, justify="center", bg="#eff6ff")
            ed.grid(row=m+1, column=j+1, padx=2, pady=2)
            ed.insert(0, "0")
            self.demanda_entries[j] = ed

    def _leer_problema(self) -> ProblemaTransporte | None:
        try:
            m = len(self.oferta_entries); n = len(self.demanda_entries)
            costos = [[float(self.cost_entries[i][j].get().replace(",",".")) for j in range(n)] for i in range(m)]
            oferta = [float(self.oferta_entries[i].get().replace(",",".")) for i in range(m)]
            demanda = [float(self.demanda_entries[j].get().replace(",",".")) for j in range(n)]
        except ValueError:
            messagebox.showerror("Error", "Todos los costos, ofertas y demandas deben ser numéricos.")
            return None
        p = ProblemaTransporte(costos, oferta, demanda)
        errs = p.validar()
        if errs:
            messagebox.showerror("Validación", "\n".join(errs))
            return None
        return p

    # ---- acciones ----
    def balancear(self):
        p = self._leer_problema()
        if not p: return
        pb, msg = p.balancear()
        if not msg:
            self.status_var.set("El problema ya está balanceado.")
            self.balance_var.set("Balanceado")
            self._set_badge(self.badge_balance, OK)
            return
        # reconstruir grid
        self.m_var.set(str(pb.m)); self.n_var.set(str(pb.n))
        self._build_grid()
        for i in range(pb.m):
            for j in range(pb.n):
                self.cost_entries[i][j].delete(0, tk.END)
                self.cost_entries[i][j].insert(0, fmt_num(pb.costos[i][j]))
            self.oferta_entries[i].delete(0, tk.END)
            self.oferta_entries[i].insert(0, fmt_num(pb.oferta[i]))
        for j in range(pb.n):
            self.demanda_entries[j].delete(0, tk.END)
            self.demanda_entries[j].insert(0, fmt_num(pb.demanda[j]))
        self.status_var.set(msg)
        self.balance_var.set("Balanceado")
        self._set_badge(self.badge_balance, OK)

    def resolver(self):
        p = self._leer_problema()
        if not p: return
        balance_msg = ""
        if not p.esta_balanceado():
            if messagebox.askyesno("Desequilibrado", f"Oferta total={fmt_num(p.total_oferta())}, demanda total={fmt_num(p.total_demanda())}.\n\n¿Desea balancear automáticamente agregando origen/destino ficticio?"):
                p, balance_msg = p.balancear()
                self.m_var.set(str(p.m)); self.n_var.set(str(p.n))
                self._build_grid()
                for i in range(p.m):
                    for j in range(p.n):
                        self.cost_entries[i][j].delete(0, tk.END); self.cost_entries[i][j].insert(0, fmt_num(p.costos[i][j]))
                    self.oferta_entries[i].delete(0, tk.END); self.oferta_entries[i].insert(0, fmt_num(p.oferta[i]))
                for j in range(p.n):
                    self.demanda_entries[j].delete(0, tk.END); self.demanda_entries[j].insert(0, fmt_num(p.demanda[j]))
            else:
                self.status_var.set("Problema no balanceado. Use 'Balancear' o ajuste oferta/demanda.")
                self.balance_var.set("No balanceado")
                self._set_badge(self.badge_balance, BAD)
                return

        self.problema_actual = p
        self.resultados = resolver_todos(p)
        self._mostrar_modelo(p, balance_msg)
        self._mostrar_resultados(p, self.resultados)
        self.balance_var.set("Balanceado")
        self._set_badge(self.badge_balance, OK)

    def _mostrar_modelo(self, p: ProblemaTransporte, balance_msg: str):
        self.modelo_text.delete("1.0", tk.END)
        txt = formular_pl(p)
        if balance_msg:
            txt = balance_msg + "\n\n" + txt
        self.modelo_text.insert(tk.END, txt)

    def _mostrar_resultados(self, p: ProblemaTransporte, resultados):
        # comparación
        for i in self.comp_tree.get_children():
            self.comp_tree.delete(i)
        mejor = min(resultados, key=lambda r: r.costo_total)
        self.mejor_var.set(f"{mejor.nombre} (Z={fmt_num(mejor.costo_total)})")
        self._set_badge(self.badge_mejor, OK)
        detalle_lines = []
        for r in resultados:
            vars_txt = ", ".join([f"x_{i+1}{j+1}={fmt_num(x)}" for i,j,x,_,_ in r.asignaciones])
            self.comp_tree.insert("", tk.END, values=(r.nombre, vars_txt, fmt_num(r.costo_total), r.num_basicas, "Sí" if r.es_degenerada else "No"),
                                  tags=("mejor" if r is mejor else "normal",))
            detalle_lines.append(f"{r.nombre}: Z = " + " + ".join([f"{fmt_num(c)}*{fmt_num(x)}" for _,_,x,c,_ in r.asignaciones]) + f" = {fmt_num(r.costo_total)}")
        self.comp_tree.tag_configure("mejor", background="#dcfce7")
        detalle_lines.append("")
        detalle_lines.append(f"Conclusión: el menor costo inicial es {mejor.nombre} con Z = {fmt_num(mejor.costo_total)}.")
        detalle_lines.append("Nota: Esquina Noroeste, Costo Mínimo y Vogel generan soluciones básicas factibles iniciales; no garantizan óptimo global. Para óptimo usar MODI o Stepping Stone.")
        self.detalle_text.delete("1.0", tk.END)
        self.detalle_text.insert(tk.END, "\n".join(detalle_lines))

        # por método
        for r in resultados:
            tab = self.method_tabs[r.nombre]
            # matriz X
            tx = tab["tree_x"]
            cols = ["origen"] + [f"D{j+1}" for j in range(p.n)] + ["Oferta"]
            tx.configure(columns=cols)
            for c in cols:
                tx.heading(c, text=c); tx.column(c, width=72, anchor="center")
            for item in tx.get_children(): tx.delete(item)
            for i in range(p.m):
                row = [p.nombres_origenes[i]] + [fmt_num(r.matriz[i][j]) if abs(r.matriz[i][j])>1e-9 else "0" for j in range(p.n)] + [fmt_num(p.oferta[i])]
                tx.insert("", tk.END, values=row)
            row_dem = ["Demanda"] + [fmt_num(p.demanda[j]) for j in range(p.n)] + [fmt_num(p.total_demanda())]
            tx.insert("", tk.END, values=row_dem)

            # costos
            tc = tab["tree_c"]
            for item in tc.get_children(): tc.delete(item)
            for i,j,x,c,cx in r.asignaciones:
                tc.insert("", tk.END, values=(f"x_{i+1}{j+1} ({p.nombres_origenes[i]}→{p.nombres_destinos[j]})", fmt_num(x), fmt_num(c), fmt_num(cx)))
            tc.insert("", tk.END, values=("TOTAL Z", "", "", fmt_num(r.costo_total)))

            # pasos
            tp = tab["pasos"]
            tp.delete("1.0", tk.END)
            for k, paso in enumerate(r.pasos, 1):
                tp.insert(tk.END, f"Paso {k}: {paso.descripcion}\n")

            to = tab["obs"]
            to.delete("1.0", tk.END)
            for o in r.observaciones:
                to.insert(tk.END, f"• {o}\n")

        self.status_var.set(f"Resuelto. Menor costo inicial: {mejor.nombre} con Z={fmt_num(mejor.costo_total)}. {balance_msg if 'balance_msg' in locals() else ''}")

    def limpiar(self):
        self.m_var.set("3"); self.n_var.set("4")
        self._build_grid()
        self.modelo_text.delete("1.0", tk.END)
        self.detalle_text.delete("1.0", tk.END)
        for i in self.comp_tree.get_children(): self.comp_tree.delete(i)
        for r in self.resultados or []:
            pass
        for name, tab in self.method_tabs.items():
            for k in self.comp_tree.get_children(): pass
            tab["pasos"].delete("1.0", tk.END)
            tab["obs"].delete("1.0", tk.END)
            for it in tab["tree_x"].get_children(): tab["tree_x"].delete(it)
            for it in tab["tree_c"].get_children(): tab["tree_c"].delete(it)
        self.balance_var.set("—"); self.mejor_var.set("—")
        self._set_badge(self.badge_balance, "#334155"); self._set_badge(self.badge_mejor, "#0f766e")
        self.status_var.set("Modelo limpio.")

    def _cargar_ejemplo(self):
        self.m_var.set("3"); self.n_var.set("4")
        self._build_grid()
        costos = [[8,6,10,9],[9,12,13,7],[14,9,16,5]]
        oferta = [35,50,40]
        demanda = [45,20,30,30]
        for i in range(3):
            for j in range(4):
                self.cost_entries[i][j].delete(0, tk.END); self.cost_entries[i][j].insert(0, str(costos[i][j]))
            self.oferta_entries[i].delete(0, tk.END); self.oferta_entries[i].insert(0, str(oferta[i]))
        for j in range(4):
            self.demanda_entries[j].delete(0, tk.END); self.demanda_entries[j].insert(0, str(demanda[j]))
        self.status_var.set("Ejemplo cargado. Presione Resolver.")

    def exportar_txt(self):
        if not self.resultados or not self.problema_actual:
            messagebox.showinfo("Info", "Primero resuelva el modelo."); return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Texto","*.txt")], initialfile="resultado_transporte.txt")
        if not path: return
        p = self.problema_actual
        lines = [formular_pl(p), "", "="*60, "RESULTADOS", "="*60]
        for r in self.resultados:
            lines.append(f"\n## {r.nombre}")
            lines.append("Asignaciones:")
            for i,j,x,c,cx in r.asignaciones:
                lines.append(f"  x_{i+1}{j+1} ({p.nombres_origenes[i]}->{p.nombres_destinos[j]}) = {fmt_num(x)}, costo {fmt_num(c)}, c*x={fmt_num(cx)}")
            lines.append(f"Z = {fmt_num(r.costo_total)}")
            lines.append("Observaciones:")
            for o in r.observaciones: lines.append(f"  - {o}")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        self.status_var.set(f"Exportado: {path}")


def main():
    root = tk.Tk()
    TransporteApp(root)
    root.mainloop()
