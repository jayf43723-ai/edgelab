import customtkinter as ctk
print("CTK VERSION:", ctk.__version__)
print("CUSTOMTKINTER GELADEN")
import engine_v2 as engine
print("ENGINE:", engine.__file__)
import tkinter as tk
from tkinter import filedialog
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg 
from tkinter import ttk
from kpi import KPIView
from kpi import create_kpi_view, add_table_row, create_table_header, clear_children
import kpi
from data_model import load_trades, trades_to_legacy_dataframe
from fund_stats import classify_trades, calculate_fund_statistics, FUND_CATEGORIES
from rechenkern import compute_dashboard_results, compute_teilprofit_results, compute_weiterlauf_ci_results
from rechenkern import compute_fib_statistiken_results, compute_fund_statistiken_results
from rechenkern import ErsetzungsEinstellungen, compute_kpi_robustheit_results
from kpi import BG, PANEL, HEADER, TEXT_MUTED, RADIUS
print("KPI.PY GELADEN:", kpi.__file__)
print("KPI FUNKTIONEN:", dir(kpi))
print("!!!!!!!! DIESE ENGINE_V2 WIRD GELADEN !!!!!!!!")


############################################################
# PROJECT SETTINGS
############################################################

APP_NAME = "EdgeLab"

WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 850

DEFAULT_CAPITAL = 10000

DEFAULT_RISK = 1.0

DEFAULT_MODE = "Fest"

CHART_DPI = 100

CHART_HEIGHT = 4

CHART_WIDTH = 10
# ==========================================================
# SETTINGS
# ==========================================================

ctk.set_appearance_mode("Dark")
ctk.set_widget_scaling(1)
ctk.set_window_scaling(1)
ctk.set_default_color_theme("blue")

############################################################
# APP SETTINGS
############################################################

app_settings = {

    # Berechnung
    "mode": "Fest",
    "start_capital": 10000,
    "risk": 1.0,
    "verlustniveau": 10.0,

    # Anzeige
    "show_grid": True,
    "show_drawdown": True,
    "show_trade_numbers": True,

    # Chart
    "line_width": 2,
    "dpi": 100,

    # Tabelle
    "max_rows": 1000,

}

############################################################
# SAVE SETTINGS
############################################################
def save_settings():

    print(">>> SAVE BUTTON GEDRÜCKT <<<")

    app_settings["mode"] = mode_box.get()

    app_settings["risk"] = float(risk_entry.get())

    app_settings["verlustniveau"] = float(verlust_entry.get())


    print("GESPEICHERT:")
    print(app_settings)
# ==========================================================
# DATA
# ==========================================================

loaded_data = None
loaded_trades = None
current_file = "Keine Datei geladen"
calculation_mode = "Dynamisch"

fib_side_widgets = {}
fund_widgets = {}
# ==========================================================
# USER SETTINGS
# ==========================================================

analysis_settings = {

    "mode": "Fest",

    "capital": 100,

    "risk": 1.0,

    "verlustniveau": 10.0,

}   
############################################################
# ANALYSE ENGINE
############################################################

def analyze_data(data, mode="Fest"):

    if data is None:
        return {}

    print("AKTUELLER MODE:", calculation_mode)

    results = engine.statistik_dataframe(
        data,
        mode,
        mode = calculation_mode
    )

    return results


def filter_trades_by_risk(trades, risk_filter):
    """
    Filter trades by risk value.

    risk_filter: "1", "0,5", or None/""/ins for all trades
    """
    if not trades or risk_filter in (None, "", "ins"):
        return trades

    filtered = []
    for trade in trades:
        if trade.risk == risk_filter:
            filtered.append(trade)
    return filtered


def compute_group_stats(fund_stats, categories):
    """
    Aggregate stats for a group of categories.
    """
    total_trades = 0
    total_wins = 0
    total_avg_year = 0.0

    for category in categories:
        data = fund_stats.get(category, {"wr": 0.0, "trades": 0, "avg_trades_per_year": 0.0})
        total_trades += data["trades"]
        total_wins += data["trades"] * data["wr"] / 100.0
        total_avg_year += data["avg_trades_per_year"]

    wr = (total_wins / total_trades * 100) if total_trades > 0 else 0.0

    return {
        "wr": wr,
        "trades": total_trades,
        "avg_trades_per_year": total_avg_year,
    }


def compute_years_from_trades(trades):
    """
    Compute the number of years spanned by the trade list.
    """
    if not trades:
        return 0.0

    from datetime import datetime

    dates = []
    for trade in trades:
        d = getattr(trade, 'date', None)
        if not d:
            continue
        for fmt in ('%d.%m.%y', '%d.%m.%Y'):
            try:
                dates.append(datetime.strptime(d, fmt))
                break
            except Exception:
                pass

    if len(dates) < 2:
        return 0.0

    min_d = min(dates)
    max_d = max(dates)
    delta = (max_d - min_d).total_seconds() / 3600 / 24 / 365.25
    return max(delta, 0.01)


############################################################
# RISK OF RUIN
############################################################

def calculate_ror(winrate, avg_win, avg_loss):

    if avg_loss == 0:
        return 0

    p = winrate / 100
    q = 1 - p

    rr = abs(avg_win / avg_loss)

    edge = p * rr - q

    if edge <= 0:
        return 100

    ror = ((q / (p * rr)) ** 10) * 100

    return min(max(ror, 0), 100)




# ==========================================================
# SETTINGS UPDATE
# ==========================================================

def update_settings():

    print(">>> SAVE BUTTON GEDRÜCKT <<<")

    app_settings["mode"] = mode_box.get()

    app_settings["start_capital"] = 10000


    try:
        app_settings["risk"] = float(
            risk_entry.get()
        )
    except:
        app_settings["risk"] = 1.0


    try:
        app_settings["verlustniveau"] = float(
            verlust_entry.get()
        )
    except:
        app_settings["verlustniveau"] = 10.0


    print("GESPEICHERT:")
    print(app_settings)


    status_text.configure(
        text="Status: Einstellungen gespeichert ✓"
    )

def open_csv():

    global loaded_data
    global loaded_trades
    global current_filepath

    filepath = filedialog.askopenfilename(
        filetypes=[
            ("CSV Files","*.csv")
        ]
    )
    global current_file

    current_file = filepath.split("\\")[-1]
    current_filepath = filepath


    file_label.configure(
        text=f"Datei: {current_file}"
    )

    if filepath:

        loaded_data = pd.read_csv(
            filepath,
            encoding="latin1",
            sep=None,
            engine="python",
            header=None
        )


        # ==========================================================
        # CSV BEREINIGUNG
        # ==========================================================

        import re

        loaded_data[0] = (
            loaded_data[0]
            .astype(str)
            .apply(
                lambda x: re.sub(
                    r"[^0-9,\-]",
                    "",
                    x
                )
            )
            .str.replace(",",".", regex=False)
)


        loaded_data[0] = pd.to_numeric(
            loaded_data[0],
            errors="coerce"
        )


        loaded_data[1] = (
            loaded_data[1]
            .astype(str)
            .str.replace(",",".",regex=False)
        )


        loaded_data[1] = pd.to_numeric(
            loaded_data[1],
            errors="coerce"
        )


        # ==========================================================
        # RICHTIGE TRADE-OBJEKTE LADEN
        # ==========================================================

        try:

            loaded_trades = load_trades(
                filepath
            )

            print("========== TRADES GELADEN ==========")
            print("ANZAHL:", len(loaded_trades))
            print("ERSTER:", loaded_trades[0] if loaded_trades else None)
            print("=====================================")

        except Exception as e:

            print("TRADE-LADEFEHLER:", e)

            loaded_trades = None



############################################################
# START ANALYSE
############################################################

def run_analysis():
    print("ANALYSE GESTARTET")

    if loaded_data is None:
        status_text.configure(
            text="Keine CSV geladen"
        )
        return

    print("========== RUN_ANALYSIS START ==========")
    print("MODE:", mode_box.get())
    print("START CAPITAL:", app_settings.get("start_capital"))
    print("RISK:", app_settings.get("risk"))
    print("========================================")

    try:
        mode = mode_box.get()

        app_settings["risk"] = float(risk_entry.get())

        print("AKTUELLER MODE:", mode)
        print("APP SEND RISK:", app_settings["risk"])
        print("SEND SETTINGS:", app_settings)

        # ==========================================================
        # RECHENKERN (FULL DATASET FOR SUMMARY)
        # Ersetzt engine.statistik_dataframe() fuer das Dashboard.
        # KEIN kpi_settings mehr - Dashboard nutzt ausschliesslich die
        # normalen Trades, keine KPI-Ersetzung (Spezifikation Abschnitt
        # B Punkt 6 und Abschnitt E). Der Rechenkern liest die CSV
        # selbst ueber current_filepath ein.
        # ==========================================================
        results = compute_dashboard_results(
            current_filepath,
            mode,
            risk_percent=app_settings["risk"],
            verlustniveau_percent=app_settings["verlustniveau"],
        )

        print("ERGEBNISSE:")
        print(results.keys())

        # ==========================================================
        # SUMMARY
        # ==========================================================

        try:
            update_summary(results)
            print("SUMMARY UPDATE OK")
        except Exception as e:
            print("SUMMARY UPDATE FEHLER:", e)

        # ==========================================================
        # FIB SIDES
        # Ersetzt engine.statistik_dataframe() je Panel. Der "Auswahl"-
        # Dropdown filtert nach dem trade-eigenen Risiko (Spalte 2),
        # nicht dem globalen Risiko-Setting - siehe Spezifikation
        # Abschnitt I.
        # ==========================================================

        left_selection = fib_side_widgets["left"]["dropdown"].get()
        right_selection = fib_side_widgets["right"]["dropdown"].get()

        def get_risk_filter(selection):
            if selection == "1 %":
                return 1.0
            if selection == "0,5 %":
                return 0.5
            return None

        left_risk = get_risk_filter(left_selection)
        right_risk = get_risk_filter(right_selection)

        side_results = {
            "left": compute_fib_statistiken_results(current_filepath, risk_filter=left_risk),
            "right": compute_fib_statistiken_results(current_filepath, risk_filter=right_risk),
        }

        try:
            refresh_weiterlauf_ci(current_filepath)
        except Exception as e:
            print("WEITERLAUF CI UPDATE FEHLER:", e)

        for side in ["left", "right"]:

            try:
                print(f"Rufe update_fib_side auf für {side}")
                print(f"  Widgets vorhanden: {'ja' if fib_side_widgets.get(side) else 'nein'}")
                if fib_side_widgets.get(side):
                    print(f"  Tables: fib_gesetzt={fib_side_widgets[side]['fib_gesetzt_table'].winfo_exists()}, gesetzt={fib_side_widgets[side]['gesetzt_table'].winfo_exists()}")
                update_fib_side(side, side_results[side])
                print(f"FIB {side.upper()} UPDATE OK")
            except Exception as e:
                print(f"FIB {side.upper()} UPDATE FEHLER:", e)

            try:
                side_kpi = fib_side_widgets[side]["kpi_labels"]
                side_res = side_results[side]

                total_trades = (
                    side_res.get("winner", 0)
                    + side_res.get("loser", 0)
                    + side_res.get("be", 0)
                )

                side_kpi["Trades"].configure(
                    text=str(total_trades)
                )

                side_kpi["Wins"].configure(
                    text=str(side_res.get("winner", 0))
                )

                side_kpi["Winrate"].configure(
                    text=f"{side_res.get('winrate', 0) * 100:.1f}%"
                )

                print(f"FIB {side.upper()} KPI UPDATE OK")

            except Exception as e:
                print(f"FIB {side.upper()} KPI UPDATE FEHLER:", e)

        # ==========================================================
        # FUND STATISTIKEN
        # ==========================================================

        # ==========================================================
        # FUND STATISTIKEN
        # Ersetzt calculate_fund_statistics()/compute_group_stats()/
        # compute_years_from_trades() - jetzt eine einzige autoritative
        # Berechnung im Rechenkern (Spezifikation Abschnitt I), inkl.
        # der zwei neuen Tabellen (Fib-Weiterlauf, Fib-Verteilung).
        # ==========================================================

        try:
            fund_result = compute_fund_statistiken_results(current_filepath)

            for category in FUND_CATEGORIES:
                data = fund_result.get(category, {"wr": 0.0, "trades": 0, "avg_trades_per_year": 0.0})
                if category in fund_widgets.get("wr", {}):
                    fund_widgets["wr"][category].configure(
                        text=f"{data['wr']:.1f}%"
                    )
                if category in fund_widgets.get("trades", {}):
                    fund_widgets["trades"][category].configure(
                        text=f"{data['trades']:.0f}"
                    )
                if category in fund_widgets.get("avg_trades_per_year", {}):
                    fund_widgets["avg_trades_per_year"][category].configure(
                        text=f"{data['avg_trades_per_year']:.1f}"
                    )

            for group_name in ("Fund 0,5", "Orange + Lila", "Blau + Weiß"):
                group_data = fund_result.get(group_name, {"wr": 0.0, "trades": 0, "avg_trades_per_year": 0.0})
                widgets = fund_group_widgets.get(group_name, {})
                if not widgets:
                    continue
                widgets["wr"].configure(text=f"{group_data['wr']:.1f}%")
                widgets["trades"].configure(text=f"{group_data['trades']:.0f}")
                widgets["avg_trades_per_year"].configure(text=f"{group_data['avg_trades_per_year']:.1f}")

            for kategorie in FUND_CATEGORIES + ["Alle"]:
                werte = fund_result[kategorie]
                for key in ("n_fib1", "n_fib2", "n1", "n2", "n3"):
                    label = fund_weiterlauf_widgets.get(kategorie, {}).get(key) \
                        or fund_n123_widgets.get(kategorie, {}).get(key)
                    if label:
                        label.configure(text=str(werte[key]))
                for key in ("fib1_2", "fib1_3", "fib2_3"):
                    wert = werte[key]
                    text = f"{wert*100:.1f}%" if wert is not None else "-"
                    fund_weiterlauf_widgets[kategorie][key].configure(text=text)

            print("FUND STATS UPDATE OK")

        except Exception as e:
            print("FUND STATS UPDATE FEHLER:", e)

        # ==========================================================
        # CHART
        # ==========================================================

        try:
            update_chart(results)
            print("CHART UPDATE OK")
        except Exception as e:
            print("CHART UPDATE FEHLER:", e)

        # ==========================================================
        # TRADE TABELLE
        # ==========================================================

        try:
            update_table(results)
            print("TRADE TABELLE UPDATE OK")
        except Exception as e:
            print("TRADE TABELLE UPDATE FEHLER:", e)

        # ==========================================================
        # KPI VIEW
        # ==========================================================

        try:
            if kpi_view is not None:
                print("KPI VIEW: eigener Berechnen-Button, kein Auto-Refresh mehr")
            else:
                print("KPI VIEW IST NONE - ÜBERSPRUNGEN")
        except Exception as e:
            print("KPI VIEW UPDATE FEHLER:", e)

        # ==========================================================
        # AKTUELLE SEITE BEIBEHALTEN
        # ==========================================================

        try:
            show_page(current_page)
            print("SEITE BEIBEHALTEN:", current_page)
        except Exception as e:
            print("SEITE WECHSEL FEHLER:", e)

        # ==========================================================
        # STATUS
        # ==========================================================

        try:
            status_text.configure(
                text="Analyse erfolgreich durchgeführt"
            )
        except Exception:
            pass

        print("==================================================")
        print("ANALYSE FERTIG")
        print("==================================================")

    except Exception as e:
        import traceback

        print("!!! ANALYSE FEHLER:", e)
        traceback.print_exc()

        try:
            status_text.configure(
                text=f"Fehler bei der Analyse: {e}"
            )
        except Exception:
            pass

# ==========================================================
# KPI CARD
# ==========================================================

def create_kpi(parent, title, value):

    frame = ctk.CTkFrame(
        parent,
        corner_radius=15,
        height=110
    )

    frame.pack_propagate(False)

    ctk.CTkLabel(
        frame,
        text=title,
        font=("Segoe UI", 12)
    ).pack(
        anchor="w",
        padx=15,
        pady=(12,10)
    )

    ctk.CTkLabel(
        frame,
        text=value,
        font=("Segoe UI", 24, "bold")
    ).pack(
        anchor="w",
        padx=15,
        pady=(0,12)
    )

    return frame



# ==========================================================
# APP
# ==========================================================
print("SIDEBAR FERTIG")
print("CONTENT FERTIG")
print("DASHBOARD FERTIG")
print("BUTTONS FERTIG")
app = ctk.CTk()
print("FENSTER ERSTELLT")

app.title(APP_NAME)
app.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")

# ==========================================================
# PAGE SWITCHING
# ==========================================================

def show_page(page):

    global current_page

    if page == current_page:
        return

    hide_all_pages()

    if page == "dashboard":
        dashboard.pack(
            fill="both",
            expand=True
        )

    elif page == "poisson":
        poisson_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "teilprofite":
        teilprofite_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "kpi":
        kpi_view.page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "definitions":
        definitions_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "fib_stats":
        fib_stats_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "fund_stats":
        fund_stats_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )


    elif page == "montecarlo":
        monte_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    elif page == "settings":
        settings_page.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    current_page = page

def hide_all_pages():

    pages = [
        dashboard,
        poisson_page,
        teilprofite_page,
        kpi_view.page,
        fib_stats_page,
        fund_stats_page,
        monte_page,
        definitions_page,
        robustness_page
    ]

    for page in pages:
        try:
            page.pack_forget()
        except:
            pass

############################################################
# UPDATE ROBUSTNESS
############################################################

def update_robustness(results):

    if "monte_carlo" in results:

        mc = results["monte_carlo"]

        monte_label.configure(
            text=f"""
Monte Carlo

Median:
{mc['median']*100:.2f} %

Min:
{mc['min']*100:.2f} %

Max:
{mc['max']*100:.2f} %
"""
        )


    if "kpi_tabelle" in results:

        robustness_label.configure(
            text=f"KPI Stufen berechnet: {len(results['kpi_tabelle'])}"
        )

current_page = "dashboard"


def show_dashboard():

    global current_page

    hide_all_pages()

    dashboard.pack(
        fill="both",
        expand=True
    )

    current_page = "dashboard"



def show_fib_stats():

    global current_page

    hide_all_pages()

    fib_stats_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "fib_stats"



def show_montecarlo():

    global current_page

    hide_all_pages()

    monte_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "montecarlo"



def show_definitions():

    global current_page

    hide_all_pages()

    definitions_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "definitions"



def show_robustness():

    global current_page

    hide_all_pages()

    robustness_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "robustness"



def show_settings():

    global current_page

    hide_all_pages()

    settings_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "settings"
# ==========================================================
# SIDEBAR
# ==========================================================

sidebar = ctk.CTkFrame(
    app,
    width=240,
    corner_radius=15
)

sidebar.pack(
    side="left",
    fill="y",
    padx=10,
    pady=10
)

# Titel

ctk.CTkLabel(
    sidebar,
    text="EdgeLab",
    font=("Segoe UI", 28, "bold")
).pack(
    pady=(25,10)
)


ctk.CTkLabel(
    sidebar,
    text="Trading Analytics",
    font=("Segoe UI", 13)
).pack(
    pady=(0,30)
)


buttons = {}

menu = [
    ("dashboard", "Dashboard"),
    ("poisson", "Poisson"),
    ("teilprofite", "Teilprofite"),
    ("kpi", "KPI"),
    ("montecarlo", "Monte Carlo"),
    ("fib_stats", "Fib Statistiken"),
    ("fund_stats", "Fund Statistiken"),
    ("definitions", "Definitionen")
]


for key, text in menu:

    btn = ctk.CTkButton(

        sidebar,

        text=text,
        command=lambda p=key: show_page(p),

        height=42,
        corner_radius=4,

        anchor="w",

        fg_color="transparent",
        hover_color="#2B2B2B",

        border_width=1,
        border_color="#4A4A4A",

        text_color="#D8D8D8",

        font=("Segoe UI",15)

    )

    btn.pack(
        fill="x",
        padx=10,
        pady=7
    )

    buttons[key] = btn






# Abstand unten

sidebar_spacer = ctk.CTkLabel(
    sidebar,
    text=""
)

sidebar_spacer.pack(
    expand=True
)

settings_btn = ctk.CTkButton(
    sidebar,
    text="Einstellungen",
    command=lambda: print("Settings kommt")
)

settings_btn.pack(
    fill="x",
    padx=10,
    pady=(0,12)
)

buttons["settings"] = settings_btn

# Version unten

ctk.CTkLabel(
    sidebar,
    text="v1.0  •  Robustness Engine",
    font=("Segoe UI",10)
).pack(
    pady=15
)



# ==========================================================
# MAIN AREA
# ==========================================================

content = ctk.CTkFrame(
    app,
    corner_radius=15
)

content.pack(
    side="left",
    fill="both",
    expand=True,
    padx=10,
    pady=10
)

# ==========================================================
# HEADER
# ==========================================================

header = ctk.CTkFrame(
    content,
    height=70
)

header.pack(
    fill="x"
)

ctk.CTkLabel(
    header,
    text="Trading Analytics",
    font=("Segoe UI", 28, "bold")
).pack(
    side="left",
    padx=20,
    pady=10
)

file_label = ctk.CTkLabel(
    header,
    text="Keine Datei geladen"
)

file_label.pack(
    side="left",
    padx=20
)

open_button = ctk.CTkButton(
    header,
    text="CSV öffnen",
    command=open_csv
)

open_button.pack(
    side="right",
    padx=10
)

start_button = ctk.CTkButton(
    header,
    text="Analyse starten",
    command=run_analysis
)

start_button.pack(
    side="right",
    padx=10
)

# ==========================================================
# DASHBOARD CONTAINER
# ==========================================================

dashboard = ctk.CTkScrollableFrame(content)


# ==========================================================
# TEILPROFITE PAGE
# ==========================================================

teilprofite_page = ctk.CTkScrollableFrame(
    content,
    fg_color="#1e1e1e"
)


ctk.CTkLabel(
    teilprofite_page,
    text="TEILPROFITE",
    font=("Segoe UI", 28, "bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20, 10)
)


teilprofite_settings_bar = ctk.CTkFrame(
    teilprofite_page,
    height=90
)

teilprofite_settings_bar.pack(
    fill="x",
    padx=10,
    pady=5
)

ctk.CTkLabel(
    teilprofite_settings_bar,
    text="Berechnung:"
).pack(
    side="left",
    padx=10
)

teilprofite_mode_box = ctk.CTkComboBox(
    teilprofite_settings_bar,
    values=["Fest", "Dynamisch"],
    width=120
)
teilprofite_mode_box.set("Fest")
teilprofite_mode_box.pack(
    side="left",
    padx=10
)

ctk.CTkLabel(
    teilprofite_settings_bar,
    text="Risiko %:"
).pack(
    side="left",
    padx=10
)

teilprofite_risk_entry = ctk.CTkEntry(
    teilprofite_settings_bar,
    width=80
)
teilprofite_risk_entry.insert(0, "1.0")
teilprofite_risk_entry.pack(
    side="left",
    padx=10
)

ctk.CTkLabel(
    teilprofite_settings_bar,
    text="Verlustniveau (RoR):"
).pack(
    side="left",
    padx=10
)

teilprofite_verlust_entry = ctk.CTkEntry(
    teilprofite_settings_bar,
    width=70
)
teilprofite_verlust_entry.insert(0, "10.0")
teilprofite_verlust_entry.pack(
    side="left",
    padx=10
)

teilprofite_save_btn = ctk.CTkButton(
    teilprofite_settings_bar,
    text="Speichern",
    command=lambda: save_teilprofite_settings()
)
teilprofite_save_btn.pack(
    side="left",
    padx=15
)

teilprofite_status = ctk.CTkLabel(
    teilprofite_settings_bar,
    text="Bereit"
)
teilprofite_status.pack(
    side="left",
    padx=20
)


sweep_frame = ctk.CTkFrame(
    teilprofite_page,
    fg_color="transparent"
)
sweep_frame.pack(
    fill="x",
    padx=10,
    pady=(5, 10)
)

teilprofite_sweep_btn = ctk.CTkButton(
    sweep_frame,
    text="Parameter Sweep starten",
    command=lambda: run_teilprofite_sweep()
)
teilprofite_sweep_btn.pack(
    side="left",
    padx=(0, 10)
)

teilprofite_sweep_status = ctk.CTkLabel(
    sweep_frame,
    text="Bereit",
    font=("Segoe UI", 12)
)
teilprofite_sweep_status.pack(
    side="left",
    padx=(10, 0)
)


fib_boxes_frame = ctk.CTkFrame(
    teilprofite_page,
    fg_color="transparent"
)
fib_boxes_frame.pack(
    fill="x",
    padx=10,
    pady=(0, 5)
)


fib1_box = ctk.CTkFrame(
    fib_boxes_frame,
    fg_color="#252525",
    corner_radius=12
)
fib1_box.pack(
    side="left",
    fill="both",
    expand=True,
    padx=(0, 5)
)

ctk.CTkLabel(
    fib1_box,
    text="Fib 1",
    font=("Segoe UI", 16, "bold"),
    text_color="#3B82F6"
).pack(
    anchor="w",
    padx=14,
    pady=(14, 8)
)

fib1_inputs = ctk.CTkFrame(
    fib1_box,
    fg_color="transparent"
)
fib1_inputs.pack(
    fill="x",
    padx=14,
    pady=(0, 14)
)

ctk.CTkLabel(
    fib1_inputs,
    text="Prozent %:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib1_pct_entry = ctk.CTkEntry(
    fib1_inputs,
    width=60
)
fib1_pct_entry.insert(0, "0")
fib1_pct_entry.pack(
    side="left",
    padx=(0, 15)
)

ctk.CTkLabel(
    fib1_inputs,
    text="R-Level:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib1_level_entry = ctk.CTkEntry(
    fib1_inputs,
    width=60
)
fib1_level_entry.insert(0, "1.6")
fib1_level_entry.pack(
    side="left",
    padx=(0, 15)
)

ctk.CTkLabel(
    fib1_inputs,
    text="Häufigkeit:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib1_freq_var = ctk.StringVar(value="1x")
fib1_freq_seg = ctk.CTkSegmentedButton(
    fib1_inputs,
    values=["1x", "2x", "3x"],
    variable=fib1_freq_var,
    dynamic_resizing=False,
    corner_radius=6,
    width=120
)
fib1_freq_seg.set("1x")
fib1_freq_seg.pack(
    side="left",
    padx=(0, 10)
)


fib2_box = ctk.CTkFrame(
    fib_boxes_frame,
    fg_color="#252525",
    corner_radius=12
)
fib2_box.pack(
    side="left",
    fill="both",
    expand=True,
    padx=5
)

ctk.CTkLabel(
    fib2_box,
    text="Fib 2",
    font=("Segoe UI", 16, "bold"),
    text_color="#3B82F6"
).pack(
    anchor="w",
    padx=14,
    pady=(14, 8)
)

fib2_inputs = ctk.CTkFrame(
    fib2_box,
    fg_color="transparent"
)
fib2_inputs.pack(
    fill="x",
    padx=14,
    pady=(0, 14)
)

ctk.CTkLabel(
    fib2_inputs,
    text="Prozent %:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib2_pct_entry = ctk.CTkEntry(
    fib2_inputs,
    width=60
)
fib2_pct_entry.insert(0, "0")
fib2_pct_entry.pack(
    side="left",
    padx=(0, 15)
)

ctk.CTkLabel(
    fib2_inputs,
    text="R-Level:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib2_level_entry = ctk.CTkEntry(
    fib2_inputs,
    width=60
)
fib2_level_entry.insert(0, "2.6")
fib2_level_entry.pack(
    side="left",
    padx=(0, 15)
)

ctk.CTkLabel(
    fib2_inputs,
    text="Häufigkeit:",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

fib2_freq_var = ctk.StringVar(value="1x")
fib2_freq_seg = ctk.CTkSegmentedButton(
    fib2_inputs,
    values=["1x", "2x", "3x"],
    variable=fib2_freq_var,
    dynamic_resizing=False,
    corner_radius=6,
    width=120
)
fib2_freq_seg.set("1x")
fib2_freq_seg.pack(
    side="left",
    padx=(0, 10)
)


# ==========================================================
# "KPI Teilprofite" (2,1/3,1/3,2 + Häufigkeit) entfernt - gehörte zur
# KPI-Ersetzung, die ersatzlos gestrichen wurde (Spezifikation
# Abschnitt E). Siehe Chat.
# ==========================================================

run_frame = ctk.CTkFrame(
    teilprofite_page,
    fg_color="transparent"
)
run_frame.pack(
    fill="x",
    padx=10,
    pady=(0, 10)
)

teilprofite_run_btn = ctk.CTkButton(
    run_frame,
    text="Teilprofite berechnen",
    command=lambda: run_teilprofite()
)
teilprofite_run_btn.pack(
    side="left",
    padx=(0, 10)
)

teilprofite_status = ctk.CTkLabel(
    run_frame,
    text="Bereit",
    font=("Segoe UI", 12)
)
teilprofite_status.pack(
    side="left",
    padx=(10, 0)
)


teilprofite_results_frame = ctk.CTkFrame(
    teilprofite_page,
    fg_color="#252525",
    corner_radius=12
)
teilprofite_results_frame.pack(
    fill="x",
    padx=10,
    pady=(0, 10)
)

ctk.CTkLabel(
    teilprofite_results_frame,
    text="Ergebnisse",
    font=("Segoe UI", 16, "bold"),
    text_color="#3B82F6"
).pack(
    anchor="w",
    padx=14,
    pady=(14, 8)
)

teilprofite_kpi_frame = ctk.CTkFrame(
    teilprofite_results_frame,
    fg_color="transparent"
)
teilprofite_kpi_frame.pack(
    fill="x",
    padx=14,
    pady=(0, 14)
)

teilprofite_kpi_labels = {}

kpi_row1_items = [
    "Winrate",
    "Trades",
    "Gewinner",
    "Verlierer",
    "BE",
    "Ø Gewinn"
]

kpi_row1 = ctk.CTkFrame(
    teilprofite_kpi_frame,
    fg_color="transparent"
)
kpi_row1.pack(
    fill="x",
    pady=6,
    padx=5
)

for text in kpi_row1_items:
    box = ctk.CTkFrame(
        kpi_row1,
        height=105,
        corner_radius=12,
        fg_color="#2A2A2A"
    )
    box.pack(
        side="left",
        expand=True,
        fill="both",
        padx=5
    )
    box.pack_propagate(False)

    ctk.CTkLabel(
        box,
        text=text,
        font=("Segoe UI", 13)
    ).pack(
        pady=(15, 2)
    )

    value = ctk.CTkLabel(
        box,
        text="--",
        font=("Segoe UI", 26, "bold")
    )
    value.pack(
        pady=(5, 10)
    )

    teilprofite_kpi_labels[text] = value

kpi_row2_items = [
    "EV",
    "Max DD",
    "Avg DD",
    "Risk of Ruin",
    "Profit Factor",
    "Sharpe"
]

kpi_row2 = ctk.CTkFrame(
    teilprofite_kpi_frame,
    fg_color="transparent"
)
kpi_row2.pack(
    fill="x",
    pady=6,
    padx=5
)

for text in kpi_row2_items:
    box = ctk.CTkFrame(
        kpi_row2,
        height=105,
        corner_radius=12,
        fg_color="#2A2A2A"
    )
    box.pack(
        side="left",
        expand=True,
        fill="both",
        padx=5
    )
    box.pack_propagate(False)

    ctk.CTkLabel(
        box,
        text=text,
        font=("Segoe UI", 13)
    ).pack(
        pady=(15, 2)
    )

    value = ctk.CTkLabel(
        box,
        text="--",
        font=("Segoe UI", 26, "bold")
    )
    value.pack(
        pady=(5, 10)
    )

    teilprofite_kpi_labels[text] = value


teilprofite_chart_frame = ctk.CTkFrame(
    teilprofite_results_frame,
    fg_color="#2A2A2A",
    corner_radius=10,
    height=500
)
teilprofite_chart_frame.pack(
    fill="both",
    expand=True,
    padx=14,
    pady=(0, 14)
)

teilprofite_chart_placeholder = ctk.CTkLabel(
    teilprofite_chart_frame,
    text="Drücke 'Teilprofite berechnen' um die Equity Curve zu sehen",
    font=("Segoe UI", 14),
    text_color="#BDBDBD"
)
teilprofite_chart_placeholder.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=60
)


def save_teilprofite_settings():
    app_settings["mode"] = teilprofite_mode_box.get()
    try:
        app_settings["risk"] = float(teilprofite_risk_entry.get())
    except (ValueError, TypeError):
        app_settings["risk"] = 1.0
    try:
        app_settings["verlustniveau"] = float(teilprofite_verlust_entry.get())
    except (ValueError, TypeError):
        app_settings["verlustniveau"] = 10.0
    teilprofite_status.configure(
        text="Einstellungen gespeichert"
    )


def run_teilprofite():
    global teilprofite_canvas

    import time
    start_time = time.time()
    print("========== TEILPROFITE START ==========")

    if loaded_data is None:
        teilprofite_status.configure(
            text="Keine CSV geladen"
        )
        return

    try:
        fib1_pct = float(fib1_pct_entry.get())
    except (ValueError, TypeError):
        fib1_pct = 50.0

    try:
        fib2_pct = float(fib2_pct_entry.get())
    except (ValueError, TypeError):
        fib2_pct = 50.0

    if abs(fib1_pct + fib2_pct - 100.0) > 0.01:
        if fib1_pct + fib2_pct > 100.01:
            teilprofite_status.configure(
                text="Fehler: Fib1% + Fib2% darf 100% nicht überschreiten"
            )
            return

    try:
        fib1_level = float(fib1_level_entry.get())
    except (ValueError, TypeError):
        fib1_level = 1.5

    try:
        fib2_level = float(fib2_level_entry.get())
    except (ValueError, TypeError):
        fib2_level = 2.6

    fib1_freq_map = {"1x": 1, "2x": 2, "3x": 3}
    fib1_freq = fib1_freq_map.get(fib1_freq_var.get(), 1)
    fib2_freq = fib1_freq_map.get(fib2_freq_var.get(), 1)

    teilprofite_status.configure(
        text="Berechne Teilprofite..."
    )
    teilprofite_status.update()

    try:
        # ==========================================================
        # RECHENKERN: Original-Trades -> Teilprofit-Transformation ->
        # DIESELBE KPI-Logik wie im Dashboard (Spezifikation Teil 4,
        # Abschnitt E). KEINE KPI-Ersetzung mehr (ersatzlos gestrichen,
        # siehe Abschnitt E) - der alte kpi_settings/wende_gewinn_r_an-
        # Umweg entfaellt komplett.
        # ==========================================================
        kpi_data = compute_teilprofit_results(
            current_filepath,
            mode_box.get(),
            risk_percent=app_settings["risk"],
            verlustniveau_percent=app_settings["verlustniveau"],
            fib1_r_level=fib1_level,
            fib1_percent=fib1_pct,
            fib1_haeufigkeit=fib1_freq,
            fib2_r_level=fib2_level,
            fib2_percent=fib2_pct,
            fib2_haeufigkeit=fib2_freq,
        )

        for key, label in teilprofite_kpi_labels.items():
            if key == "Trades":
                label.configure(text=str(kpi_data.get("trades", 0)))
            elif key == "Gewinner":
                label.configure(text=str(kpi_data.get("wins", 0)))
            elif key == "Verlierer":
                label.configure(text=str(kpi_data.get("losses", 0)))
            elif key == "Winrate":
                label.configure(text=f"{kpi_data.get('winrate', 0)*100:.1f}%")
            elif key == "EV":
                label.configure(text=f"{kpi_data.get('ev', 0)*100:.2f}%")
            elif key == "Ø Gewinn":
                label.configure(text=f"{kpi_data.get('avg_win', 0):.2f}%")
            elif key == "BE":
                label.configure(text=str(kpi_data.get("be", 0)))
            elif key == "Max DD":
                label.configure(text=f"{kpi_data.get('drawdown', 0)*100:.2f}%")
            elif key == "Avg DD":
                label.configure(text=f"{kpi_data.get('avg_drawdown', 0)*100:.2f}%")
            elif key == "Risk of Ruin":
                label.configure(text=f"{kpi_data.get('risk_of_ruin', 0)*100:.2f}%")
            elif key == "Profit Factor":
                pf = kpi_data.get("profit_factor", 0)
                label.configure(text="inf" if pf == float("inf") else f"{pf:.2f}")
            elif key == "Sharpe":
                label.configure(text=f"{kpi_data.get('sharpe', 0):.2f}")

        # ==========================================================
        # EQUITY-KURVE FUER DEN CHART
        # -> exakt dieselben Werte (equity_curve/drawdown_curve), die
        #    engine.apply_partial_profits() oben bereits fuer die
        #    KPI-Kacheln berechnet hat (simuliere_equity(), risiko-
        #    und modusabhaengig, genau wie im Dashboard). Vorher gab
        #    es hier einen zweiten, abweichenden Rechenweg (eigene
        #    Equity-Schleife ohne Risiko/Modus) UND es wurde
        #    versehentlich der Skalar "equity" statt der Liste
        #    "equity_liste" geplottet.
        # ==========================================================
        equity_liste = kpi_data.get("equity_curve", [])
        drawdown_liste = kpi_data.get("drawdown_curve", [])

        for widget in teilprofite_chart_frame.winfo_children():
            widget.destroy()

        fig, ax1 = plt.subplots(
            figsize=(14, 6),
            dpi=100
        )

        ax2 = ax1.twinx()

        ax1.plot(
            equity_liste,
            linewidth=3,
            label="Equity"
        )

        if equity_liste:
            ax1.set_ylim(
                min(equity_liste) * 0.995,
                max(equity_liste) * 1.005
            )

        if len(drawdown_liste):
            drawdown_pct = [dd * 100 for dd in drawdown_liste]
            ax2.fill_between(
                range(len(drawdown_pct)),
                drawdown_pct,
                0,
                alpha=0.15
            )

            ax2.plot(
                drawdown_pct,
                linewidth=1.5,
                alpha=0.8,
                label="Drawdown"
            )

        ax1.set_title(
            "Equity Curve (Teilprofite)",
            fontsize=16,
            pad=15
        )

        ax1.set_xlabel("Trades")

        ax1.set_ylabel(
            "Kapital",
            fontsize=11
        )

        ax2.set_ylabel(
            "Drawdown %",
            fontsize=11
        )

        ax1.grid(
            True,
            alpha=0.2
        )

        ax1.legend(
            loc="upper left",
            bbox_to_anchor=(0, 1.02)
        )

        ax2.legend(
            loc="upper right",
            bbox_to_anchor=(1, 1.02)
        )

        fig.subplots_adjust(
            left=0.08,
            right=0.92,
            top=0.85,
            bottom=0.15
        )

        teilprofite_canvas = FigureCanvasTkAgg(
            fig,
            master=teilprofite_chart_frame
        )
        teilprofite_canvas.draw()
        canvas_widget = teilprofite_canvas.get_tk_widget()
        canvas_widget.configure(
            bg="#2A2A2A",
            highlightthickness=0
        )
        canvas_widget.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )
        plt.close(fig)

        teilprofite_status.configure(
            text=f"Berechnung abgeschlossen: {kpi_data.get('trades', 0)} Trades"
        )

    except Exception as e:
        teilprofite_status.configure(
            text=f"Fehler: {e}"
        )
        print("TEILPROFITE FEHLER:", e)
        import traceback
        traceback.print_exc()

    end_time = time.time()
    print(f"========== TEILPROFITE ENDE: {end_time - start_time:.2f}s ==========")


def run_teilprofite_sweep():
    if loaded_data is None:
        teilprofite_sweep_status.configure(
            text="Keine CSV geladen"
        )
        return

    teilprofite_sweep_status.configure(
        text="Sweep gestartet..."
    )
    teilprofite_sweep_status.update()

    try:
        best_result = None
        best_ev = -9999
        results_table = []

        sweep_configs = []
        for fib1_pct in [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]:
            for fib2_pct in [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]:
                if fib1_pct + fib2_pct <= 100:
                    sweep_configs.append((fib1_pct, fib2_pct))

        # ==========================================================
        # Einmal berechnen statt pro Sweep-Kombination neu (Fibs und
        # Basis-Renditen aendern sich nicht mit fib1_pct/fib2_pct) -
        # und dieselben KPI-Annahmen wie run_teilprofite()/Dashboard
        # anwenden, damit der Sweep dieselbe Basis optimiert, die auch
        # angezeigt wird.
        # ==========================================================
        fibs = engine.lade_fibs(loaded_data)
        base_renditen = engine.r_liste(loaded_data)

        sweep_kpi_settings = None
        if kpi_view is not None:
            sweep_kpi_settings = kpi_view.get_calculation_settings()
            base_renditen = engine.wende_gewinn_r_an(
                base_renditen,
                fibs,
                gewinn_1x=sweep_kpi_settings.get("gewinn_1x"),
                gewinn_2x=sweep_kpi_settings.get("gewinn_2x"),
                gewinn_33=sweep_kpi_settings.get("gewinn_33")
            )

        sweep_start_capital = app_settings.get("start_capital", 10000)
        sweep_mode = app_settings.get("mode", "Fest")
        try:
            sweep_risk = float(app_settings.get("risk", 1.0))
        except (ValueError, TypeError):
            sweep_risk = 1.0
        if sweep_kpi_settings is not None:
            try:
                sweep_risk = float(sweep_kpi_settings.get("risk", sweep_risk))
            except (ValueError, TypeError):
                pass
        try:
            sweep_verlustniveau = float(app_settings.get("verlustniveau", 10.0))
        except (ValueError, TypeError):
            sweep_verlustniveau = 10.0

        for fib1_pct, fib2_pct in sweep_configs:
            trade_objekte = []
            for i in range(min(len(base_renditen), len(fibs))):
                fib = fibs[i]
                if fib is None:
                    continue
                gesetzt = fib.get("gesetzt")
                geworden = fib.get("geworden")
                if gesetzt is None or geworden is None:
                    continue
                trade_objekte.append({
                    "r": float(base_renditen[i]),
                    "fib": f"{gesetzt},{geworden}",
                    "fib_gesetzt": gesetzt,
                    "fib_geworden": geworden,
                    "index": i
                })

            result = engine.apply_partial_profits(
                trade_objekte,
                fibs,
                fib1_pct=fib1_pct,
                fib2_pct=fib2_pct,
                fib1_freq=1,
                fib2_freq=1,
                start_capital=sweep_start_capital,
                risk=sweep_risk,
                mode=sweep_mode,
                verlustniveau=sweep_verlustniveau
            )

            kpi = result["kpi_data"]
            ev = kpi.get("ev", 0)
            results_table.append({
                "fib1": fib1_pct,
                "fib2": fib2_pct,
                "ev": ev,
                "winrate": kpi.get("winrate", 0),
                "max_dd": kpi.get("drawdown", 0)
            })

            if ev > best_ev:
                best_ev = ev
                best_result = {
                    "fib1": fib1_pct,
                    "fib2": fib2_pct,
                    "kpi": kpi
                }

        if best_result:
            fib1_pct_entry.delete(0, "end")
            fib1_pct_entry.insert(0, str(best_result["fib1"]))
            fib2_pct_entry.delete(0, "end")
            fib2_pct_entry.insert(0, str(best_result["fib2"]))

        teilprofite_sweep_status.configure(
            text=f"Sweep fertig. Beste EV: {best_ev:.4f} bei Fib1={best_result['fib1']}%"
        )

        run_teilprofite()

    except Exception as e:
        teilprofite_sweep_status.configure(
            text=f"Sweep Fehler: {e}"
        )
        print("TEILPROFITE SWEEP FEHLER:", e)
        import traceback
        traceback.print_exc()


# ==========================================================
# POISSON PAGE
# ==========================================================

poisson_page = ctk.CTkScrollableFrame(
    content,
    fg_color="#1e1e1e"
)


ctk.CTkLabel(
    poisson_page,
    text="POISSON-APPROXIMATION",
    font=("Segoe UI", 28, "bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20, 10)
)


poisson_inputs_frame = ctk.CTkFrame(
    poisson_page,
    fg_color="#252525",
    corner_radius=12
)
poisson_inputs_frame.pack(
    fill="x",
    padx=20,
    pady=(0, 20)
)

ctk.CTkLabel(
    poisson_inputs_frame,
    text="Parameter",
    font=("Segoe UI", 14, "bold")
).pack(
    anchor="w",
    padx=14,
    pady=(14, 8)
)

inputs_row = ctk.CTkFrame(
    poisson_inputs_frame,
    fg_color="transparent"
)
inputs_row.pack(
    fill="x",
    padx=14,
    pady=(0, 14)
)

ctk.CTkLabel(
    inputs_row,
    text="Loss/Win Series Threshold (%):",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

poisson_threshold_entry = ctk.CTkEntry(
    inputs_row,
    width=80
)
poisson_threshold_entry.insert(0, "5")
poisson_threshold_entry.pack(
    side="left",
    padx=(0, 20)
)

ctk.CTkLabel(
    inputs_row,
    text="Consecutive Threshold (trades):",
    font=("Segoe UI", 12)
).pack(
    side="left",
    padx=(0, 8)
)

poisson_consecutive_entry = ctk.CTkEntry(
    inputs_row,
    width=80
)
poisson_consecutive_entry.insert(0, "3")
poisson_consecutive_entry.pack(
    side="left",
    padx=(0, 20)
)

poisson_run_btn = ctk.CTkButton(
    inputs_row,
    text="Poisson starten",
    command=lambda: run_poisson()
)
poisson_run_btn.pack(
    side="left",
    padx=(0, 10)
)

poisson_status = ctk.CTkLabel(
    inputs_row,
    text="Bereit",
    font=("Segoe UI", 12)
)
poisson_status.pack(
    side="left",
    padx=(10, 0)
)


poisson_blocks_frame = ctk.CTkFrame(
    poisson_page,
    fg_color="transparent"
)
poisson_blocks_frame.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=(0, 20)
)


def create_poisson_block(parent, title, is_last=False):

    block = ctk.CTkFrame(
        parent,
        fg_color="#252525",
        corner_radius=12
    )
    block.pack(
        side="left",
        fill="both",
        expand=True,
        padx=(0, 10) if not is_last else (0, 0),
        pady=(0, 10)
    )

    ctk.CTkLabel(
        block,
        text=title,
        font=("Segoe UI", 16, "bold"),
        text_color="#3B82F6"
    ).pack(
        anchor="w",
        padx=14,
        pady=(14, 8)
    )

    timeframe_frame = ctk.CTkFrame(
        block,
        fg_color="transparent"
    )
    timeframe_frame.pack(
        fill="x",
        padx=14,
        pady=(0, 10)
    )

    ctk.CTkLabel(
        timeframe_frame,
        text="Zeitraum:",
        font=("Segoe UI", 12)
    ).pack(
        side="left",
        padx=(0, 8)
    )

    tf_var = ctk.StringVar(value="Weekly")

    tf_seg = ctk.CTkSegmentedButton(
        timeframe_frame,
        values=["Weekly", "Monthly", "Yearly"],
        variable=tf_var,
        dynamic_resizing=False,
        corner_radius=6,
        width=320
    )
    tf_seg.pack(
        side="left",
        padx=(0, 10)
    )
    tf_seg.set("Weekly")

    metrics_frame = ctk.CTkFrame(
        block,
        fg_color="transparent"
    )
    metrics_frame.pack(
        fill="both",
        expand=True,
        padx=14,
        pady=(0, 14)
    )

    prefix = ""
    if title == "Beobachtungen":
        prefix = "Beobachtungen "
    elif title == "Erwartete":
        prefix = "Erwartete "

    labels = {}
    for metric, label_text in [
        ("loss_series", f"{prefix}Loss-Serie" if title != "Erwartete" else f"{prefix}Loss-Serien"),
        ("win_series", f"{prefix}Win-Serie" if title != "Erwartete" else f"{prefix}Win-Serien"),
        ("consecutive_losses", f"{prefix}Consecutive Losses"),
        ("consecutive_wins", f"{prefix}Consecutive Wins")
    ]:
        row = ctk.CTkFrame(
            metrics_frame,
            fg_color="transparent"
        )
        row.pack(
            fill="x",
            pady=(0, 8)
        )

        ctk.CTkLabel(
            row,
            text=label_text + ":",
            font=("Segoe UI", 12),
            anchor="w"
        ).pack(
            side="left",
            fill="x",
            expand=True
        )

        val_lbl = ctk.CTkLabel(
            row,
            text="--",
            font=("Segoe UI", 12, "bold"),
            anchor="e",
            width=100
        )
        val_lbl.pack(
            side="right"
        )
        labels[metric] = val_lbl

    return block, labels, tf_var


p_block, p_labels, p_tf = create_poisson_block(poisson_blocks_frame, "Wahrscheinlichkeit", is_last=False)
b_block, b_labels, b_tf = create_poisson_block(poisson_blocks_frame, "Beobachtungen", is_last=False)
e_block, e_labels, e_tf = create_poisson_block(poisson_blocks_frame, "Erwartete", is_last=True)


# ==========================================================
# MONTE CARLO PAGE
# ==========================================================

monte_page = ctk.CTkScrollableFrame(
    content,
    fg_color="#1e1e1e"
)


ctk.CTkLabel(
    monte_page,
    text="Monte Carlo – KPI",
    font=("Segoe UI",28,"bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20,10)
)


monte_controls = ctk.CTkFrame(
    monte_page,
    fg_color="transparent"
)

monte_controls.pack(
    fill="x",
    padx=20,
    pady=(0, 10)
)

ctk.CTkLabel(
    monte_controls,
    text="Simulationen:",
    font=("Segoe UI", 13)
).pack(
    side="left",
    padx=(0, 10)
)

monte_simulation_entry = ctk.CTkEntry(
    monte_controls,
    width=80
)

monte_simulation_entry.insert(0, "100")

monte_simulation_entry.pack(
    side="left",
    padx=(0, 10)
)

monte_run_btn = ctk.CTkButton(
    monte_controls,
    text="Monte Carlo starten",
    command=lambda: run_monte_carlo()
)

monte_run_btn.pack(
    side="left",
    padx=(0, 10)
)

monte_status = ctk.CTkLabel(
    monte_controls,
    text="Bereit",
    font=("Segoe UI", 13)
)

monte_status.pack(
    side="left",
    padx=(10, 0)
)


monte_chart_frame = ctk.CTkFrame(
    monte_page,
    fg_color="#252525",
    corner_radius=12,
    border_width=2,
    border_color="#3B82F6"
)

monte_chart_frame.pack(
    fill="x",
    padx=20,
    pady=(0, 20)
)

monte_placeholder = ctk.CTkLabel(
    monte_chart_frame,
    text="Drücke 'Monte Carlo starten' um die Equity Curve zu berechnen",
    font=("Segoe UI", 14),
    text_color="#BDBDBD"
)
monte_placeholder.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=60
)


monte_tables_frame = ctk.CTkFrame(
    monte_page,
    fg_color="transparent"
)

monte_tables_frame.pack(
    fill="x",
    padx=20,
    pady=(0, 20)
)

monte_table_widgets = {}

MONTE_TABLE_COLUMNS = [
    "Winrate",
    "3x Loss Streak",
    "Max Cons Loss",
    "Net DD",
    "Max DD Trades",
    "Risk of Ruin",
    "Max Cons Wins"
]

def create_monte_table(parent, title):
    frame = ctk.CTkFrame(
        parent,
        fg_color="#252525",
        corner_radius=10
    )
    frame.pack(
        fill="x",
        pady=(0, 10)
    )

    ctk.CTkLabel(
        frame,
        text=title,
        font=("Segoe UI", 14, "bold")
    ).pack(
        anchor="w",
        padx=14,
        pady=(12, 8)
    )

    header = ctk.CTkFrame(
        frame,
        fg_color="#1a1a1a",
        height=30
    )
    header.pack(
        fill="x",
        padx=10,
        pady=(0, 4)
    )
    header.pack_propagate(False)

    for i, col in enumerate(MONTE_TABLE_COLUMNS):
        header.grid_columnconfigure(i, weight=1)
        ctk.CTkLabel(
            header,
            text=col,
            font=("Segoe UI", 11, "bold"),
            text_color="#BDBDBD",
            anchor="center"
        ).grid(
            row=0,
            column=i,
            sticky="ew",
            padx=2
        )

    values_frame = ctk.CTkFrame(
        frame,
        fg_color="transparent"
    )
    values_frame.pack(
        fill="x",
        padx=10,
        pady=(0, 12)
    )

    labels = {}
    for i, col in enumerate(MONTE_TABLE_COLUMNS):
        values_frame.grid_columnconfigure(i, weight=1)
        lbl = ctk.CTkLabel(
            values_frame,
            text="--",
            font=("Segoe UI", 11),
            text_color="white",
            anchor="center"
        )
        lbl.grid(
            row=0,
            column=i,
            sticky="ew",
            padx=2,
            pady=3
        )
        labels[col] = lbl

    return frame, labels


for title in ["Best", "+10 Percentile", "Median", "-10 Percentile", "Worst"]:
    _, labels = create_monte_table(monte_tables_frame, title)
    monte_table_widgets[title] = labels


def run_monte_carlo():
    global monte_canvas

    if loaded_data is None:
        monte_status.configure(
            text="Keine CSV geladen"
        )
        return

    try:
        sims = int(monte_simulation_entry.get())
    except (ValueError, TypeError):
        sims = 100

    mode = mode_box.get()
    risk = float(risk_entry.get())

    monte_status.configure(
        text=f"Berechne {sims} Simulationen..."
    )
    monte_status.update()

    try:
        results = engine.statistik_dataframe(
            loaded_data,
            mode,
            start_capital=app_settings["start_capital"],
            risk=risk,
            verlustniveau=app_settings["verlustniveau"],
            kpi_settings=kpi_view.get_calculation_settings() if kpi_view else None
        )

        trades = results.get("trades", [])
        if not trades:
            monte_status.configure(text="Keine Trades verfügbar")
            return

        print(f"MONTE CARLO STARTE: {sims} Simulationen, {len(trades)} Trades")
        mc = engine.monte_carlo_kpi(
            trades,
            simulations=sims,
            start_capital=app_settings["start_capital"],
            risk=risk,
            mode=mode
        )

        print(f"MONTE CARLO ERGEBNIS: {len(mc.get('equity_curves', {}))} Kurven")
        print(f"MONTE CARLO PATHS: {list(mc.get('paths', {}).keys())}")
        print(f"MONTE CARLO BEST FINAL: {mc['paths'].get('Best', {}).get('final_equity', 'N/A')}")

        update_monte_chart(mc.get("equity_curves", {}))
        update_monte_tables(mc.get("paths", {}))

        monte_status.configure(
            text=f"{sims} Simulationen abgeschlossen"
        )

    except Exception as e:
        monte_status.configure(
            text=f"Fehler: {e}"
        )
        print("MONTE CARLO FEHLER:", e)
        import traceback
        traceback.print_exc()


def run_poisson():

    global poisson_result

    if loaded_data is None:
        poisson_status.configure(
            text="Keine CSV geladen"
        )
        return

    try:
        threshold_pct = float(poisson_threshold_entry.get())
    except (ValueError, TypeError):
        threshold_pct = 5.0

    try:
        min_consecutive = int(poisson_consecutive_entry.get())
    except (ValueError, TypeError):
        min_consecutive = 3

    poisson_status.configure(
        text="Berechne Poisson..."
    )
    poisson_status.update()

    try:
        trades = loaded_trades if loaded_trades else []

        if not trades:
            poisson_status.configure(text="Keine Trades verfügbar")
            return

        timeframes = {
            "p": p_tf.get().lower(),
            "b": b_tf.get().lower(),
            "e": e_tf.get().lower(),
        }

        results = {}
        for key, tf in timeframes.items():
            res = engine.poisson_analysis(
                trades,
                threshold_pct=threshold_pct,
                min_consecutive=min_consecutive,
                timeframe=tf
            )
            results[key] = res

        poisson_result = results

        p_res = results.get("p", {})
        b_res = results.get("b", {})
        e_res = results.get("e", {})

        p_labels["loss_series"].configure(
            text=f"{p_res.get('p_loss_series', 0):.1f}%"
        )
        p_labels["win_series"].configure(
            text=f"{p_res.get('p_win_series', 0):.1f}%"
        )
        p_labels["consecutive_losses"].configure(
            text=f"{int(p_res.get('p_consecutive_losses', 0))} trades"
        )
        p_labels["consecutive_wins"].configure(
            text=f"{int(p_res.get('p_consecutive_wins', 0))} trades"
        )

        b_labels["loss_series"].configure(
            text=f"{b_res.get('beobachtungen_loss_series', 0):.2f}"
        )
        b_labels["win_series"].configure(
            text=f"{b_res.get('beobachtungen_win_series', 0):.2f}"
        )
        b_labels["consecutive_losses"].configure(
            text=f"{b_res.get('beobachtungen_consecutive_losses', 0):.2f}"
        )
        b_labels["consecutive_wins"].configure(
            text=f"{b_res.get('beobachtungen_consecutive_wins', 0):.2f}"
        )

        e_labels["loss_series"].configure(
            text=f"{e_res.get('erwartete_loss_series', 0):.2f}"
        )
        e_labels["win_series"].configure(
            text=f"{e_res.get('erwartete_win_series', 0):.2f}"
        )
        e_labels["consecutive_losses"].configure(
            text=f"{e_res.get('erwartete_consecutive_losses', 0):.2f}"
        )
        e_labels["consecutive_wins"].configure(
            text=f"{e_res.get('erwartete_consecutive_wins', 0):.2f}"
        )

        poisson_status.configure(
            text="Poisson berechnet"
        )

    except Exception as e:
        poisson_status.configure(
            text=f"Fehler: {e}"
        )
        print("POISSON FEHLER:", e)
        import traceback
        traceback.print_exc()


def update_monte_chart(equity_curves):
    global monte_canvas

    print(f"UPDATE MONTE CHART AUFGERUFEN: {len(equity_curves)} Kurven")

    if not equity_curves:
        print("UPDATE MONTE CHART: Keine Kurven")
        return

    try:
        print(f"MONTE CHART FRAME EXISTIERT: {monte_chart_frame.winfo_exists()}")
        if monte_chart_frame.winfo_exists():
            for widget in monte_chart_frame.winfo_children():
                widget.destroy()
            print("MONTE CHART: Alte Widgets entfernt")
    except Exception as e:
        print(f"MONTE CHART FEHLER beim Löschen: {e}")
        return

    baseline = app_settings.get("start_capital", 10000)
    print(f"MONTE CHART BASELINE: {baseline}")

    fig, ax = plt.subplots(
        figsize=(16, 7),
        dpi=100
    )

    colors = {
        "best": "#22C55E",
        "p10": "#9CA3AF",
        "median": "#000000",
        "p90": "#9CA3AF",
        "worst": "#EF4444"
    }

    labels = {
        "best": "Best",
        "p10": "-10 Percentile",
        "median": "Median",
        "p90": "+10 Percentile",
        "worst": "Worst"
    }

    plotted = 0
    for key, curve in equity_curves.items():
        if curve:
            pct_curve = [
                ((val - baseline) / baseline) * 100
                for val in curve
            ]
            x_vals = list(range(len(pct_curve)))
            base_color = colors.get(key, "#ffffff")
            ax.plot(
                x_vals,
                pct_curve,
                color=base_color,
                linewidth=2.5,
                label=labels.get(key, key)
            )
            i = 0
            while i < len(pct_curve) - 1:
                if pct_curve[i] <= -5 or pct_curve[i + 1] <= -5:
                    start = i
                    while i < len(pct_curve) - 1 and (pct_curve[i] <= -5 or pct_curve[i + 1] <= -5):
                        i += 1
                    end = min(i + 1, len(pct_curve))
                    ax.plot(
                        x_vals[start:end],
                        pct_curve[start:end],
                        color="#FBBF24",
                        linewidth=2.5
                    )
                else:
                    i += 1
            plotted += 1

    print(f"MONTE CHART: {plotted} Kurven gezeichnet")
    print(f"MONTE CHART Y-LIMITS: {ax.get_ylim()}")

    ax.axhline(
        0,
        color="#FFFFFF",
        linewidth=1.0,
        linestyle="--",
        alpha=0.4
    )

    ax.axhline(
        -10,
        color="#9CA3AF",
        linewidth=0.8,
        linestyle="--",
        alpha=0.5
    )

    ylim = ax.get_ylim()
    ax.set_ylim(min(ylim[0] - 6, -10), ylim[1] + 5)

    ax.set_title(
        "Monte Carlo Equity Curve",
        fontsize=18,
        pad=15
    )
    ax.set_xlabel("Trades", fontsize=12)
    ax.set_ylabel("Return %", fontsize=12)

    ax.yaxis.set_major_formatter(
        plt.FuncFormatter(lambda val, _: f"{val:+.0f}%")
    )

    ax.grid(True, alpha=0.2)
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(0, 1.02),
        fontsize=11
    )
    fig.subplots_adjust(
        left=0.08,
        right=0.92,
        top=0.88,
        bottom=0.12
    )

    try:
        monte_canvas = FigureCanvasTkAgg(
            fig,
            master=monte_chart_frame
        )
        monte_canvas.draw()
        canvas_widget = monte_canvas.get_tk_widget()
        canvas_widget.configure(
            bg="#252525",
            highlightthickness=0
        )
        canvas_widget.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )
        canvas_widget.update_idletasks()
        monte_chart_frame.update_idletasks()
        monte_page.update_idletasks()
        print(f"MONTE CHART: Canvas Widget Größe: {canvas_widget.winfo_width()}x{canvas_widget.winfo_height()}")
        print(f"MONTE CHART: Chart Frame Größe: {monte_chart_frame.winfo_width()}x{monte_chart_frame.winfo_height()}")
        print("MONTE CHART: Canvas erstellt und gepackt")
    except Exception as e:
        print(f"MONTE CHART FEHLER beim Canvas: {e}")
        import traceback
        traceback.print_exc()


def update_monte_tables(paths):
    for title, labels in monte_table_widgets.items():
        data = paths.get(title)
        if not data:
            for lbl in labels.values():
                lbl.configure(text="--")
            continue

        labels["Winrate"].configure(
            text=f"{data.get('winrate', 0) * 100:.1f}%"
        )
        labels["3x Loss Streak"].configure(
            text=f"{data.get('trades_bis_3_cons_losses', 0):.1f}"
        )
        labels["Max Cons Loss"].configure(
            text=str(data.get('max_consecutive_losses', 0))
        )
        labels["Net DD"].configure(
            text=f"{data.get('net_drawdown', 0):.2f}%"
        )
        labels["Max DD Trades"].configure(
            text=str(data.get('max_trades_dd', 0))
        )
        labels["Risk of Ruin"].configure(
            text=f"{data.get('risk_of_ruin', 0) * 100:.2f}%"
        )
        labels["Max Cons Wins"].configure(
            text=str(data.get('max_consecutive_wins', 0))
        )
############################################################
# ROBUSTNESS PAGE
############################################################

robustness_page = ctk.CTkScrollableFrame(
    content
)


ctk.CTkLabel(
    robustness_page,
    text="Robustness Analyse",
    font=("Segoe UI",28,"bold")
).pack(
    anchor="w",
    padx=20,
    pady=20
)


robustness_label = ctk.CTkLabel(
    robustness_page,
    text="Noch keine Analyse",
    font=("Segoe UI",16)
)

robustness_label.pack(
    anchor="w",
    padx=20,
    pady=10
)


monte_label = ctk.CTkLabel(
    robustness_page,
    text="Monte Carlo: --",
    font=("Segoe UI",16)
)

monte_label.pack(
    anchor="w",
    padx=20,
    pady=10
)   

dashboard.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=10
)

# ==========================================================
# DASHBOARD UPDATE
# ==========================================================

############################################################
# UPDATE DASHBOARD KPI
############################################################

############################################################
# UPDATE SUMMARY
############################################################

def update_summary(results):
    print("UPDATE SUMMARY KEYS:")
    print(results.keys())
    print("AVG WIN AUS RESULTS:", results.get("avg_win"))
    print("WINRATE AUS RESULTS:", results.get("winrate"))
    def get(key, default=0):
        return results.get(key, default)


    trades = results.get(
        "trades",
        []
    )
    bester = results.get("best_trade", 0)

    summary_labels["Trades"].configure(
        text=str(
            len(trades)
        )
    )


    summary_labels["Gewinner"].configure(
        text=str(
            get("winner")
        )
    )


    summary_labels["Verlierer"].configure(
        text=str(
            get("loser")
        )
    )


    summary_labels["Ø Gewinn"].configure(
        text=f"{get('avg_win')*100:.2f}%"
    )


    summary_labels["Ø Verlust"].configure(
        text=f"{abs(get('avg_loss'))*100:.2f}%"
    )




    summary_labels["Bester Trade"].configure(
        text=f"{bester*100:.2f}%"
    )


    summary_labels["Max DD"].configure(
        text=f"{get('drawdown')*100:.2f}%"
    )


    summary_labels["Avg DD"].configure(
        text=f"{get('avg_drawdown')*100:.2f}%"
    )


    summary_labels["Avg Trades in DD"].configure(
        text=f"{get('avg_dd_trades'):.2f}"
    )


    summary_labels["Max Trades in DD"].configure(
        text=str(
            get("max_trades_dd")
        )
    )


    summary_labels["Max Consecutive Losses"].configure(
        text=str(
            get("max_consecutive_losses")
        )
    )


    ror = results.get("risk_of_ruin", 0)

    summary_labels["Risk of Ruin"].configure(
        text=f"{ror * 100:.6f}%"
    )

    print("========== DASHBOARD ROR ==========")
    print("ROR AUS RESULTS:", ror)
    print("ROR ANZEIGE:", f"{ror * 100:.3f}%")
    print("===================================")


    _t3cl = get('trades_bis_3_cons_losses')
    summary_labels["Trades bis 3 Cons Losses"].configure(
        text=f"{_t3cl:.0f}" if _t3cl is not None else "-"
    )


    summary_labels["Sharpe Ratio"].configure(
        text=f"{get('sharpe', 0):.2f}"
    )


    summary_labels["Ulcer Index"].configure(
        text=f"{get('ulcer_index', 0):.2f}"
    )


############################################################
# CHART CLICK
############################################################

def chart_clicked(event):

    if event.xdata is None:
        return

    print("CHART CLICK X:", event.xdata)

    if len(table.get_children()) == 0:
        print("TABELLE LEER")
        return

    trade = int(round(event.xdata))

    rows = table.get_children()

    print("GEKLICKT:", trade)
    print("TABELLEN ZEILEN:", len(rows))

    trade = max(
        1,
        min(
            trade,
            len(rows)
        )
    )

    item = rows[trade - 1]

    table.selection_set(item)
    table.focus(item)
    table.see(item)


############################################################
# UPDATE CHART
############################################################

def update_chart(results):

    global equity_canvas
    global current_equity

    if "equity" not in results:
        return

    # Frame noch vorhanden?
    try:
        if not equity_frame.winfo_exists():
            print("!!! EQUITY FRAME WURDE ZERSTÖRT !!!")
            return
    except Exception as e:
        print("!!! EQUITY FRAME FEHLER:", e)
        return
    equity = results["equity"]

    print(type(equity))
    print(len(equity))
    print(equity[:5])

    drawdown = results.get(
        "drawdown_curve",
        []
    )

    current_equity = equity

    # --------------------------------------------------
    # ALTEN CHART ENTFERNEN
    # --------------------------------------------------

    if equity_canvas:

        try:
            equity_canvas.get_tk_widget().destroy()
        except Exception as e:
            print("ALTES CANVAS KONNTE NICHT ENTFERNT WERDEN:", e)

        equity_canvas = None

    # --------------------------------------------------
    # FIGURE
    # --------------------------------------------------

    fig, ax1 = plt.subplots(
        figsize=(14, 6),
        dpi=100
    )

    ax2 = ax1.twinx()

    # Equity
    ax1.plot(
        equity,
        linewidth=3,
        label="Equity"
    )

    # Drawdown
    if len(drawdown):
        drawdown_pct = [dd * 100 for dd in drawdown]
        ax2.fill_between(
            range(len(drawdown_pct)),
            drawdown_pct,
            0,
            alpha=0.15
        )

        ax2.plot(
            drawdown_pct,
            linewidth=1.5,
            alpha=0.8,
            label="Drawdown"
        )

    ax1.set_title(
        "Equity Curve",
        fontsize=16,
        pad=15
    )

    ax1.set_xlabel("Trades")

    ax1.set_ylabel(
        "Return %",
        fontsize=11
    )

    ax2.set_ylabel(
        "Drawdown %",
        fontsize=11
    )

    ax1.grid(
        True,
        alpha=0.2
    )

    ax1.legend(
        loc="upper left",
        bbox_to_anchor=(0, 1.02)
    )

    ax2.legend(
        loc="upper right",
        bbox_to_anchor=(1, 1.02)
    )

    fig.subplots_adjust(
        left=0.08,
        right=0.92,
        top=0.85,
        bottom=0.15
    )

    # --------------------------------------------------
    # CANVAS
    # --------------------------------------------------

    print("1 - Canvas erstellen")

    print(
        "EQUITY FRAME CHECK:",
        equity_frame.winfo_exists(),
        equity_frame.winfo_width(),
        equity_frame.winfo_height()
    )

    equity_canvas = FigureCanvasTkAgg(
        fig,
        master=equity_frame
    )

    print("2 - draw()")

    equity_canvas.draw()

    print("3 - pack()")

    canvas_widget = equity_canvas.get_tk_widget()

    canvas_widget.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    canvas_widget.update_idletasks()

    print(
        "CANVAS GRÖSSE:",
        canvas_widget.winfo_width(),
        canvas_widget.winfo_height()
    )

    print("4 - fertig")

    equity_canvas.mpl_connect(
        "button_press_event",
        chart_clicked
    )
############################################################
# UPDATE TABLE
############################################################

def update_table(results):

    for row in table.get_children():
        table.delete(row)


    trades = results.get(
        "trades",
        []
    )

    fibs = results.get(
        "fibs",
        []
    )


    for i, trade in enumerate(
        trades,
        start=1
    ):

        fib_text = "-"


        if i-1 < len(fibs):

            fib = fibs[i-1]

            if fib is not None:

                fib_text = (
                    f"{fib['gesetzt']},"
                    f"{fib['geworden']}"
                )


        table.insert(
            "",
            "end",
            values=(
                i,
                f"{trade*100:.2f} %",
                fib_text
            )
        )
############################################################
# CALCULATION SETTINGS
############################################################

settings_bar = ctk.CTkFrame(
    dashboard,
    height=90
)

settings_bar.pack(
    fill="x",
    padx=10,
    pady=5
)

ctk.CTkLabel(
    settings_bar,
    text="Berechnung:"
).pack(
    side="left",
    padx=10
)
############################################################
# MODE CHANGE
############################################################

def mode_changed(choice):

    global calculation_mode

    calculation_mode = choice

    app_settings["mode"] = choice

    print("MODE GEÄNDERT:", choice)

mode_box = ctk.CTkComboBox(
    settings_bar,
    values=["Fest", "Dynamisch"],
    command=mode_changed
)

mode_box.set(app_settings["mode"])

mode_box.pack(
    side="left",
    padx=10
)

status_text = ctk.CTkLabel(
    settings_bar,
    text="Bereit"
)

status_text.pack(
    side="left",
    padx=20
)

ctk.CTkLabel(
    settings_bar,
    text="Risiko %:"
).pack(
    side="left",
    padx=10
)

risk_entry = ctk.CTkEntry(
    settings_bar,
    width=80
)

risk_entry.insert(0, str(DEFAULT_RISK))
risk_entry.pack(side="left")


ctk.CTkLabel(
    settings_bar,
    text="Verlustniveau (RoR):"
).pack(side="left", padx=10)


verlust_entry = ctk.CTkEntry(
    settings_bar,
    width=70
)

verlust_entry.insert(
    0,
    str(app_settings["verlustniveau"])
)

verlust_entry.pack(
    side="left"
)

save_settings_btn = ctk.CTkButton(
    settings_bar,
    text="Speichern",
    command=save_settings
)

save_settings_btn.pack(
    side="left",
    padx=15
)

############################################################
# TRADE STATISTICS
############################################################

summary_frame = ctk.CTkFrame(dashboard)

summary_frame.pack(
    fill="x",
    padx=10,
    pady=5
)

summary_labels = {}


############################################################
# KPI STYLE
############################################################

KPI_BG = "#252525"
KPI_RADIUS = 12


def create_kpi_row(parent, items):

    row = ctk.CTkFrame(
        parent,
        fg_color="transparent"
    )

    row.pack(
        fill="x",
        pady=6,
        padx=5
    )


    for text in items:

        box = ctk.CTkFrame(
            row,
            height=105,
            corner_radius=KPI_RADIUS,
            fg_color=KPI_BG
        )

        box.pack(
            side="left",
            expand=True,
            fill="both",
            padx=5
        )

        box.pack_propagate(False)


        title = ctk.CTkLabel(
            box,
            text=text,
            font=("Segoe UI",13)
        )

        title.pack(
            pady=(15,2)
        )


        value = ctk.CTkLabel(
            box,
            text="--",
            font=("Segoe UI",26,"bold")
        )

        value.pack(
            pady=(5,10)
        )


        summary_labels[text] = value



############################################################
# KPI ROW 1
############################################################

create_kpi_row(
    summary_frame,
    [
        "Trades",
        "Gewinner",
        "Verlierer",
        "Ø Gewinn",
        "Ø Verlust",
        "Bester Trade"
    ]
)

# ==========================================================
# SUMMARY FRAME
# ==========================================================

summary_frame = ctk.CTkFrame(
    dashboard,
    fg_color="transparent"
)

summary_frame.pack(
    fill="x",
    padx=10,
    pady=10
)

############################################################
# KPI ROW 2
############################################################

create_kpi_row(
    summary_frame,
    [
        "Max DD",
        "Avg DD",
        "Avg Trades in DD",
        "Max Trades in DD",
        "Max Consecutive Losses",
        "Risk of Ruin"
    ]
)


############################################################
# KPI ROW 3
############################################################

create_kpi_row(
    summary_frame,
    [
        "Trades bis 3 Cons Losses",
        "Sharpe Ratio",
        "Ulcer Index"
    ]
)

# ==========================================================
# EQUITY CHART
# ==========================================================

equity_frame = ctk.CTkFrame(
    dashboard,
    height=500
)

equity_frame.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=10
)

# Canvas-Referenz
equity_canvas = None
current_equity = []
monte_canvas = None


############################################################
# TRADE TABLE
############################################################

table_area = ctk.CTkFrame(
    dashboard,
    height=260
)

table_area.pack(
    fill="x",
    padx=10,
    pady=(5,10)
)


table_container = ctk.CTkFrame(
    table_area
)

table_container.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=10
)


table = ttk.Treeview(
    table_container,
    columns=("trade", "return", "fip"),
    show="headings",
    height=8
)


table.heading(
    "trade",
    text="Trade"
)

table.heading(
    "return",
    text="Return"
)

table.heading(
    "fip",
    text="FIP"
)


table.column(
    "trade",
    width=80
)

table.column(
    "return",
    width=120
)

table.column(
    "fip",
    width=120
)


scroll_y = ttk.Scrollbar(
    table_container,
    orient="vertical",
    command=table.yview
)

scroll_y.pack(
    side="right",
    fill="y"
)


table.configure(
    yscrollcommand=scroll_y.set
)


table.pack(
    side="left",
    fill="both",
    expand=True
)


# ==========================================================
# KPI PAGE
# Ersetzt die KPI-Ersetzung (kpi.py::KPIView) komplett - siehe
# Spezifikation Abschnitt H. Zeigt stattdessen die echten Fib-
# Weiterlaeufe (1->2, 1->3, 2->3) mit N und 95%-CI.
# ==========================================================

print("KPI PAGE WIRD ERSTELLT")


class KpiRobustheitView:
    """KPI-Tab: Veraenderung%-Robustheitstest (Ebene 2 der alten KPI-
    Ersetzung, siehe Spezifikation Abschnitt H). Ebene 1 (Gewinn-R-
    Normalisierung) entfaellt ersatzlos - beeinflusst NICHT das
    Dashboard, arbeitet mit einer eigenen lokalen Berechnung.
    """

    def __init__(self, parent):
        self.page = ctk.CTkScrollableFrame(parent, fg_color=BG)

        ctk.CTkLabel(
            self.page,
            text="KPI Robustheit",
            font=("Segoe UI", 28, "bold")
        ).pack(anchor="w", padx=20, pady=(20, 12))

        self._build_settings()
        self._build_groups()
        self._build_table()

    # ------------------------------------------------------------
    # EINSTELLUNGEN
    # ------------------------------------------------------------
    def _build_settings(self):
        frame = ctk.CTkFrame(self.page, fg_color=PANEL, corner_radius=RADIUS)
        frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            frame, text="Einstellungen", font=("Segoe UI", 18, "bold")
        ).pack(anchor="w", padx=15, pady=(14, 12))

        # --- Schalter + Gewichtung je Pfad ---
        switches_row = ctk.CTkFrame(frame, fg_color="transparent")
        switches_row.pack(fill="x", padx=15, pady=(0, 10))
        for i in range(3):
            switches_row.grid_columnconfigure(i, weight=1)

        self.kpi_21_var = ctk.BooleanVar(value=False)
        self.kpi_31_var = ctk.BooleanVar(value=False)
        self.kpi_32_var = ctk.BooleanVar(value=False)

        self.gewichtung_21 = self._pfad_box(switches_row, "2 → 1", self.kpi_21_var, "1.0", column=0)
        self.gewichtung_31 = self._pfad_box(switches_row, "3 → 1", self.kpi_31_var, "1.0", column=1)
        self.gewichtung_32 = self._pfad_box(switches_row, "3 → 2", self.kpi_32_var, "1.0", column=2)

        # --- Zusaetzliche Gewichtungen + Anteil ---
        extra_row = ctk.CTkFrame(frame, fg_color="transparent")
        extra_row.pack(fill="x", padx=15, pady=(4, 4))

        self.gewichtung_2x = self._setting_row(extra_row, "2,x Gewichtung:", "1.0")
        self.gewichtung_33 = self._setting_row(extra_row, "3,3 Gewichtung:", "1.0")
        self.anteil_31 = self._setting_row(extra_row, "3,1 Anteil:", "0.5")

        ctk.CTkLabel(
            frame,
            text=(
                "Gewichtung: höherer Wert → dieser Pfad erreicht 100 % Ersetzung "
                "schon bei kleinerem Veränderung%. 3,1 Anteil: welcher Anteil der "
                "(3,3)-Gewinner für 3→1 verwendet wird, der Rest geht an 3→2."
            ),
            font=("Segoe UI", 12), text_color=TEXT_MUTED,
            justify="left", anchor="w", wraplength=900
        ).pack(anchor="w", padx=15, pady=(4, 10))

        self.status_label = ctk.CTkLabel(
            frame, text="Bereit", font=("Segoe UI", 12), text_color=TEXT_MUTED
        )
        self.status_label.pack(anchor="w", padx=15, pady=(0, 6))

        self.berechnen_button = ctk.CTkButton(
            frame, text="Robustheit berechnen", height=38, command=self._on_berechnen
        )
        self.berechnen_button.pack(fill="x", padx=15, pady=(0, 15))

    def _pfad_box(self, parent, label, enabled_var, default_gewichtung, column):
        box = ctk.CTkFrame(parent, fg_color="#1f1f1f", corner_radius=8)
        box.grid(row=0, column=column, padx=6, pady=4, sticky="nsew")

        ctk.CTkSwitch(
            box, text=label, variable=enabled_var, onvalue=True, offvalue=False
        ).pack(anchor="w", padx=12, pady=(10, 6))

        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(row, text="Gewichtung:", font=("Segoe UI", 12)).pack(side="left")
        entry = ctk.CTkEntry(row, width=70)
        entry.insert(0, default_gewichtung)
        entry.pack(side="right")
        return entry

    def _setting_row(self, parent, label, default):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(side="left", padx=(0, 25), pady=4)
        ctk.CTkLabel(row, text=label, font=("Segoe UI", 13)).pack(side="left", padx=(0, 8))
        entry = ctk.CTkEntry(row, width=90)
        entry.insert(0, default)
        entry.pack(side="left")
        return entry

    @staticmethod
    def _read_float(entry, default):
        try:
            return float(entry.get().replace(",", "."))
        except (TypeError, ValueError):
            return default

    # ------------------------------------------------------------
    # GRUPPENANZAHL
    # ------------------------------------------------------------
    def _build_groups(self):
        outer = ctk.CTkFrame(self.page, fg_color=PANEL, corner_radius=RADIUS)
        outer.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            outer, text="Gruppenanzahl", font=("Segoe UI", 18, "bold")
        ).pack(anchor="w", padx=15, pady=(14, 10))

        bar = ctk.CTkFrame(outer, fg_color="transparent")
        bar.pack(fill="x", padx=15, pady=(0, 16))
        bar.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.fib1_label = ctk.CTkLabel(bar, text="Fib 1: ---", font=("Segoe UI", 14, "bold"))
        self.fib1_label.grid(row=0, column=0, padx=(12, 5), pady=5, sticky="w")
        self.fib2_label = ctk.CTkLabel(bar, text="Fib 2: ---", font=("Segoe UI", 14, "bold"))
        self.fib2_label.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.fib3_label = ctk.CTkLabel(bar, text="Fib 3: ---", font=("Segoe UI", 14, "bold"))
        self.fib3_label.grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.total_winners_label = ctk.CTkLabel(bar, text="Insgesamt Gewinner: ---", font=("Segoe UI", 14, "bold"))
        self.total_winners_label.grid(row=0, column=3, padx=5, pady=5, sticky="w")

    # ------------------------------------------------------------
    # ROBUSTHEITSTABELLE
    # ------------------------------------------------------------
    def _draw_robustness_header(self):
        # Eigene Methode statt der globalen create_table_header()/
        # add_table_row() - im Modul gibt es ZWEI Funktionen namens
        # create_table_header() (eine aus kpi.py mit 12 festen
        # Spaltenbreiten passend zu dieser Tabelle, eine lokal in
        # app.py fuer die Fib-Statistiken mit 4 generischen, gleich
        # breiten Spalten). Da die lokale Definition spaeter im Modul
        # steht, ueberschreibt sie den Import - ein bloßer Aufruf von
        # create_table_header() haette hier also die FALSCHEN
        # (Fib-Statistiken-)Spaltenbreiten benutzt. Deshalb hier fest
        # verdrahtet, keine Namenskollision moeglich.
        column_widths = [90, 70, 70, 70, 90, 80, 80, 80, 100, 110, 80, 70]

        header = ctk.CTkFrame(self.robustness_table, fg_color=HEADER, height=35)
        header.pack(fill="x", pady=(0, 10))
        header.pack_propagate(False)

        for i, column in enumerate(self.robustness_columns):
            header.grid_columnconfigure(i, minsize=column_widths[i], weight=1)
            ctk.CTkLabel(
                header, text=column, font=("Segoe UI", 12, "bold"), anchor="w"
            ).grid(row=0, column=i, sticky="w", padx=(12, 5))

    def _add_robustness_row(self, values):
        column_widths = [90, 70, 70, 70, 90, 80, 80, 80, 100, 110, 80, 70]
        row = ctk.CTkFrame(self.robustness_table, fg_color="transparent")
        row.pack(fill="x", pady=1)
        for i, value in enumerate(values):
            row.grid_columnconfigure(i, minsize=column_widths[i], weight=1)
            ctk.CTkLabel(
                row, text=str(value), font=("Segoe UI", 13), anchor="w"
            ).grid(row=0, column=i, sticky="w", padx=(12, 5), pady=3)

    def _build_table(self):
        self.robustness_columns = [
            "Veränderung", "2 -> 1", "3 -> 1", "3 -> 2", "Winrate", "EV",
            "Max DD", "Avg DD", "Avg DD Trades", "Max Trades DD", "Avg Win", "Sharpe",
        ]

        outer = ctk.CTkFrame(self.page, fg_color=PANEL, corner_radius=RADIUS)
        outer.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkLabel(
            outer, text="KPI Robustheit", font=("Segoe UI", 18, "bold")
        ).pack(anchor="w", padx=15, pady=(14, 10))

        self.robustness_table = ctk.CTkFrame(outer, fg_color="transparent")
        self.robustness_table.pack(fill="x", padx=15, pady=(0, 15))

        self._draw_robustness_header()

    # ------------------------------------------------------------
    # BERECHNUNG
    # ------------------------------------------------------------
    def _on_berechnen(self):
        self.status_label.configure(text="Berechne...")
        self.status_label.update()
        try:
            self.refresh(current_filepath, mode_box.get(), float(risk_entry.get()))
            self.status_label.configure(text="Fertig")
        except Exception as e:
            self.status_label.configure(text=f"Fehler: {e}")
            print("KPI ROBUSTHEIT FEHLER:", e)

    def refresh(self, csv_path, mode_label, risk_percent):
        einstellungen = ErsetzungsEinstellungen(
            kpi_21_enabled=self.kpi_21_var.get(),
            kpi_31_enabled=self.kpi_31_var.get(),
            kpi_32_enabled=self.kpi_32_var.get(),
            gewichtung_21=self._read_float(self.gewichtung_21, 1.0),
            gewichtung_2x=self._read_float(self.gewichtung_2x, 1.0),
            gewichtung_31=self._read_float(self.gewichtung_31, 1.0),
            gewichtung_32=self._read_float(self.gewichtung_32, 1.0),
            gewichtung_33=self._read_float(self.gewichtung_33, 1.0),
            anteil_31=self._read_float(self.anteil_31, 0.5),
        )

        ergebnis = compute_kpi_robustheit_results(
            csv_path, mode_label, risk_percent, einstellungen, schritt=5
        )

        self.fib1_label.configure(text=f"Fib 1: {ergebnis['fib1']}")
        self.fib2_label.configure(text=f"Fib 2: {ergebnis['fib2']}")
        self.fib3_label.configure(text=f"Fib 3: {ergebnis['fib3']}")
        self.total_winners_label.configure(text=f"Insgesamt Gewinner: {ergebnis['insgesamt_gewinner']}")

        clear_children(self.robustness_table)
        self._draw_robustness_header()

        for zeile in ergebnis["kpi_tabelle"]:
            self._add_robustness_row(
                [
                    f"{zeile['veraenderung']}%",
                    zeile["2_auf_1"],
                    zeile["3_auf_1"],
                    zeile["3_auf_2"],
                    f"{zeile['winrate']*100:.1f}%" if zeile["winrate"] is not None else "-",
                    f"{zeile['ev']:.3f}R" if zeile["ev"] is not None else "-",
                    f"{zeile['drawdown']*100:.2f}%",
                    f"{zeile['avg_drawdown']*100:.2f}%",
                    f"{zeile['avg_dd_trades']:.1f}",
                    zeile["max_trades_dd"],
                    f"{zeile['avg_win']*100:.2f}%" if zeile["avg_win"] is not None else "-",
                    f"{zeile['sharpe']:.2f}" if zeile["sharpe"] is not None else "-",
                ]
            )

    def get_calculation_settings(self):
        # STUB, siehe Chat: Monte Carlo und der Teilprofite-Parameter-
        # Sweep rufen das noch auf, sind aber NICHT Teil dieser
        # Umstellung (Abschnitt B Punkt 4). Leeres Dict verhindert einen
        # AttributeError/Crash, ohne diese beiden Features umzustellen.
        return {}


kpi_view = KpiRobustheitView(content)

print(
    "KPI VIEW TYP:",
    type(kpi_view)
)

print(
    "KPI PAGE TYP:",
    type(kpi_view.page)
)

print(
    "KPI PAGE EXIST:",
    kpi_view.page.winfo_exists()
)

# ----------------------------------------------------------
# WICHTIG:
# KPIView packt seine Seite beim Erstellen selbst.
# Beim Start soll aber zunächst das Dashboard sichtbar sein.
# Deshalb KPI-Seite direkt wieder ausblenden.
# ----------------------------------------------------------

kpi_view.page.pack_forget()

print("KPI PAGE ERSTELLT UND ZUNÄCHST VERSTECKT")
############################################################
# FIB STATISTIKEN PAGE
############################################################

fib_stats_page = ctk.CTkScrollableFrame(
    content,
    fg_color="#1e1e1e"
)



############################################################
# ÜBERSCHRIFT
############################################################

ctk.CTkLabel(
    fib_stats_page,
    text="Fib Statistiken",
    font=("Segoe UI", 28, "bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20,10)
)

############################################################
# TWO-COLUMN CONTAINER
############################################################

fib_columns = ctk.CTkFrame(
    fib_stats_page,
    fg_color="transparent"
)

fib_columns.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=(0, 10)
)

fib_columns.grid_columnconfigure((0, 1), weight=1)
fib_columns.grid_rowconfigure(0, weight=1)

############################################################
# HELPER: CREATE ONE FIB COLUMN
############################################################

def create_fib_column(parent, column_idx, default_selection):

    column_frame = ctk.CTkFrame(
        parent,
        fg_color="transparent"
    )

    column_frame.grid(
        row=0,
        column=column_idx,
        padx=(0, 8) if column_idx == 0 else (8, 0),
        sticky="nsew"
    )

    dropdown_frame = ctk.CTkFrame(
        column_frame,
        fg_color="transparent"
    )

    dropdown_frame.pack(
        fill="x",
        pady=(0, 10)
    )

    ctk.CTkLabel(
        dropdown_frame,
        text="Auswahl:",
        font=("Segoe UI", 14, "bold")
    ).pack(
        side="left",
        padx=(0, 10)
    )

    dropdown = ctk.CTkOptionMenu(
        dropdown_frame,
        values=["1 %", "0,5 %", "ins"],
        width=140
    )

    dropdown.set(default_selection)

    dropdown.pack(
        side="left"
    )

    kpi_bar = ctk.CTkFrame(
        column_frame,
        height=100,
        corner_radius=12,
        fg_color="transparent"
    )

    kpi_bar.pack(
        fill="x",
        pady=(0, 18)
    )

    kpi_bar.grid_columnconfigure((0, 1, 2), weight=1)

    kpi_labels = {}

    for i, text in enumerate(["Trades", "Wins", "Winrate"]):

        box = ctk.CTkFrame(
            kpi_bar,
            corner_radius=12,
            fg_color="#2A2A2A",
            border_width=1,
            border_color="#3A3A3A"
        )

        box.grid(
            row=0,
            column=i,
            padx=6,
            sticky="nsew"
        )

        ctk.CTkLabel(
            box,
            text=text,
            font=("Segoe UI", 13),
            text_color="#BDBDBD"
        ).pack(
            anchor="w",
            padx=14,
            pady=(12, 3)
        )

        value = ctk.CTkLabel(
            box,
            text="--",
            font=("Segoe UI", 24, "bold"),
            text_color="white"
        )

        value.pack(
            anchor="w",
            padx=14,
            pady=(0, 10)
        )

        kpi_labels[text] = value

    fib_gesetzt_frame = ctk.CTkFrame(
        column_frame,
        corner_radius=10,
        fg_color="#252525"
    )

    fib_gesetzt_frame.pack(
        fill="x",
        pady=(0, 14)
    )

    ctk.CTkLabel(
        fib_gesetzt_frame,
        text="Häufigkeiten",
        font=("Segoe UI", 17, "bold")
    ).pack(
        anchor="w",
        padx=16,
        pady=(14, 8)
    )

    fib_gesetzt_table = ctk.CTkFrame(
        fib_gesetzt_frame,
        fg_color="transparent"
    )

    fib_gesetzt_table.pack(
        fill="x",
        padx=16,
        pady=(0, 14)
    )

    quoten_frame = ctk.CTkFrame(
        column_frame,
        corner_radius=10,
        fg_color="#252525"
    )

    quoten_frame.pack(
        fill="x",
        pady=(0, 14)
    )

    gesetzt_label = ctk.CTkLabel(
        quoten_frame,
        text="Gesetzt",
        font=("Segoe UI", 17, "bold")
    )

    gesetzt_label.pack(
        anchor="w",
        padx=16,
        pady=(14, 8)
    )

    gesetzt_table = ctk.CTkFrame(
        quoten_frame,
        fg_color="transparent"
    )

    gesetzt_table.pack(
        fill="x",
        padx=16,
        pady=(0, 10)
    )

    gelaufen_label = ctk.CTkLabel(
        quoten_frame,
        text="Gelaufen",
        font=("Segoe UI", 17, "bold")
    )

    gelaufen_label.pack(
        anchor="w",
        padx=16,
        pady=(10, 8)
    )

    gelaufen_table = ctk.CTkFrame(
        quoten_frame,
        fg_color="transparent"
    )

    gelaufen_table.pack(
        fill="x",
        padx=16,
        pady=(0, 14)
    )

    weiterlauf_frame = ctk.CTkFrame(
        column_frame,
        corner_radius=10,
        fg_color="#252525"
    )

    weiterlauf_frame.pack(
        fill="x",
        pady=(0, 14)
    )

    ctk.CTkLabel(
        weiterlauf_frame,
        text="Weiterlauf",
        font=("Segoe UI", 17, "bold")
    ).pack(
        anchor="w",
        padx=16,
        pady=(14, 8)
    )

    weiterlauf_table = ctk.CTkFrame(
        weiterlauf_frame,
        fg_color="transparent"
    )

    weiterlauf_table.pack(
        fill="x",
        padx=16,
        pady=(0, 14)
    )

    weiter12_table = ctk.CTkFrame(
        weiterlauf_table,
        fg_color="transparent"
    )
    weiter12_table.pack(fill="x")

    weiter13_table = ctk.CTkFrame(
        weiterlauf_table,
        fg_color="transparent"
    )
    weiter13_table.pack(fill="x")

    weiter23_table = ctk.CTkFrame(
        weiterlauf_table,
        fg_color="transparent"
    )
    weiter23_table.pack(fill="x")

    return {
        "frame": column_frame,
        "dropdown": dropdown,
        "kpi_labels": kpi_labels,
        "fib_gesetzt_table": fib_gesetzt_table,
        "gesetzt_table": gesetzt_table,
        "gelaufen_table": gelaufen_table,
        "weiter12_table": weiter12_table,
        "weiter13_table": weiter13_table,
        "weiter23_table": weiter23_table,
    }


fib_side_widgets["left"] = create_fib_column(fib_columns, 0, "ins")
fib_side_widgets["right"] = create_fib_column(fib_columns, 1, "ins")


def clear_table(parent):
    for widget in parent.winfo_children():
        widget.destroy()


def create_table_header(parent, columns):
    header = ctk.CTkFrame(
        parent,
        fg_color="#252525",
        height=35
    )

    header.pack(
        fill="x",
        pady=(10,5)
    )

    header.pack_propagate(False)

    for i, col in enumerate(columns):

        header.grid_columnconfigure(
            i,
            weight=1
        )

        ctk.CTkLabel(
            header,
            text=col,
            anchor="center",
            font=("Segoe UI",12,"bold")
        ).grid(
            row=0,
            column=i,
            sticky="ew",
            padx=5
        )

    return header

def add_row(parent, values, pady=2):
    row = ctk.CTkFrame(
        parent,
        fg_color="transparent"
    )

    row.pack(
        fill="x",
        pady=pady
    )

    for i, value in enumerate(values):

        row.grid_columnconfigure(
            i,
            weight=1
        )

        ctk.CTkLabel(
            row,
            text=str(value),
            anchor="center",
            font=("Segoe UI",13)
        ).grid(
            row=0,
            column=i,
            sticky="ew",
            padx=5
        )


############################################################
# WEITERLAUF + 95%-CI (umgezogen aus dem KPI-Tab, siehe Spezifikation
# Abschnitt H) - ergaenzt die Seite, aendert nichts an den bestehenden
# Häufigkeiten/Gesetzt/Gelaufen-Tabellen.
############################################################

ctk.CTkLabel(
    fib_stats_page,
    text="Weiterlauf (95%-CI)",
    font=("Segoe UI", 20, "bold")
).pack(anchor="w", padx=20, pady=(10, 8))

weiterlauf_ci_frame = ctk.CTkFrame(fib_stats_page, fg_color="#252525", corner_radius=12)
weiterlauf_ci_frame.pack(fill="x", padx=20, pady=(0, 20))

weiterlauf_ci_table = ctk.CTkFrame(weiterlauf_ci_frame, fg_color="transparent")
weiterlauf_ci_table.pack(fill="x", padx=15, pady=15)


def _build_weiterlauf_ci_header():
    create_table_header(weiterlauf_ci_table, ["Kennzahl", "N", "Anteil", "95% CI"])


_build_weiterlauf_ci_header()


def refresh_weiterlauf_ci(csv_path):
    clear_table(weiterlauf_ci_table)
    _build_weiterlauf_ci_header()
    ergebnisse = compute_weiterlauf_ci_results(csv_path)
    for label, key in [("1 → 2", "1->2"), ("1 → 3", "1->3"), ("2 → 3", "2->3")]:
        row = ergebnisse[key]
        if row["n"] == 0:
            anteil_text, ci_text = "-", "-"
        else:
            anteil_text = f"{row['anteil']*100:.1f}%"
            ci_text = f"{row['ci_lower']*100:.1f}–{row['ci_upper']*100:.1f}%"
        add_row(weiterlauf_ci_table, [label, row["n"], anteil_text, ci_text])


############################################################
# UPDATE FIB SIDE
############################################################

def update_fib_side(side, results):

    widgets = fib_side_widgets.get(side)

    print(f"FIB {side.upper()} UPDATE START: widgets={'yes' if widgets else 'no'}, results_keys={list(results.keys()) if isinstance(results, dict) else 'none'}")

    if not widgets:
        print(f"FIB {side.upper()}: Keine Widgets gefunden")
        return

    if not results or not isinstance(results, dict):
        print(f"FIB {side.upper()}: Keine gültigen Ergebnisse")
        return

    required_keys = ["weiterlauf", "kombinationen", "fib_stats", "trades", "fibs"]
    missing = [k for k in required_keys if k not in results]
    if missing:
        print(f"FIB {side.upper()}: Fehlende Keys: {missing}")
        return

    clear_table(widgets["fib_gesetzt_table"])
    clear_table(widgets["gesetzt_table"])
    clear_table(widgets["gelaufen_table"])
    clear_table(widgets["weiter12_table"])
    clear_table(widgets["weiter13_table"])
    clear_table(widgets["weiter23_table"])

    create_table_header(
        widgets["fib_gesetzt_table"],
        ["FIB", "Anzahl", "%"]
    )

    create_table_header(
        widgets["gesetzt_table"],
        ["FIB", "Anzahl", "%"]
    )

    create_table_header(
        widgets["gelaufen_table"],
        ["FIB", "Anzahl", "%"]
    )

    create_table_header(
        widgets["weiter12_table"],
        ["Route", "Anzahl", "%"]
    )

    create_table_header(
        widgets["weiter13_table"],
        ["Route", "Anzahl", "%"]
    )

    create_table_header(
        widgets["weiter23_table"],
        ["Route", "Anzahl", "%"]
    )

    w = results["weiterlauf"]

    add_row(
        widgets["weiter12_table"],
        (
            "1 -> 2",
            w["1_auf_2"]["anzahl"],
            f'{w["1_auf_2"]["prozent"]:.1f} %'
        ),
        pady=2
    )

    add_row(
        widgets["weiter13_table"],
        (
            "1 -> 3",
            w["1_auf_3"]["anzahl"],
            f'{w["1_auf_3"]["prozent"]:.1f} %'
        ),
        pady=2
    )

    add_row(
        widgets["weiter23_table"],
        (
            "2 -> 3",
            w["2_auf_3"]["anzahl"],
            f'{w["2_auf_3"]["prozent"]:.1f} %'
        ),
        pady=2
    )

    kombis = results["kombinationen"]
    gesetzt_stats = results["fib_stats"]["gesetzt"]
    gelaufen_stats = results["fib_stats"]["gelaufen"]

    trades = results.get("trades", [])
    fibs = results.get("fibs", [])

    gesetzt_winrate = {}
    gelaufen_winrate = {}

    for fib_obj in fibs:

        if fib_obj is None:
            continue

        r = fib_obj.get("r", 0)
        gesetzt = fib_obj.get("gesetzt")
        geworden = fib_obj.get("geworden")

        if gesetzt is not None:

            if gesetzt not in gesetzt_winrate:
                gesetzt_winrate[gesetzt] = {"wins": 0, "total": 0}

            gesetzt_winrate[gesetzt]["total"] += 1

            if r > 0:
                gesetzt_winrate[gesetzt]["wins"] += 1

        if geworden is not None:

            if geworden not in gelaufen_winrate:
                gelaufen_winrate[geworden] = {"wins": 0, "total": 0}

            gelaufen_winrate[geworden]["total"] += 1

            if r > 0:
                gelaufen_winrate[geworden]["wins"] += 1

    def calc_winrate(data):
        if data["total"] == 0:
            return 0.0
        return data["wins"] / data["total"] * 100

    for route, daten in kombis.items():

        add_row(
            widgets["fib_gesetzt_table"],
            (
                route,
                daten["anzahl"],
                f'{daten["quote"]:.1f} %'
            ),
            pady=2
        )

    for fib, daten in gesetzt_stats.items():

        add_row(
            widgets["gesetzt_table"],
            (
                fib,
                daten["anzahl"],
                f'{daten["prozent"]:.1f} %'
            ),
            pady=2
        )

    for fib, daten in gelaufen_stats.items():

        add_row(
            widgets["gelaufen_table"],
            (
                fib,
                daten["anzahl"],
                f'{daten["prozent"]:.1f} %'
            ),
            pady=2
        )

    print(f"FIB {side.upper()} UPDATE ENDE")
############################################################
# DEFINITIONS PAGE
############################################################

definitions_page = ctk.CTkScrollableFrame(content)

ctk.CTkLabel(
    definitions_page,
    text="Definitionen",
    font=("Segoe UI", 28, "bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20,10)
)

############################################################
# PROFIT FACTOR
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Profit Factor",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(
    anchor="w",
    padx=20,
    pady=(20,5)
)

ctk.CTkLabel(
    definitions_page,
    text="""Misst das Verhältnis aller Gewinne zu allen Verlusten.
(Bruttogewinn / Bruttoverlust)

Int.:
> 2,0    Sehr profitabel
1,0–2,0  Profitabel
< 1,0    Unprofitabel""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(
    fill="x",
    padx=20
)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(
    fill="x",
    padx=20,
    pady=15
)

############################################################
# SHARPE RATIO
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Sharpe Ratio",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Misst die Rendite im Verhältnis zum eingegangenen Risiko.
((Ø Rendite − risikofreier Zins) / Standardabweichung)

Int.:
> 2,0    Sehr gut
1,0–2,0  Gut
0–1,0    Schwach
< 0      Negativ""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)






############################################################
# EXPECTANCY
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Expectancy",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Zeigt den durchschnittlich erwarteten Gewinn oder Verlust pro Trade.
    ((Winrate × Ø Gewinn) − (Lossrate × Ø Verlust))

Int.:
> 0      Profitabel
= 0      Break-even
< 0      Unprofitabel""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)

############################################################
# RISK OF RUIN
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Risk of Ruin",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Gibt die Wahrscheinlichkeit an, ein definiertes Verlustniveau zu erreichen.
(Berechnung aus Winrate, Chance-Risiko-Verhältnis und Risiko pro Trade)

Hinweis:
Das Verlustniveau ist frei wählbar (z. B. 10 % bei einer Prop Firm oder 100 % beim Totalverlust).

Int.:
< 1 %    Sehr gering
1–5 %    Akzeptabel
> 5 %    Erhöhtes Risiko""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)

############################################################
# EQUITY (FEST)
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Equity (Festes Risiko)",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
        definitions_page,
        text="""Die Positionsgröße bleibt bei jedem Trade gleich.
    (Festes Risiko pro Trade)

    Lineares Wachstum""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)

############################################################
# EQUITY (DYNAMISCH)
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Equity (Dynamisches Risiko)",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Die Positionsgröße passt sich nach jedem Trade dem aktuellen Kontostand an.
    (Risiko in % des aktuellen Kapitals)

    Exponentielles Wachstum""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)


############################################################
# MAX DD
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Max DD (KPI-TAB)",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Zeigt den größten prozentualen Rückgang des Kapitals
vom bisherigen Höchststand bis zum tiefsten Punkt.

Der Wert zeigt damit die stärkste Drawdown-Phase innerhalb
der ausgewerteten Trades.

Berechnung:
Der aktuelle Kontostand wird fortlaufend mit dem bisherigen
Höchststand verglichen. Der größte daraus entstehende
prozentuale Rückgang ist der Max DD.

Interpretation:
Je niedriger der Wert, desto geringer war der maximale
Kapitalrückgang.""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)


############################################################
# AVG DD
############################################################

ctk.CTkLabel(
    definitions_page,
    text="Avg DD (KPI-TAB)",
    font=("Segoe UI",20,"bold"),
    text_color="#3B82F6"
).pack(anchor="w", padx=20, pady=(20,5))

ctk.CTkLabel(
    definitions_page,
    text="""Zeigt den durchschnittlichen maximalen Drawdown
über alle erkannten Drawdown-Phasen.

Für jede Drawdown-Phase wird der tiefste Punkt ermittelt.
Anschließend werden die maximalen Drawdowns aller Phasen
gemittelt.

Für jede einzelne Drawdown-Phase wird nur der jeweils
tiefste Punkt dieser Phase genommen. Anschließend werden
diese maximalen Drawdowns aller Phasen miteinander
gemittelt.

Interpretation:
Ein niedriger Avg DD bedeutet, dass die Drawdown-Phasen
im Durchschnitt weniger stark ausfallen.""",
    justify="left",
    anchor="w",
    wraplength=900
).pack(fill="x", padx=20)

ctk.CTkFrame(
    definitions_page,
    height=1
).pack(fill="x", padx=20, pady=15)


# ==========================================================
# FUND STATISTIKEN PAGE
# ==========================================================

fund_stats_page = ctk.CTkScrollableFrame(
    content,
    fg_color="#1e1e1e"
)

ctk.CTkLabel(
    fund_stats_page,
    text="Fund Statistiken",
    font=("Segoe UI", 28, "bold")
).pack(
    anchor="w",
    padx=20,
    pady=(20,10)
)

fund_table_frame = ctk.CTkFrame(
    fund_stats_page,
    fg_color="#252525",
    corner_radius=12
)

fund_table_frame.pack(
    fill="x",
    padx=20,
    pady=(0, 20)
)

FUND_CATEGORY_COLORS = {
    "Hellgrün 1": "#22C55E",
    "Dunkelgrün 1": "#15803D",
    "Hellgrün 2": "#22C55E",
    "Dunkelgrün 2": "#15803D",
    "Rot": "#EF4444",
    "Braun": "#A16207",
    "Gelb": "#EAB308",
    "Orange": "#F97316",
    "Lila": "#A855F7",
    "Blau": "#3B82F6",
    "Weiß": "#E5E7EB",
}

fund_widgets = {}

header_font = ("Segoe UI", 12, "bold")
row_font = ("Segoe UI", 11)
summary_font = ("Segoe UI", 12, "bold")

header = ctk.CTkFrame(
    fund_table_frame,
    fg_color="#1a1a1a",
    height=36
)

header.pack(
    fill="x",
    pady=(12, 0)
)

header.pack_propagate(False)

label_header = ctk.CTkLabel(
    header,
    text="Kategorie",
    font=header_font,
    text_color="#BDBDBD",
    anchor="w"
)

label_header.grid(
    row=0,
    column=0,
    sticky="w",
    padx=(14, 10)
)

for col, category in enumerate(FUND_CATEGORIES, start=1):

    header.grid_columnconfigure(col, weight=1)

    color = FUND_CATEGORY_COLORS.get(category, "#E5E7EB")

    ctk.CTkLabel(
        header,
        text=category,
        font=header_font,
        text_color=color,
        anchor="center"
    ).grid(
        row=0,
        column=col,
        sticky="ew",
        padx=4
    )

rows_config = [
    ("WR", "wr", "{:.1f}%"),
    ("Trades", "trades", "{:.0f}"),
    ("Ø/Jahr", "avg_trades_per_year", "{:.1f}"),
]

for row_idx, (row_label, key, fmt) in enumerate(rows_config, start=1):

    row_frame = ctk.CTkFrame(
        fund_table_frame,
        fg_color="transparent",
        height=32
    )

    row_frame.pack(
        fill="x",
        pady=(0, 0)
    )

    row_frame.pack_propagate(False)

    ctk.CTkLabel(
        row_frame,
        text=row_label,
        font=row_font,
        text_color="#BDBDBD",
        anchor="w"
    ).grid(
        row=0,
        column=0,
        sticky="w",
        padx=(14, 10)
    )

    category_values = {}

    for col, category in enumerate(FUND_CATEGORIES, start=1):

        row_frame.grid_columnconfigure(col, weight=1)

        value_label = ctk.CTkLabel(
            row_frame,
            text="--",
            font=row_font,
            text_color="white",
            anchor="center"
        )

        value_label.grid(
            row=0,
            column=col,
            sticky="ew",
            padx=4
        )

        category_values[category] = value_label

    fund_widgets[key] = category_values


fund_group_summaries = ctk.CTkFrame(
    fund_stats_page,
    fg_color="transparent"
)

fund_group_summaries.pack(
    fill="x",
    padx=20,
    pady=(0, 20)
)

fund_group_summaries.grid_columnconfigure((0, 1, 2), weight=1)

FUND_GROUP_CONFIGS = [
    ("Fund 0,5", ["Hellgrün 1", "Dunkelgrün 1", "Hellgrün 2", "Dunkelgrün 2", "Rot", "Braun", "Gelb"], "#6B7280"),
    ("Orange + Lila", ["Orange", "Lila"], "#F97316"),
    ("Blau + Weiß", ["Blau", "Weiß"], "#3B82F6"),
]

fund_group_widgets = {}

for col, (group_name, categories, color) in enumerate(FUND_GROUP_CONFIGS):

    group_frame = ctk.CTkFrame(
        fund_group_summaries,
        corner_radius=12,
        fg_color="#252525"
    )

    group_frame.grid(
        row=0,
        column=col,
        padx=6,
        sticky="nsew"
    )

    ctk.CTkLabel(
        group_frame,
        text=group_name,
        font=("Segoe UI", 13, "bold"),
        text_color=color
    ).pack(
        anchor="w",
        padx=14,
        pady=(14, 10)
    )

    group_widgets = {}

    for row_label, key, fmt in rows_config:

        row_frame = ctk.CTkFrame(
            group_frame,
            fg_color="transparent",
            height=30
        )

        row_frame.pack(
            fill="x",
            pady=(0, 0)
        )

        row_frame.pack_propagate(False)

        ctk.CTkLabel(
            row_frame,
            text=row_label,
            font=("Segoe UI", 11),
            text_color="#BDBDBD",
            anchor="w"
        ).pack(
            side="left",
            padx=(14, 10)
        )

        value_label = ctk.CTkLabel(
            row_frame,
            text="--",
            font=("Segoe UI", 11, "bold"),
            text_color="white",
            anchor="e"
        )

        value_label.pack(
            side="right",
            padx=14
        )

        group_widgets[key] = value_label

    fund_group_widgets[group_name] = group_widgets


# ==========================================================
# NEUE TABELLEN: Fund Bias x Fib Weiterlauf, Fund Bias x Fib-Verteilung
# (Spezifikation Abschnitt F/I) - Fund-Bias-Kategorie als ZEILE, die
# Kennzahlen waagerecht daneben (umgekehrte Ausrichtung zur Tabelle
# oben, siehe Chat).
# ==========================================================

def _build_horizontal_fund_table(parent, title, spalten):
    """spalten: Liste von (label, dict_key) Tupeln."""
    ctk.CTkLabel(
        parent, text=title, font=("Segoe UI", 16, "bold")
    ).pack(anchor="w", padx=20, pady=(20, 8))

    table_frame = ctk.CTkFrame(parent, fg_color="#252525", corner_radius=12)
    table_frame.pack(fill="x", padx=20, pady=(0, 20))

    header = ctk.CTkFrame(table_frame, fg_color="#1a1a1a", height=32)
    header.pack(fill="x")
    header.pack_propagate(False)
    ctk.CTkLabel(
        header, text="Fund Bias", font=("Segoe UI", 12, "bold"),
        text_color="#BDBDBD", anchor="w"
    ).pack(side="left", padx=(14, 10))
    for label, _key in spalten:
        ctk.CTkLabel(
            header, text=label, font=("Segoe UI", 12, "bold"),
            text_color="#BDBDBD", anchor="center"
        ).pack(side="left", expand=True, fill="x", padx=4)

    row_widgets = {}
    for kategorie in FUND_CATEGORIES + ["Alle"]:
        row = ctk.CTkFrame(table_frame, fg_color="transparent", height=30)
        row.pack(fill="x")
        row.pack_propagate(False)
        farbe = FUND_CATEGORY_COLORS.get(kategorie, "#E5E7EB")
        ctk.CTkLabel(
            row, text=kategorie, font=("Segoe UI", 11),
            text_color=farbe, anchor="w"
        ).pack(side="left", padx=(14, 10))
        werte = {}
        for label, key in spalten:
            wert_label = ctk.CTkLabel(
                row, text="--", font=("Segoe UI", 11),
                text_color="white", anchor="center"
            )
            wert_label.pack(side="left", expand=True, fill="x", padx=4)
            werte[key] = wert_label
        row_widgets[kategorie] = werte

    return row_widgets


fund_weiterlauf_widgets = _build_horizontal_fund_table(
    fund_stats_page,
    "Fund Bias × Fib Weiterlauf",
    [
        ("N Fib 1", "n_fib1"), ("Fib 1→2", "fib1_2"), ("Fib 1→3", "fib1_3"),
        ("N Fib 2", "n_fib2"), ("Fib 2→3", "fib2_3"),
    ],
)

fund_n123_widgets = _build_horizontal_fund_table(
    fund_stats_page,
    "Fund Bias × Fib-Verteilung",
    [("Fib 1", "n1"), ("Fib 2", "n2"), ("Fib 3", "n3")],
)


# ==========================================================
# BUTTON EVENTS
# ==========================================================

buttons["dashboard"].configure(
    command=lambda:show_page("dashboard")
)

buttons["montecarlo"].configure(
    command=lambda:show_page("montecarlo")
)

buttons["fib_stats"].configure(
    command=lambda:show_page("fib_stats")
)

buttons["fund_stats"].configure(
    command=lambda:show_page("fund_stats")
)

buttons["settings"].configure(
    command=lambda:show_page("settings")
)




############################################################
# SHOW FIB STATISTIKEN
############################################################

def show_fib_stats():

    global current_page

    hide_all_pages()

    fib_stats_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "fib_stats"


############################################################
# SHOW FUND STATISTIKEN
############################################################

def show_fund_stats():

    global current_page

    hide_all_pages()

    fund_stats_page.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    current_page = "fund_stats"


# ==========================================================
# START
# ==========================================================

def close_app():
    global app

    try:
        app.quit()
    except Exception:
        pass

    try:
        app.destroy()
    except Exception:
        pass


app.protocol(
    "WM_DELETE_WINDOW",
    close_app
)


print("VOR MAINLOOP")
print("CONTENT SIZE:",
      content.winfo_width(),
      content.winfo_height())

print("KPI EXIST:",
      kpi_view.page.winfo_exists())

app.mainloop()

print("NACH MAINLOOP")