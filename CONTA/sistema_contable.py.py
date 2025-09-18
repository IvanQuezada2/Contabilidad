import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, filedialog
import sqlite3
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

DB_NAME = "contabilidad_escud.db"

class DBManager:
    def __init__(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.crear_tablas()
        self.inicializar_cuentas_empresa()

    def crear_tablas(self):
        c = self.conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS cuentas (
                nombre TEXT PRIMARY KEY,
                debe REAL DEFAULT 0,
                haber REAL DEFAULT 0
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS asientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descripcion TEXT,
                fecha TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS movimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asiento_id INTEGER,
                cuenta TEXT,
                tipo TEXT,
                monto REAL,
                FOREIGN KEY(asiento_id) REFERENCES asientos(id)
            )
        ''')
        self.conn.commit()

    def inicializar_cuentas_empresa(self):
        # Valores iniciales de la empresa "ReStaúcarle El Sabor de un Sacro"
        cuentas_iniciales = {
            # Activos fijos
            'Acciones, haciendo o almacén': 500000,
            'Terreno': 1400000,
            'Edificio': 1800000,
            'Mobiliario y equipo': 900000,
            'Equipo de cómputo y electrónico': 100000,
            'Equipo de transporte': 800000,
            'Gastos de instalación': 25000,
            
            # Recursos financieros
            'Caja': 200000,
            'Banco': 300000,
            
            # Patrimonio (para equilibrar la ecuación contable)
            'Capital': 5415000  # Suma de todos los activos
        }
        
        c = self.conn.cursor()
        # Verificar si las cuentas ya existen
        c.execute("SELECT COUNT(*) FROM cuentas")
        if c.fetchone()[0] == 0:
            # Insertar cuentas iniciales solo si la tabla está vacía
            for cuenta, valor in cuentas_iniciales.items():
                if cuenta == 'Capital':
                    c.execute("INSERT INTO cuentas (nombre, haber) VALUES (?, ?)", (cuenta, valor))
                else:
                    c.execute("INSERT INTO cuentas (nombre, debe) VALUES (?, ?)", (cuenta, valor))
            self.conn.commit()

    def registrar_asiento(self, descripcion, fecha, cargos, abonos):
        suma_cargos = sum(cargos.values())
        suma_abonos = sum(abonos.values())
        if abs(suma_cargos - suma_abonos) > 0.001:
            return False, "Los cargos y abonos no cuadran."
        c = self.conn.cursor()
        c.execute("INSERT INTO asientos (descripcion, fecha) VALUES (?, ?)", (descripcion, fecha))
        asiento_id = c.lastrowid
        for cuenta, monto in cargos.items():
            self.actualizar_cuenta(cuenta, debe=monto)
            c.execute("INSERT INTO movimientos (asiento_id, cuenta, tipo, monto) VALUES (?, ?, 'debe', ?)", (asiento_id, cuenta, monto))
        for cuenta, monto in abonos.items():
            self.actualizar_cuenta(cuenta, haber=monto)
            c.execute("INSERT INTO movimientos (asiento_id, cuenta, tipo, monto) VALUES (?, ?, 'haber', ?)", (asiento_id, cuenta, monto))
        self.conn.commit()
        return True, "Asiento registrado correctamente."

    def actualizar_cuenta(self, nombre, debe=0, haber=0):
        c = self.conn.cursor()
        c.execute("SELECT nombre FROM cuentas WHERE nombre=?", (nombre,))
        if c.fetchone() is None:
            c.execute("INSERT INTO cuentas (nombre, debe, haber) VALUES (?, ?, ?)", (nombre, debe, haber))
        else:
            c.execute("UPDATE cuentas SET debe = debe + ?, haber = haber + ? WHERE nombre = ?", (debe, haber, nombre))
        self.conn.commit()

    def obtener_cuentas(self):
        c = self.conn.cursor()
        c.execute("SELECT nombre, debe, haber FROM cuentas ORDER BY nombre")
        return c.fetchall()

    def obtener_asientos(self):
        c = self.conn.cursor()
        c.execute("SELECT id, descripcion, fecha FROM asientos ORDER BY id DESC")
        return c.fetchall()

    def obtener_movimientos_por_asiento(self, asiento_id):
        c = self.conn.cursor()
        c.execute("SELECT cuenta, tipo, monto FROM movimientos WHERE asiento_id=?", (asiento_id,))
        return c.fetchall()

    def cerrar(self):
        self.conn.close()

class App(tb.Window):
    def __init__(self):
        super().__init__(themename="darkly")
        self.title("Sistema Contable - ReStaúcarle El Sabor de un Sacro")
        self.geometry("1200x750")
        self.db = DBManager()
        self.cuentas_disponibles = [
            'Caja', 'Banco', 'Acciones, haciendo o almacén', 'Terreno', 'Edificio',
            'Mobiliario y equipo', 'Equipo de cómputo y electrónico', 'Equipo de transporte',
            'Gastos de instalación', 'Proveedores', 'Capital', 'Anticipo de clientes', 
            'Papelería', 'Rentas pagadas por anticipado', 'Gastos de renta', 'Ventas', 'Clientes'
        ]
        self.crear_widgets()
        self.cargar_reportes()

    def crear_widgets(self):
        cont_principal = tb.Frame(self)
        cont_principal.pack(fill=tb.BOTH, expand=tb.YES, padx=15, pady=15)

        frm_form = tb.Frame(cont_principal)
        frm_form.pack(side=tb.LEFT, fill=tb.Y, padx=(0,15))

        tb.Label(frm_form, text="Sistema de ReStaúcarle El Sabor de un Sacro",
                 font=("Segoe UI", 12, "bold"), foreground="#f8f9fa").pack(anchor=tb.W, pady=(0,10))
        
        tb.Label(frm_form, text="Ingrese la descripción del asiento contable.\nEjemplo: Compra de papelería.",
                 font=("Segoe UI", 11), foreground="#f8f9fa", wraplength=300).pack(anchor=tb.W, pady=(0,8))
        tb.Label(frm_form, text="Descripción del Asiento:", font=("Segoe UI", 13, "bold"), foreground="#f8f9fa").pack(anchor=tb.W)
        self.desc_entry = tb.Entry(frm_form, width=45, font=("Segoe UI", 11))
        self.desc_entry.pack(anchor=tb.W, pady=(0,15))

        tb.Label(frm_form, text="Fecha del asiento (YYYY-MM-DD):", font=("Segoe UI", 12), foreground="#f8f9fa").pack(anchor=tb.W)
        self.fecha_entry = tb.Entry(frm_form, width=20, font=("Segoe UI", 11))
        self.fecha_entry.pack(anchor=tb.W, pady=(0,15))
        self.fecha_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))

        tb.Label(frm_form, text="Ingrese los cargos (debe) y abonos (haber) correspondientes.\n" +
                 "Recuerde que la suma de cargos debe ser igual a la suma de abonos.",
                 font=("Segoe UI", 11), foreground="#f8f9fa", wraplength=300).pack(anchor=tb.W, pady=(0,10))

        tb.Label(frm_form, text="Cargos (Debe):", font=("Segoe UI", 12, "bold"), foreground="#dc3545").pack(anchor=tb.W)
        self.cargos_frame = tb.Frame(frm_form)
        self.cargos_frame.pack(anchor=tb.W, pady=(0,10))
        self.cargos_widgets = []
        self.agregar_fila_cargo()

        btn_add_cargo = tb.Button(frm_form, text="+ Agregar cargo", bootstyle="outline-danger", width=25, command=self.agregar_fila_cargo)
        btn_add_cargo.pack(anchor=tb.W, pady=(0,15))

        tb.Label(frm_form, text="Abonos (Haber):", font=("Segoe UI", 12, "bold"), foreground="#198754").pack(anchor=tb.W)
        self.abonos_frame = tb.Frame(frm_form)
        self.abonos_frame.pack(anchor=tb.W, pady=(0,10))
        self.abonos_widgets = []
        self.agregar_fila_abono()

        btn_add_abono = tb.Button(frm_form, text="+ Agregar abono", bootstyle="outline-success", width=25, command=self.agregar_fila_abono)
        btn_add_abono.pack(anchor=tb.W, pady=(0,15))

        btn_registrar = tb.Button(frm_form, text="Registrar Asiento", bootstyle="success", width=30, command=self.registrar_asiento)
        btn_registrar.pack(anchor=tb.W, pady=10)

        btn_pdf = tb.Button(frm_form, text="Exportar Reportes a PDF", bootstyle="info", width=30, command=self.exportar_pdf)
        btn_pdf.pack(anchor=tb.W, pady=10)

        self.notebook = tb.Notebook(cont_principal)
        self.notebook.pack(side=tb.LEFT, fill=tb.BOTH, expand=tb.YES)

        self.tab_mayor = tb.Frame(self.notebook)
        self.notebook.add(self.tab_mayor, text="Libro Mayor")
        self.tree_mayor = tb.Treeview(self.tab_mayor, columns=("Cuenta", "Debe", "Haber", "Saldo"), show='headings', selectmode='browse')
        for col in ("Cuenta", "Debe", "Haber", "Saldo"):
            self.tree_mayor.heading(col, text=col)
            self.tree_mayor.column(col, anchor=tb.W if col=="Cuenta" else tb.E, width=120)
        self.tree_mayor.pack(fill=tb.BOTH, expand=tb.YES)

        self.tab_balanza = tb.Frame(self.notebook)
        self.notebook.add(self.tab_balanza, text="Balanza de Comprobación")
        self.tree_balanza = tb.Treeview(self.tab_balanza, columns=("Cuenta", "Debe", "Haber"), show='headings', selectmode='browse')
        for col in ("Cuenta", "Debe", "Haber"):
            self.tree_balanza.heading(col, text=col)
            self.tree_balanza.column(col, anchor=tb.W if col=="Cuenta" else tb.E, width=140)
        self.tree_balanza.pack(fill=tb.BOTH, expand=tb.YES)

        self.tab_balance = tb.Frame(self.notebook)
        self.notebook.add(self.tab_balance, text="Balance General")
        self.balance_text = tb.Text(self.tab_balance, height=15, font=("Consolas", 12), background="#212529", foreground="#f8f9fa")
        self.balance_text.pack(fill=tb.BOTH, expand=tb.YES)

        self.tab_historial = tb.Frame(self.notebook)
        self.notebook.add(self.tab_historial, text="Historial de Asientos")
        self.tree_historial = tb.Treeview(self.tab_historial, columns=("ID", "Descripción", "Fecha", "Cargos", "Abonos"), show='headings', selectmode='browse')
        for col, width in zip(("ID", "Descripción", "Fecha", "Cargos", "Abonos"), (50, 200, 100, 250, 250)):
            self.tree_historial.heading(col, text=col)
            self.tree_historial.column(col, width=width, anchor=tb.W if col=="Descripción" else tb.E)
        self.tree_historial.pack(fill=tb.BOTH, expand=tb.YES)

    def agregar_fila_cargo(self):
        frame = tb.Frame(self.cargos_frame)
        frame.pack(fill=tb.X, pady=2)
        cuenta_cb = tb.Combobox(frame, values=self.cuentas_disponibles, width=20)
        cuenta_cb.pack(side=tb.LEFT, padx=5)
        monto_entry = tb.Entry(frame, width=12)
        monto_entry.pack(side=tb.LEFT, padx=5)
        self.cargos_widgets.append((cuenta_cb, monto_entry))

    def agregar_fila_abono(self):
        frame = tb.Frame(self.abonos_frame)
        frame.pack(fill=tb.X, pady=2)
        cuenta_cb = tb.Combobox(frame, values=self.cuentas_disponibles, width=20)
        cuenta_cb.pack(side=tb.LEFT, padx=5)
        monto_entry = tb.Entry(frame, width=12)
        monto_entry.pack(side=tb.LEFT, padx=5)
        self.abonos_widgets.append((cuenta_cb, monto_entry))

    def registrar_asiento(self):
        descripcion = self.desc_entry.get().strip()
        fecha = self.fecha_entry.get().strip()
        if not descripcion:
            messagebox.showerror("Error", "La descripción es obligatoria.")
            return
        try:
            datetime.strptime(fecha, "%Y-%m-%d")
        except:
            messagebox.showerror("Error", "Fecha inválida. Use formato YYYY-MM-DD.")
            return

        cargos = {}
        for cuenta_cb, monto_entry in self.cargos_widgets:
            cuenta = cuenta_cb.get().strip()
            monto_str = monto_entry.get().strip()
            if cuenta and monto_str:
                try:
                    monto = float(monto_str)
                    if monto <= 0:
                        messagebox.showerror("Error", f"Monto inválido en cargos: {monto_str}")
                        return
                    cargos[cuenta] = cargos.get(cuenta, 0) + monto
                except:
                    messagebox.showerror("Error", f"Monto inválido en cargos: {monto_str}")
                    return

        abonos = {}
        for cuenta_cb, monto_entry in self.abonos_widgets:
            cuenta = cuenta_cb.get().strip()
            monto_str = monto_entry.get().strip()
            if cuenta and monto_str:
                try:
                    monto = float(monto_str)
                    if monto <= 0:
                        messagebox.showerror("Error", f"Monto inválido en abonos: {monto_str}")
                        return
                    abonos[cuenta] = abonos.get(cuenta, 0) + monto
                except:
                    messagebox.showerror("Error", f"Monto inválido en abonos: {monto_str}")
                    return

        if not cargos or not abonos:
            messagebox.showerror("Error", "Debe ingresar al menos un cargo y un abono.")
            return

        ok, msg = self.db.registrar_asiento(descripcion, fecha, cargos, abonos)
        if not ok:
            messagebox.showerror("Error", msg)
            return

        messagebox.showinfo("Éxito", msg)
        self.limpiar_formulario()
        self.cargar_reportes(resaltar_cuentas=set(cargos.keys()).union(abonos.keys()))

    def limpiar_formulario(self):
        self.desc_entry.delete(0, 'end')
        self.fecha_entry.delete(0, 'end')
        self.fecha_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))
        for cuenta_cb, monto_entry in self.cargos_widgets:
            cuenta_cb.set('')
            monto_entry.delete(0, 'end')
        for cuenta_cb, monto_entry in self.abonos_widgets:
            cuenta_cb.set('')
            monto_entry.delete(0, 'end')

    def cargar_reportes(self, resaltar_cuentas=None):
        if resaltar_cuentas is None:
            resaltar_cuentas = set()

        for i in self.tree_mayor.get_children():
            self.tree_mayor.delete(i)
        for nombre, debe, haber in self.db.obtener_cuentas():
            saldo = debe - haber
            tag = 'resaltar' if nombre in resaltar_cuentas else ''
            self.tree_mayor.insert('', 'end', values=(nombre, f"${debe:,.2f}", f"${haber:,.2f}", f"${saldo:,.2f}"), tags=(tag,))

        for i in self.tree_balanza.get_children():
            self.tree_balanza.delete(i)
        for nombre, debe, haber in self.db.obtener_cuentas():
            tag = 'resaltar' if nombre in resaltar_cuentas else ''
            self.tree_balanza.insert('', 'end', values=(nombre, f"${debe:,.2f}", f"${haber:,.2f}"), tags=(tag,))

        activos, pasivos, patrimonio = 0, 0, 0
        for nombre, debe, haber in self.db.obtener_cuentas():
            saldo = debe - haber
            if nombre in ['Caja', 'Banco', 'Acciones, haciendo o almacén', 'Terreno', 'Edificio', 
                         'Mobiliario y equipo', 'Equipo de cómputo y electrónico', 'Equipo de transporte',
                         'Gastos de instalación', 'Clientes', 'Papelería', 'Rentas pagadas por anticipado']:
                activos += saldo if saldo > 0 else 0
            elif nombre in ['Proveedores', 'Anticipo de clientes']:
                pasivos += -saldo if saldo < 0 else 0
            elif nombre == 'Capital':
                patrimonio += -saldo if saldo < 0 else 0
                
        texto = (
            f"ACTIVOS: ${activos:,.2f}\n"
            f"PASIVOS: ${pasivos:,.2f}\n"
            f"PATRIMONIO: ${patrimonio:,.2f}\n"
            f"TOTAL PASIVOS + PATRIMONIO: ${pasivos + patrimonio:,.2f}\n"
            f"SUMA ACTIVOS: ${activos:,.2f}\n"
            f"DIFERENCIA: ${activos - (pasivos + patrimonio):,.2f}\n"
        )
        self.balance_text.delete(1.0, 'end')
        self.balance_text.insert('end', texto)

        for i in self.tree_historial.get_children():
            self.tree_historial.delete(i)
        for asiento_id, descripcion, fecha in self.db.obtener_asientos():
            movimientos = self.db.obtener_movimientos_por_asiento(asiento_id)
            cargos = ", ".join([f"{m[0]}: ${m[2]:.2f}" for m in movimientos if m[1] == 'debe'])
            abonos = ", ".join([f"{m[0]}: ${m[2]:.2f}" for m in movimientos if m[1] == 'haber'])
            self.tree_historial.insert('', 'end', values=(asiento_id, descripcion, fecha, cargos, abonos))

        self.tree_mayor.tag_configure('resaltar', background='#343a40', foreground='#ffc107')
        self.tree_balanza.tag_configure('resaltar', background='#343a40', foreground='#ffc107')

    def exportar_pdf(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if not ruta:
            return
        c = canvas.Canvas(ruta, pagesize=letter)
        ancho, alto = letter
        c.setFont("Helvetica-Bold", 16)
        c.drawString(30, alto - 50, "Reporte Contable - ReStaúcarle El Sabor de un Sacro")

        y = alto - 80
        c.setFont("Helvetica-Bold", 14)
        c.drawString(30, y, "Libro Mayor")
        y -= 20
        c.setFont("Helvetica", 10)
        cuentas = self.db.obtener_cuentas()
        c.drawString(30, y, "Cuenta")
        c.drawString(200, y, "Debe")
        c.drawString(280, y, "Haber")
        c.drawString(360, y, "Saldo")
        y -= 15
        for nombre, debe, haber in cuentas:
            saldo = debe - haber
            c.drawString(30, y, nombre)
            c.drawRightString(250, y, f"${debe:,.2f}")
            c.drawRightString(330, y, f"${haber:,.2f}")
            c.drawRightString(410, y, f"${saldo:,.2f}")
            y -= 15
            if y < 100:
                c.showPage()
                y = alto - 50

        y -= 20
        c.setFont("Helvetica-Bold", 14)
        c.drawString(30, y, "Balance General")
        y -= 20
        
        activos, pasivos, patrimonio = 0, 0, 0
        for nombre, debe, haber in cuentas:
            saldo = debe - haber
            if nombre in ['Caja', 'Banco', 'Acciones, haciendo o almacén', 'Terreno', 'Edificio', 
                         'Mobiliario y equipo', 'Equipo de cómputo y electrónico', 'Equipo de transporte',
                         'Gastos de instalación', 'Clientes', 'Papelería', 'Rentas pagadas por anticipado']:
                activos += saldo if saldo > 0 else 0
            elif nombre in ['Proveedores', 'Anticipo de clientes']:
                pasivos += -saldo if saldo < 0 else 0
            elif nombre == 'Capital':
                patrimonio += -saldo if saldo < 0 else 0
                
        c.setFont("Helvetica", 10)
        c.drawString(30, y, f"ACTIVOS: ${activos:,.2f}")
        y -= 15
        c.drawString(30, y, f"PASIVOS: ${pasivos:,.2f}")
        y -= 15
        c.drawString(30, y, f"PATRIMONIO: ${patrimonio:,.2f}")
        y -= 15
        c.drawString(30, y, f"TOTAL PASIVOS + PATRIMONIO: ${pasivos + patrimonio:,.2f}")
        y -= 15
        c.drawString(30, y, f"SUMA ACTIVOS: ${activos:,.2f}")
        y -= 15
        c.drawString(30, y, f"DIFERENCIA: ${activos - (pasivos + patrimonio):,.2f}")
        
        c.showPage()
        c.save()
        messagebox.showinfo("Éxito", f"PDF exportado correctamente a: {ruta}")

# Ejecutar la aplicación
if __name__ == "__main__":
    app = App()
    app.mainloop()