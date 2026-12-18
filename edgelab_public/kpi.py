# ==========================================================
# KPI.PY
# Langfristige KPI-Ansicht für den Trading Simulator
#
# WICHTIG:
# - Keine Berechnungen aus engine_v2.py hier hinein kopieren.
# - Diese Datei ist für Darstellung, Eingaben und Tabellen zuständig.
# - Die Engine liefert später ein results-Dictionary.
# - app.py bindet diese Ansicht nur noch ein.
# ==========================================================

import customtkinter as ctk


# ==========================================================
# FARBEN / STYLE
# ==========================================================

BG = "#1e1e1e"
PANEL = "#252525"
HEADER = "#252525"
TEXT_MUTED = "#bdbdbd"
BORDER = "#3a3a3a"
RADIUS = 10


# ==========================================================
# HILFSFUNKTIONEN
# ==========================================================

def clear_children(parent):
    """Entfernt alle Widgets eines Containers."""
    for widget in parent.winfo_children():
        widget.destroy()


def create_table_header(parent, columns):

    header = ctk.CTkFrame(
        parent,
        fg_color=HEADER,
        height=35
    )

    header.pack(
        fill="x",
        pady=(0, 10)
    )

    header.pack_propagate(False)

    column_widths = [
        90,   # Veränderung
        70,   # 2 -> 1
        70,   # 3 -> 1
        70,   # 3 -> 2
        90,   # Winrate
        80,   # EV
        80,   # Max DD
        80,   # Avg DD
        100,  # Avg DD Trades
        110,  # Max Trades DD
        80,   # Avg Win
        70    # Sharpe
    ]

    total_min_width = sum(column_widths)

    for i, column in enumerate(columns):

        header.grid_columnconfigure(
            i,
            minsize=column_widths[i],
            weight=1
        )

        ctk.CTkLabel(
            header,
            text=column,
            font=("Segoe UI", 12, "bold"),
            anchor="w"
        ).grid(
            row=0,
            column=i,
            sticky="w",
            padx=(12, 5)
        )

    return header


def _add_robustness_row(
    self,
    parent,
    values
):

    row = ctk.CTkFrame(
        parent,
        fg_color="transparent"
    )

    row.pack(
        fill="x",
        pady=1
    )

    column_widths = [
        90,   # Veränderung
        70,   # 2 -> 1
        70,   # 3 -> 1
        70,   # 3 -> 2
        90,   # Winrate
        80,   # EV
        80,   # Max DD
        80,   # Avg DD
        100,  # Avg DD Trades
        110,  # Max Trades DD
        80,   # Avg Win
        70    # Sharpe
    ]

    for column, value in enumerate(values):

        row.grid_columnconfigure(
            column,
            minsize=column_widths[column],
            weight=0
        )

        label = ctk.CTkLabel(
            row,
            text=str(value),
            anchor="w"
        )

        label.grid(
            row=0,
            column=column,
            sticky="w",
            padx=(12, 8),
            pady=3
        )

def add_table_row(parent, values):
    """
    Fügt eine Datenzeile hinzu.

    Wichtig:
    Dieselben Spaltenbreiten wie beim Header.
    Das verhindert das bisherige Verrutschen von
    Anzahl / % gegenüber dem Header.
    """
    row = ctk.CTkFrame(
        parent,
        fg_color="transparent",
        height=30
    )

    row.pack(
        fill="x",
        pady=1
    )

    row.pack_propagate(False)

    for i, value in enumerate(values):
        row.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(
            row,
            text=str(value),
            font=("Segoe UI", 13),
            anchor="w"
        ).grid(
            row=0,
            column=i,
            sticky="ew",
            padx=(12, 8)
        )

    return row


def create_kpi_card(parent, title):
    """Erstellt eine einzelne KPI-Karte."""
    card = ctk.CTkFrame(
        parent,
        fg_color=PANEL,
        corner_radius=12,
        border_width=1,
        border_color=BORDER
    )

    ctk.CTkLabel(
        card,
        text=title,
        font=("Segoe UI", 12),
        text_color=TEXT_MUTED
    ).pack(
        anchor="w",
        padx=14,
        pady=(10, 2)
    )

    value = ctk.CTkLabel(
        card,
        text="--",
        font=("Segoe UI", 22, "bold")
    )

    value.pack(
        anchor="w",
        padx=14,
        pady=(0, 10)
    )

    return card, value


# ==========================================================
# KPI-ANSICHT
# ==========================================================

class KPIView:
    """
    Eigenständige KPI-Seite.

    Diese Klasse kennt keine Engine-Berechnungen.
    Sie erwartet später nur Ergebnisse von engine_v2.py.

    Beispiel:
        view = KPIView(parent, analyse_callback=run_analysis)
        view.update(results)
    """

    def __init__(self, parent, analyse_callback=None):
        self.parent = parent
        self.analyse_callback = analyse_callback
        self.kpi_values = {}

        self.page = ctk.CTkScrollableFrame(
            parent,
            fg_color=BG
        )

        self.page.pack(
            fill="both",
            expand=True
        )

        self._build()

    # ======================================================
    # AUFBAU
    # ======================================================
    def get_calculation_settings(self):
        """
        Liest die drei getrennten Einstellungsebenen:

        1. R-Werte (Gewinn)
        2. Robustheits-Gewichtungen
        3. Risiko und 3,1-Anteil
        """

        return {
            "gewinn_1x": self._read_float(
                self.entry_1x,
                1.8
            ),
            "gewinn_2x": self._read_float(
                self.entry_2x,
                2.6
            ),
            "gewinn_33": self._read_float(
                self.entry_33,
                3.4
            ),
            "gewicht_21": self._read_float(
                self.weight_21,
                2.0
            ),
            "gewicht_31": self._read_float(
                self.weight_31,
                1.0
            ),
            "gewicht_32": self._read_float(
                self.weight_32,
                1.0
            ),
            "gewicht_2x": self._read_float(
                self.entry_weight_2x,
                2.0
            ),
            "gewicht_33": self._read_float(
                self.entry_weight_33,
                1.0
            ),
            "risk": self._read_float(
                self.entry_risk,
                1.0
            ),
            "anteil_31": self._read_float(
                self.entry_31_share,
                0.5
            ),
            "kpi_21_enabled": self.kpi_21_var.get(),
            "kpi_21_value": self._read_float(
                self.kpi_21_entry,
                0.5
            ),
            "kpi_31_enabled": self.kpi_31_var.get(),
            "kpi_31_value": self._read_float(
                self.kpi_31_entry,
                0.5
            ),
            "kpi_32_enabled": self.kpi_32_var.get(),
            "kpi_32_value": self._read_float(
                self.kpi_32_entry,
                0.5
            )
        }

    def _run_analysis(self):

        if self.analyse_callback is None:
            return

        self.analyse_callback()


    @staticmethod
    def _read_float(
        entry,
        default
        ):

            try:

                value = entry.get()

                value = (
                    value
                    .replace(",", ".")
                    .replace("R", "")
                    .replace("%", "")
                    .strip()
                )

                return float(value)

            except (
                TypeError,
                ValueError
            ):

                return default


    def _build(self):

        # --------------------------------------------------
        # TITEL
        # --------------------------------------------------

        ctk.CTkLabel(
            self.page,
            text="KPIs",
            font=("Segoe UI", 28, "bold")
        ).pack(
            anchor="w",
            padx=20,
            pady=(20, 12)
        )

        # --------------------------------------------------
        # OBERER BEREICH
        # LINKS: BERECHNUNGSEINSTELLUNGEN
        # RECHTS: ERKLÄRUNGEN
        # --------------------------------------------------

        top = ctk.CTkFrame(
            self.page,
            fg_color="transparent"
        )

        top.pack(
            fill="x",
            padx=20,
            pady=(0, 12)
        )

        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=1)

        self._build_settings(top)
        self._build_definitions(top)


        # --------------------------------------------------
        # ROBUSTHEITS-TABELLE
        # --------------------------------------------------


        
        self._build_robustness_table()

    # ======================================================
    # BERECHNUNGSEINSTELLUNGEN
    # ======================================================

    def _build_settings(self, parent):

        frame = ctk.CTkFrame(
            parent,
            fg_color=PANEL,
            corner_radius=RADIUS
        )

        frame.grid(
            row=0,
            column=0,
            padx=(0, 6),
            sticky="nsew"
        )

        ctk.CTkLabel(
            frame,
            text="Berechnungseinstellungen",
            font=("Segoe UI", 18, "bold")
        ).pack(
            anchor="w",
            padx=15,
            pady=(14, 12)
        )

        # --------------------------------------------------
        # GEWINN
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Gewinn (R)",
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_MUTED
        ).pack(
            anchor="w",
            padx=15,
            pady=(8, 4)
        )

        self.entry_1x = self._setting_row(
            frame,
            "1,x Gewinn:",
            "1.8 R"
        )

        self.entry_2x = self._setting_row(
            frame,
            "2,x Gewinn:",
            "2.6 R"
        )

        self.entry_33 = self._setting_row(
            frame,
            "3,3 Gewinn:",
            "3.4 R"
        )

        # --------------------------------------------------
        # KPI ERSETZUNG
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="KPI Ersetzung",
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_MUTED
        ).pack(
            anchor="w",
            padx=15,
            pady=(12, 4)
        )

        self.kpi_replacement_frame = ctk.CTkFrame(
            frame,
            fg_color="transparent"
        )
        self.kpi_replacement_frame.pack(
            fill="x",
            padx=15,
            pady=(0, 4)
        )

        for i in range(3):
            self.kpi_replacement_frame.grid_columnconfigure(i, weight=1)

        self.kpi_21_var = ctk.BooleanVar(value=False)
        self.kpi_31_var = ctk.BooleanVar(value=False)
        self.kpi_32_var = ctk.BooleanVar(value=False)

        self.kpi_21_entry = self._kpi_replacement_row(
            self.kpi_replacement_frame,
            "2,1:",
            "0",
            self.kpi_21_var,
            column=0
        )
        self.kpi_31_entry = self._kpi_replacement_row(
            self.kpi_replacement_frame,
            "3,1:",
            "0",
            self.kpi_31_var,
            column=1
        )
        self.kpi_32_entry = self._kpi_replacement_row(
            self.kpi_replacement_frame,
            "3,2:",
            "0",
            self.kpi_32_var,
            column=2
        )

        # --------------------------------------------------
        # GEWICHTUNG
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Gewichtung",
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_MUTED
        ).pack(
            anchor="w",
            padx=15,
            pady=(12, 4)
        )

        self.weight_21 = self._setting_row(
            frame,
            "2,1 Gewichtung:",
            "2.0"
        )

        self.weight_31 = self._setting_row(
            frame,
            "3,1 Gewichtung:",
            "1.0"
        )

        self.weight_32 = self._setting_row(
            frame,
            "3,2 Gewichtung:",
            "1.0"
        )

        self.entry_weight_2x = self._setting_row(
            frame,
            "2,x Gewichtung:",
            "2.0"
        )

        self.entry_weight_33 = self._setting_row(
            frame,
            "3,3 Gewichtung:",
            "1.0"
        )

        # --------------------------------------------------
        # RISIKO & ANTEIL
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Risiko & Anteil",
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT_MUTED
        ).pack(
            anchor="w",
            padx=15,
            pady=(12, 4)
        )

        self.entry_risk = self._setting_row(
            frame,
            "Risiko:",
            "1.0 %"
        )
        self.entry_31_share = self._setting_row(
            frame,
            "3,1 Anteil:",
            "0.5"
        )

        self.analyse_button = ctk.CTkButton(
            frame,
            text="ANALYSE",
            height=38,
            command=self._run_analysis
        )

        self.analyse_button.pack(
            fill="x",
            padx=15,
            pady=(16, 15)
        )

    def _setting_row(self, parent, label, default):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            padx=15,
            pady=4
        )

        ctk.CTkLabel(
            row,
            text=label,
            font=("Segoe UI", 13)
        ).pack(
            side="left"
        )

        entry = ctk.CTkEntry(
            row,
            width=110
        )

        entry.insert(0, default)

        entry.pack(
            side="right"
        )

        return entry

    def _kpi_replacement_row(self, parent, label, default, enabled_var, column=0):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.grid(
            row=0,
            column=column,
            padx=(0, 10),
            pady=4,
            sticky="nsew"
        )

        switch = ctk.CTkSwitch(
            row,
            text=label,
            variable=enabled_var,
            onvalue=True,
            offvalue=False,
            width=80
        )
        switch.pack(
            side="top",
            pady=(0, 4)
        )

        entry = ctk.CTkEntry(
            row,
            width=80
        )

        entry.insert(0, default)

        entry.pack(
            side="top"
        )

        return entry

    # ======================================================
    # ERKLÄRUNGEN
    # ======================================================

# ======================================================
# ERKLÄRUNG / BERECHNUNGSLOGIK
# ======================================================

    # ======================================================
# ERKLÄRUNG / BERECHNUNGSLOGIK
# ======================================================

    def _build_definitions(self, parent):

        frame = ctk.CTkFrame(
            parent,
            fg_color=PANEL,
            corner_radius=RADIUS
        )

        frame.grid(
            row=0,
            column=1,
            padx=(6, 0),
            sticky="nsew"
        )

        ctk.CTkLabel(
            frame,
            text=" Erklärungen ",
            font=("Segoe UI", 18, "bold")
        ).pack(
            anchor="w",
            padx=15,
            pady=(14, 8)
        )

        # --------------------------------------------------
        # BASIS
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Basis:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Die Ausgangswerte kommen nur aus der CSV.\n"
                "Es werden ausschließlich Gewinner aus der jeweiligen "
                "Gruppe verwendet."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )

        # --------------------------------------------------
        # R DER ERSETZTEN KPIS
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="R der ersetzten KPIs:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Hier wird bestimmt, wie hoch das R eines ersetzten "
                "KPIs ist.\n"
                "Aktuell: 0R / BE."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )

        # --------------------------------------------------
        # GEWICHTUNG
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Gewichtung:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Die Gewichtung bestimmt, wie viele Gewinner einer KPI-Gruppe "
                "für die Ersetzung zur Auswahl stehen.\n"
                "Beispiel: Gewichtung 2 -> es stehen doppelt so viele Gewinner "
                "dieser Gruppe zur Ersetzung zur Auswahl."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )

        # --------------------------------------------------
        # 2,X
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="2,x:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Die Gewichtung bestimmt, wie viele 2,2- und 2,3-Gewinner "
                "für 2 -> x zur Ersetzung zur Auswahl stehen.\n"
                "Beispiel: Gewichtung 2 -> es stehen doppelt so viele Gewinner "
                "zur Auswahl."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )

        # --------------------------------------------------
        # 3,3
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="3,3:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Die Gewichtung bestimmt, wie viele 3,3-Gewinner insgesamt "
                "für 3 -> 1 und 3 -> 2 zur Ersetzung zur Auswahl stehen.\n"
                "Beispiel: Gewichtung 3 -> es stehen dreimal so viele 3,3-Gewinner "
                "zur Auswahl."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )

        # --------------------------------------------------
        # 3,1 ANTEIL
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="3,1 Anteil:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Bestimmt, welcher Anteil der 3,3-Gewinner für 3 -> 1 "
                "verwendet wird.\n"
                "Der Rest geht automatisch an 3 -> 2.\n"
                "Beispiel: 60 % -> 60 % für 3 -> 1, 40 % für 3 -> 2."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 6)
        )
        # --------------------------------------------------
        # GRENZE
        # --------------------------------------------------

        ctk.CTkLabel(
            frame,
            text="Grenze:",
            font=("Segoe UI", 14, "bold"),
            anchor="w"
        ).pack(
            anchor="w",
            padx=15,
            pady=(2, 0)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Es können nur die tatsächlich vorhandenen Gewinner "
                "aus der CSV ersetzt werden."
            ),
            font=("Segoe UI", 14),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=500
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 10)
        )

    def _build_robustness_table(self):

        
        self.robustness_columns = [
            "Veränderung",
            "2 -> 1",
            "3 -> 1",
            "3 -> 2",
            "Winrate",
            "EV",
            "Max DD",
            "Avg DD",
            "Avg DD Trades",
            "Max Trades DD",
            "Avg Win",
            "Sharpe"
        ]
        


        # ==========================================================
        # GRUPPENANZAHL
        # ==========================================================

        groups_outer = ctk.CTkFrame(
            self.page,
            fg_color=PANEL,
            corner_radius=RADIUS
        )

        groups_outer.pack(
            fill="x",
            padx=20,
            pady=(0, 15)
        )

        ctk.CTkLabel(
            groups_outer,
            text="Gruppenanzahl",
            font=("Segoe UI", 18, "bold")
        ).pack(
            anchor="w",
            padx=15,
            pady=(14, 10)
        )

        self.groups_bar = ctk.CTkFrame(
            groups_outer,
            fg_color="transparent"
        )

        self.groups_bar.pack(
            fill="x",
            padx=15,
            pady=(0, 16)
        )

        # Use grid for consistent alignment
        self.groups_bar.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.fib1_label = ctk.CTkLabel(
            self.groups_bar,
            text="Fib 1: ---",
            font=("Segoe UI", 13, "bold"),
            anchor="w"
        )
        self.fib1_label.grid(
            row=0,
            column=0,
            padx=(12, 5),
            pady=5,
            sticky="w"
        )

        self.fib2_label = ctk.CTkLabel(
            self.groups_bar,
            text="Fib 2: ---",
            font=("Segoe UI", 13, "bold"),
            anchor="w"
        )
        self.fib2_label.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
            sticky="w"
        )

        self.fib3_label = ctk.CTkLabel(
            self.groups_bar,
            text="Fib 3: ---",
            font=("Segoe UI", 13, "bold"),
            anchor="w"
        )
        self.fib3_label.grid(
            row=0,
            column=2,
            padx=5,
            pady=5,
            sticky="w"
        )

        self.total_winners_label = ctk.CTkLabel(
            self.groups_bar,
            text="Insgesamt Gewinner: ---",
            font=("Segoe UI", 13, "bold"),
            anchor="w"
        )
        self.total_winners_label.grid(
            row=0,
            column=3,
            padx=5,
            pady=5,
            sticky="w"
        )

        outer = ctk.CTkFrame(
            self.page,
            fg_color=PANEL,
            corner_radius=RADIUS
        )

        outer.pack(
            fill="x",
            padx=20,
            pady=(0, 20)
        )

        ctk.CTkLabel(
            outer,
            text="KPI Robustheit",
            font=("Segoe UI", 18, "bold")
        ).pack(
            anchor="w",
            padx=15,
            pady=(14, 10)
        )

        self.robustness_table = ctk.CTkFrame(
            outer,
            fg_color="transparent"
        )

        self.robustness_table.pack(
            fill="x",
            padx=15,
            pady=(0, 15)
        )

        (
            "Häufigkeiten",
            "2 -> 1",
            "3 -> 1",
            "3 -> 2",
            "WR",
            "EV",
            "Max DD",
            "Avg DD",
            "Avg DD Trades",
            "Max Trades in DD",
            "Risk of Ruin",
            "Risk of DD",
            "Avg Win"
        )

        self._draw_robustness_header()

    def _draw_robustness_header(self):

        clear_children(self.robustness_table)

        create_table_header(
            self.robustness_table,
            self.robustness_columns
        )


    # ======================================================
    # ENGINE -> GUI
    # ======================================================

    def update(self, results):
        """
        Aktualisiert die Ansicht mit Ergebnissen aus der Engine.
        Die Berechnung selbst gehört NICHT hier hinein.
        """

        print("!!!!!!!! UPDATE WIRD AUFGERUFEN !!!!!!!!")

        if not results:
            return

        # --------------------------------------------------
        # GEWICHTUNGEN
        # --------------------------------------------------

        self.weight_2x = results.get(
            "gewichtung_2x",
            2.0
        )

        self.weight_33 = results.get(
            "gewichtung_33",
            1.0
        )

        # --------------------------------------------------
        # 6 KPI-KARTEN
        # --------------------------------------------------

        self._set_kpi(
            "Max DD",
            results.get("drawdown")
        )

        self._set_kpi(
            "Avg DD",
            results.get("avg_drawdown")
        )

        self._set_kpi(
            "Max Trades in DD",
            results.get("max_trades_dd")
        )

        self._set_kpi(
            "Risk of Ruin",
            results.get("risk_of_ruin")
        )

        self._set_kpi(
            "Risk of DD",
            results.get("drawdown_risiko")
        )

        self._set_kpi(
            "Avg Win",
            results.get("avg_win")
        )

        # --------------------------------------------------
        # ROBUSTHEITS-TABELLE
        # --------------------------------------------------

        rows = results.get(
            "kpi_tabelle",
            []
        )

        print("========== KPI TABELLE AUS UPDATE ==========")
        print("ANZAHL ZEILEN:", len(rows))

        if rows:
            print("ERSTE ZEILE:", rows[0])

        print("============================================")

        # Tabelle mit allen 5%-Stufen aktualisieren
        self.update_robustness_table(results)


    def update_robustness_table(self, results):

        rows = results.get(
            "kpi_tabelle",
            []
        )

        # ==========================================================
        # GRUPPENANZAHL AKTUALISIEREN
        # ==========================================================

        fibs = results.get(
            "fibs",
            []
        )

        fib1 = sum(
            1
            for fib in fibs
            if fib is not None
            and fib.get("gesetzt") == 1
        )

        fib2 = sum(
            1
            for fib in fibs
            if fib is not None
            and fib.get("gesetzt") == 2
        )

        fib3 = sum(
            1
            for fib in fibs
            if fib is not None
            and fib.get("gesetzt") == 3
        )

        insgesamt_winner = results.get(
            "winner",
            0
        )

        print(
            "LEISTE WINNER:",
            insgesamt_winner
        )

        # ==========================================================
        # GRUPPEN-LABELS
        # ==========================================================

        self.fib1_label.configure(
            text=f"Fib 1: {fib1}"
        )

        self.fib2_label.configure(
            text=f"Fib 2: {fib2}"
        )

        self.fib3_label.configure(
            text=f"Fib 3: {fib3}"
        )

        self.total_winners_label.configure(
            text=f"Insgesamt Gewinner: {insgesamt_winner}"
        )

        # ==========================================================
        # ALTE TABELLE LÖSCHEN
        # ==========================================================

        clear_children(
            self.robustness_table
        )

        # ==========================================================
        # TABELLEN-KOPF
        # ==========================================================

        create_table_header(
            self.robustness_table,
            self.robustness_columns
        )

        # ==========================================================
        # KPI-TABELLE ZEILEN
        # ==========================================================

        print("============================================")
        print("TABELLE ZEILEN WERDEN EINGESETZT")
        print("ANZAHL:", len(rows))

        for i, data in enumerate(rows):

            if data is None:
                continue

            print(
                f"ZEILE {i}:",
                data
            )

            self._add_robustness_row(
                self.robustness_table,
                (
                    # Veränderung
                    f"{data.get('veraenderung', 0)}%",

                    # 2 auf 1
                    self._format_number(
                        data.get("2_auf_1")
                    ),

                    # 3 auf 1
                    self._format_number(
                        data.get("3_auf_1")
                    ),

                    # 3 auf 2
                    self._format_number(
                        data.get("3_auf_2")
                    ),

                    # Winrate
                    self._format_percent(
                        data.get("winrate")
                    ),

                    # EV
                    self._format_r(
                        data.get("ev")
                    ),

                    # Max DD
                    self._format_percent(
                        data.get("drawdown")
                    ),

                    # Avg DD
                    self._format_percent(
                        data.get("avg_drawdown")
                    ),

                    self._format_number( 
                        data.get("avg_dd_trades") 
                    ),

                    # Max Trades in DD
                    self._format_number(
                        data.get("max_trades_dd")
                    ),

                    # Avg Win
                    self._format_percent(
                        data.get("avg_win")
                    ),

                    # Sharpe Ratio
                    self._format_sharpe(
                        data.get("sharpe")
                    ),
                )
            )

        print("TABELLE ZEILEN FERTIG")
        print("============================================")
    



    def _add_robustness_row(
        self,
        parent,
        values
    ):

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            pady=1
        )

        column_widths = [
            90,   # Veränderung
            70,   # 2 -> 1
            70,   # 3 -> 1
            70,   # 3 -> 2
            90,   # Winrate
            80,   # EV
            80,   # Max DD
            80,   # Avg DD
            100,  # Avg DD Trades
            110,  # Max Trades DD
            80,   # Avg Win
            70    # Sharpe
        ]

        for column, value in enumerate(values):
            if column < len(column_widths):
                row.grid_columnconfigure(
                    column,
                    minsize=column_widths[column],
                    weight=1
                )
            else:
                row.grid_columnconfigure(
                    column,
                    weight=1
                )

            label = ctk.CTkLabel(
                row,
                text=str(value),
                anchor="w"
            )

            label.grid(
                row=0,
                column=column,
                sticky="w",
                padx=(12, 5),
                pady=3
            )
    

    # ==========================================================
    # KPI FORMATIERUNG
    # ==========================================================

    def _set_kpi(
        self,
        name,
        value
    ):
        
        print(
            "KPI GUI UPDATE:",
            name,
            "=",
            value,
            "LABEL:",
            name in self.kpi_values
        )
        if name not in self.kpi_values:
            return

        if value is None:

            text = "--"

        elif name == "Risk of Ruin":

            text = f"{float(value) * 100:.2f}%"

        elif name == "Max Trades in DD":

            text = self._format_number(
                value
            )

        else:

            text = self._format_percent(
                value
            )

        self.kpi_values[name].configure(
            text=text
        )


    @staticmethod
    def _format_number(value):

        if value is None:
            return "--"

        try:

            return str(
                int(value)
            )

        except (TypeError, ValueError):

            return str(value)


    @staticmethod
    def _format_percent(value):
        
        if value is None:
            return "--"

        try:
            return f"{float(value):.2f}%"

        except (TypeError, ValueError):
            return str(value)


    @staticmethod
    def _format_sharpe(value):
        
        if value is None:
            return "--"

        try:
            return f"{float(value):.2f}"

        except (TypeError, ValueError):
            return str(value)


    @staticmethod
    def _format_r(value):

        if value is None:
            return "--"

        try:
            return f"{float(value):.3f}R"

        except (TypeError, ValueError):
            return str(value)


    @staticmethod
    def _format_change(value):

        if value is None:
            return "--"

        try:
            number = float(value)

            if number == 0:
                return "0%"

            return f"+{number:.0f}%"

        except (TypeError, ValueError):
            return str(value)

# ==========================================================
# EINFACHE EINBINDUNG
# ==========================================================

def create_kpi_view(
    parent,
    analyse_callback=None
):
    """
    Erstellt die zentrale KPIView.

    Wird von app.py verwendet:

        kpi_view = create_kpi_view(
            content,
            analyse_callback=run_analysis
        )

    Danach können Ergebnisse mit

        kpi_view.update(results)

    an die KPI-Seite übergeben werden.
    """

    return KPIView(
        parent,
        analyse_callback=analyse_callback
    )
# ==========================================================
# STANDALONE TEST
# ==========================================================

if __name__ == "__main__":

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()

    root.title("Trading Simulator – KPIs")

    root.geometry("1500x950")

    root.minsize(
        1100,
        700
    )

    # ------------------------------------------------------
    # TEST-CONTAINER
    # ------------------------------------------------------

    content = ctk.CTkFrame(
        root,
        fg_color="transparent"
    )

    content.pack(
        fill="both",
        expand=True
    )

    # ------------------------------------------------------
    # KPI-VIEW ERSTELLEN
    # ------------------------------------------------------

    kpi_view = create_kpi_view(
        content
    )

    # ------------------------------------------------------
    # FENSTER STARTEN
    # ------------------------------------------------------

    root.mainloop()