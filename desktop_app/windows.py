import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox, ttk
import sqlite3

# Einheitliche Design-Palette
BG_MAIN = ("#F2F4F7", "#0F111A")  # Helles Grau für Light Mode, sehr dunkles Grau für Dark Mode
BG_CARD = ("#FFFFFF", "#161925")  # Weiß für Light Mode, dunkles Grau für Dark Mode
TEXT_MAIN = ("#1C1C1E", "#FFFFFF") # Sehr dunkles Grau für Text im Light Mode, reines Weiß für Dark Mode
ACCENT_COLOR = ("#007AFF", "#7000FF")  # Blau für Light Mode, Lila für Dark Mode
HOVER_COLOR = ("#E5E9F0", "#22263F") # Sanfter Hover-Ton

class BaseFrame(ctk.CTkFrame):
    """Basis-Klasse für alle Fenster-Frames."""
    def __init__(self, master, app_instance, title, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.app = app_instance
        self.connect_db = self.app.connect_db


    def clear_fields(self, *widgets):
        """Hilfsmethode zum Leeren von Eingabefeldern."""
        for widget in widgets:
            widget.delete(0, 'end')

    def apply_treeview_theme(self, tree_widget):
        """Erzeugt ein fließendes, modernes Tabellen-Styling ohne Altlasten."""
        style = ttk.Style()
        style.theme_use("default") # Überschreibt OS-Standard-Restriktionen

        current_mode = ctk.get_appearance_mode().lower()

        if current_mode == "dark":
            bg_color = "#161925"
            field_bg = "#161925"
            text_color = "#FFFFFF"
            selected_bg = "#7000FF"
            header_bg = "#1E2235"
        else:
            bg_color = "#FFFFFF"
            field_bg = "#FFFFFF"
            text_color = "#1C1C1E"
            selected_bg = "#007AFF"
            header_bg = "#E5E9F0"
        
        style.configure(
            "Custom.Treeview",
            background=bg_color,
            foreground=text_color,
            fieldbackground=field_bg,
            rowheight=38,
            font=("SF Pro Text", 11),
            borderwidth=0
        )

        #Selektionsfarben
        style.map(
            "Custom.Treeview",
            background=[("selected", selected_bg)],
            foreground=[("selected", "#FFFFFF")]
        )

        style.configure(
            "Custom.Treeview.Heading",
            background=header_bg,
            foreground=text_color,
            relief="flat",
            font=("SF Pro Text", 12, "bold")
        )

        style.map(
            "Custom.Treeview.Heading",
            background=[("active", selected_bg)],
            foreground=[("active", "#FFFFFF")]
        )


# --- WARENEINGANG ---
class WareneingangWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Wareneingang buchen", **kwargs)

        self.container = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD, border_width=0)
        self.container.pack(fill="both", expand=True, padx=40, pady=20)

        ctk.CTkLabel(self.container, text="Wareneingang buchen", font=("SF Pro Display", 13), text_color=TEXT_MAIN).pack(pady=(10,0))

        ctk.CTkLabel(self.container, text="Artikel (Name oder Nummer):", font=("SF Pro Text", 13), text_color=TEXT_MAIN).pack(pady=(10, 0))
        self.artikel_input = ctk.CTkEntry(self.container, width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR, placeholder_text="z.B. Art-001")
        self.artikel_input.pack(pady=10)

        ctk.CTkLabel(self.container, text="Anzahl hinzufügen:", font=("SF Pro Display", 22, "bold"), text_color=TEXT_MAIN).pack(pady=(30, 20))
        self.menge_input = ctk.CTkEntry(self.container, width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR, placeholder_text="Menge")
        self.menge_input.pack(pady=10)

        self.status_label = ctk.CTkLabel(self.container, text="", font=("SF Pro Text", 13))
        self.status_label.pack(pady=10)

        self.btn = ctk.CTkButton(self.container, text="Bestand erhöhen", height=40, width= 200, corner_radius=10, fg_color=ACCENT_COLOR, font=("SF Pro Text", 14, "bold"), command=self.process)
        self.btn.pack(pady=20)

    def process(self):
        art = self.artikel_input.get().strip()
        qty = self.menge_input.get().strip()
        
        if not art or not qty:
            self.status_label.configure(text="Bitte alle Felder ausfüllen!", text_color="red")
            return

        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT menge FROM artikel WHERE artikelnummer=? OR name=?", (art, art))
            res = cursor.fetchone()

            if res:
                new_qty = res[0] + int(qty)
                cursor.execute("UPDATE artikel SET menge=? WHERE artikelnummer=? OR name=?", (new_qty, art, art))
                conn.commit()
                self.status_label.configure(text=f"Bestand aktualisiert: {new_qty}", text_color="green")
                self.clear_fields(self.artikel_input, self.menge_input)
            else:
                self.status_label.configure(text="Artikel nicht gefunden!", text_color="red")
            conn.close()
        except ValueError:
            self.status_label.configure(text="Menge muss eine Zahl sein!", text_color="red")

# --- INVENTAR / TABELLE ---
class InventoryWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Lagerübersicht", **kwargs)

        # Obere Steuerungs-Kachel für Suche
        search_card = ctk.CTkFrame(self, corner_radius=15, fg_color=BG_CARD)
        search_card.pack(fill="x", padx=20, pady=(10, 0))

        self.search_bar = ctk.CTkEntry(
            search_card,
            placeholder_text="Suche nach Name oder Nummer...",
            width=500, height=38, corner_radius=10,
            fg_color=BG_MAIN, border_color=HOVER_COLOR
        )

        self.search_bar.pack(pady=10, padx=20, side="left")
        self.search_bar.bind("<KeyRelease>", lambda e: self.refresh_data())


        # Tabellen-Container
        self.table_container = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD)
        self.table_container.pack(fill="both", expand=True, padx=20, pady=20)

        cols = ("ID", "Name", "Bestand", "Lagerort", "Art.-Nr.")
        self.tree = ttk.Treeview(self.table_container, columns=cols, show="headings", style="Custom.Treeview")
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")

        self.tree.pack(side="left", fill="both", expand=True, padx=15, pady=15)
        
        scroll = ctk.CTkScrollbar(self.table_container, command=self.tree.yview)
        scroll.pack(side="right", fill="y", padx=(0, 10), pady=15)
        self.tree.configure(yscrollcommand=scroll.set)

        self.refresh_data()


    def refresh_data(self):
        #Aktualisiert Styles Dynamisch beim Tab-Wechsel (wichtig für Echtzeit-Theme-Wechsel)
        self.apply_treeview_theme(self.tree)

        term = self.search_bar.get().strip()
        for item in self.tree.get_children(): self.tree.delete(item)
        
        conn = self.connect_db()
        if term:
            query = "SELECT rowid, name, menge, standort, artikelnummer FROM artikel WHERE name LIKE ? OR artikelnummer LIKE ?"
            cur = conn.execute(query, (f"%{term}%", f"%{term}%"))
        else:
            query = "SELECT rowid, name, menge, standort, artikelnummer FROM artikel"
            cur = conn.execute(query)
        
        for row in cur.fetchall():
            self.tree.insert("", "end", values=row)
        conn.close()

# --- WARENAUSGANG ---
class WarenausgangWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Warenausgang / Entnahme", **kwargs)

        self.container = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD)
        self.container.pack(fill="both", expand=True, padx=40, pady=20)

        ctk.CTkLabel(self.container, text="Warenausgang / Entnahme", font=("SF Pro Display", 22, "bold"), text_color=TEXT_MAIN).pack(pady=(30, 20))

        ctk.CTkLabel(self.container, text="Artikel (Name oder Nummer):", font=("SF Pro Display", 13)).pack(pady=(10, 0))
        self.art_in = ctk.CTkEntry(self.container, width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.art_in.pack(pady=5)

        ctk.CTkLabel(self.container, text="Menge entnehmen:", font=("SF Pro Display", 13)).pack(pady=(10, 0))
        self.qty_in = ctk.CTkEntry(self.container, width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.qty_in.pack(pady=5)

        self.status = ctk.CTkLabel(self.container, text="", font=("SF Pro Text", 13))
        self.status.pack(pady=10)

        ctk.CTkButton(self.container, text="Entnahme buchen", fg_color=("#E53E3E", "#A51D24"), hover_color=("#C53030", "#731217"), font=("SF Pro Text", 14, "bold") ,command=self.process).pack(pady=20)

    def process(self):
        art = self.art_in.get().strip()
        qty_s = self.qty_in.get().strip()

        try:
            qty = int(qty_s)
            conn = self.connect_db()
            cur = conn.cursor()
            cur.execute("SELECT menge FROM artikel WHERE artikelnummer=? OR name=?", (art, art))
            res = cur.fetchone()

            if res:
                if res[0] >= qty:
                    new_val = res[0] - qty
                    cur.execute("UPDATE artikel SET menge=? WHERE artikelnummer=? OR name=?", (new_val, art, art))
                    conn.commit()
                    self.status.configure(text=f"Entnommen. Restbestand: {new_val}", text_color="green")
                    self.clear_fields(self.art_in, self.qty_in)
                else:
                    self.status.configure(text=f"Fehler: Nur {res[0]} auf Lager!", text_color="red")
            else:
                self.status.configure(text="Artikel nicht gefunden!", text_color="red")
            conn.close()
        except:
            self.status.configure(text="Ungültige Eingabe!", text_color="red")

# --- ARTIKELANLAGE ---
class ArtikelanlageWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Neuen Artikel anlegen", **kwargs)

        f = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD)
        f.pack(fill="both", expand=True, padx=40, pady=20)

        ctk.CTkLabel(f, text="Neuen Artikel registrieren", font=("SF Pro Display", 22, "bold"), text_color=TEXT_MAIN).pack(pady=(30,15))

        self.in_name = ctk.CTkEntry(f, placeholder_text="Bezeichnung", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.in_name.pack(pady=10)
        self.in_nr = ctk.CTkEntry(f, placeholder_text="Artikelnummer (Eindeutig)", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.in_nr.pack(pady=10)
        self.in_qty = ctk.CTkEntry(f, placeholder_text="Anfangsbestand", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.in_qty.pack(pady=10)
        self.in_loc = ctk.CTkEntry(f, placeholder_text="Lagerort (z.B. Regal A1)", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.in_loc.pack(pady=10)

        ctk.CTkButton(f, text="In Datenbank speichern", height=42, width=220, corner_radius=10, fg_color=ACCENT_COLOR, font=("SF Pro Text", 14, "bold"), command=self.save).pack(pady=25)

    def save(self):
        try:
            conn = self.connect_db()
            conn.execute("INSERT INTO artikel (name, artikelnummer, menge, standort) VALUES (?,?,?,?)",
                         (self.in_name.get(), self.in_nr.get(), int(self.in_qty.get()), self.in_loc.get()))
            conn.commit()
            conn.close()
            messagebox.showinfo("IMS", "Artikel erfolgreich angelegt!")
            self.clear_fields(self.in_name, self.in_nr, self.in_qty, self.in_loc)
        except Exception as e:
            messagebox.showerror("Fehler", f"Konnte Artikel nicht speichern: {e}")

# --- BESTELLUNGEN ---
class OrderingWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Nachbestellungen prüfen", **kwargs)

        self.info = ctk.CTkLabel(self, text="Folgende Artikel haben einen kritischen Bestand (< 5 Stück):", font=("SF Pro Display", 20, "bold"), text_color=TEXT_MAIN)
        self.info.pack(pady=(20,10), padx=20, anchor="w")

        self.table_f = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD)
        self.table_f.pack(fill="both", expand=True, padx=20, pady=10)

        self.tree = ttk.Treeview(self.table_f, columns=("N", "B"), show="headings", style="Custom.Treeview")
        self.tree.heading("N", text="Artikelname")
        self.tree.heading("B", text="Aktueller Bestand")
        self.tree.pack(fill="both", expand=True, padx=15, pady=15)

        ctk.CTkButton(self, text="Liste aktualisieren", height=38, corner_radius=10, fg_color=ACCENT_COLOR, font=("SF Pro Text", 13, "bold"),command=self.load).pack(pady=15)


    def load(self):
        self.apply_treeview_theme(self.tree)
        for i in self.tree.get_children(): self.tree.delete(i)
        conn = self.connect_db()
        cur = conn.execute("SELECT name, menge FROM artikel WHERE menge < 5")
        for row in cur:
            self.tree.insert("", "end", values=row)
        conn.close()

# --- RETOUREN ---
class RetourenWindow(BaseFrame):
    def __init__(self, master, app_instance, **kwargs):
        super().__init__(master, app_instance, "Retouren erfassen", **kwargs)

        f = ctk.CTkFrame(self, corner_radius=20, fg_color=BG_CARD)
        f.pack(fill="both", expand=True, padx=40, pady=20)

        ctk.CTkLabel(f, text="Retouren erfassen", font=("SF Pro Display", 22, "bold"), text_color=TEXT_MAIN).pack(pady=(30,15))

        self.art_in = ctk.CTkEntry(f, placeholder_text="Artikelnummer", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.art_in.pack(pady=10)
        self.qty_in = ctk.CTkEntry(f, placeholder_text="Menge", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.qty_in.pack(pady=10)
        self.reason = ctk.CTkEntry(f, placeholder_text="Grund (Optional)", width=350, height=38, corner_radius=10, fg_color=BG_MAIN, border_color=HOVER_COLOR)
        self.reason.pack(pady=10)

        ctk.CTkButton(f, text="Retoure einbuchen", height=40, width=200, corner_radius=10, fg_color=ACCENT_COLOR, font=("SF Pro Text", 14, "bold"), command=self.process).pack(pady=25)

    def process(self):
        # Hier nutzen wir einfach die Wareneingangs-Logik
        art = self.art_in.get()
        qty = self.qty_in.get()
        if art and qty:
            try:
                conn = self.connect_db()
                cur = conn.cursor()
                cur.execute("SELECT menge FROM artikel WHERE artikelnummer=? OR name=?", (art, art))
                res = cur.fetchone()
                if res:
                    new = res[0] + int(qty)
                    cur.execute("UPDATE artikel SET menge=? WHERE artikelnummer=? OR name=?", (new, art, art))
                    conn.commit()
                    messagebox.showinfo("Retoure", f"Erfolgreich verbucht. Neuer Bestand: {new}")
                    self.clear_fields(self.art_in, self.qty_in, self.reason)
                conn.close()
            except:
                pass