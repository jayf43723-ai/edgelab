import pandas as pd
import statistics
import random
import math
import matplotlib.pyplot as plt
import os

print("ENGINE:", os.path.abspath(__file__))

print("interactive:", plt.isinteractive())
from collections import Counter
from matplotlib.widgets import RadioButtons, Slider


# ==========================================================
# CSV EINLESEN
# ==========================================================

def lade_trades(datei):

    try:

        return pd.read_csv(

            datei,

            header=None,

            encoding="utf-8"

        )

    except UnicodeDecodeError:

        return pd.read_csv(

            datei,

            header=None,

            encoding="cp1252"

        )


# ==========================================================
# FIB-SPALTEN EINLESEN
# ==========================================================

def lade_fibs(df):
    print("LADE FIBS GESTARTET")

    fibs = []

    for wert in df.iloc[:, 1]:

        if pd.isna(wert):
            fibs.append(None)
            continue

        wert = str(wert).strip()

        if wert in ["", "-", "nan", "None"]:
            fibs.append(None)
            continue

        wert = wert.replace(" ", "")

        if "." in wert:
            wert = wert.replace(".", ",")

        if "," not in wert:
            fibs.append(None)
            continue

        teile = wert.split(",")

        try:
            fibs.append(
                {
                    "gesetzt": int(teile[0]),
                    "geworden": int(teile[1])
                }
            )

        except:
            fibs.append(None)

    return fibs

# ==========================================================
# FIB-HÄUFIGKEITEN
# ==========================================================

def fib_haeufigkeiten(fibs):

    gesetzt = Counter()
    gelaufen = Counter()

    for fib in fibs:

        if fib is None:
            continue

        gesetzt[fib["gesetzt"]] += 1
        gelaufen[fib["geworden"]] += 1

    gesamt = sum(gesetzt.values())

    return {

        "gesetzt": {

            f"FIB {i}": {

                "anzahl": gesetzt[i],
                "prozent": gesetzt[i] / gesamt * 100 if gesamt else 0

            }

            for i in (1,2,3)

        },

        "gelaufen": {

            f"FIB {i}": {

                "anzahl": gelaufen[i],
                "prozent": gelaufen[i] / gesamt * 100 if gesamt else 0

            }

            for i in (1,2,3)

        }

    }
# ==========================================================
# FIB-KOMBINATIONEN (1,1 / 2,3 / ...)
# ==========================================================

from collections import Counter

def fib_kombinationen(fibs):

    kombis = Counter()

    fib_gesetzt = Counter()
    fib_gelaufen = Counter()

    ##################################################
    # ALLE FIBS DURCHGEHEN
    ##################################################

    for fib in fibs:

        if fib is None:
            continue

        gesetzt = str(fib["gesetzt"])
        gelaufen = str(fib["geworden"])

        kombis[f"{gesetzt},{gelaufen}"] += 1

        fib_gesetzt[gesetzt] += 1
        fib_gelaufen[gelaufen] += 1

    ##################################################
    # GESAMT
    ##################################################

    gesamt = len([f for f in fibs if f is not None])

    ##################################################
    # KOMBINATIONEN
    ##################################################

    kombinationen = {}

    for g in ("1", "2", "3"):

        for l in ("1", "2", "3"):

            key = f"{g},{l}"

            kombinationen[key] = {

                "anzahl": kombis[key],

                "quote": (
                    kombis[key] / gesamt * 100
                    if gesamt else 0
                )
            }

    ##################################################
    # FIB GESETZT
    ##################################################

    gesetzt = {}

    for g in ("1", "2", "3"):

        gesetzt[f"FIB {g}"] = {

            "anzahl": fib_gesetzt[g],

            "prozent": (
                fib_gesetzt[g] / gesamt * 100
                if gesamt else 0
            )
        }

    ##################################################
    # FIB GELAUFEN
    ##################################################

    gelaufen = {}

    for l in ("1", "2", "3"):

        gelaufen[f"FIB {l}"] = {

            "anzahl": fib_gelaufen[l],

            "prozent": (
                fib_gelaufen[l] / gesamt * 100
                if gesamt else 0
            )
        }

    ##################################################
    # RETURN
    ##################################################

    return {

        "kombinationen": kombinationen,

        "gesetzt": gesetzt,

        "gelaufen": gelaufen

    }


# ==========================================================
# KPI-GRUPPEN – TATSÄCHLICHE CSV-BASIS
# ==========================================================

def kpi_fib_basis(fibs):
    """
    Erstellt die tatsächliche Basis für die KPI-Analyse.

    Es werden ausschließlich die vorhandenen Fib-Kombinationen
    aus der CSV verwendet.

    Beispiel:

        90x 1,1
        10x 3,3

    bedeutet auch tatsächlich:
        90 Trades aus der Gruppe 1,1
        10 Trades aus der Gruppe 3,3

    Es werden hier keine Trades erzeugt, hochgerechnet
    oder künstlich gleichmäßig verteilt.
    """

    basis = Counter()

    for fib in fibs:

        if fib is None:
            continue

        gesetzt = fib.get("gesetzt")
        geworden = fib.get("geworden")

        if gesetzt is None or geworden is None:
            continue

        key = f"{gesetzt},{geworden}"

        basis[key] += 1

    return basis

# ==========================================================
# KPI-GRUPPEN – VERFÜGBARE GEWINNER
# ==========================================================
def kpi_verfuegbare_gruppen(basis):
    return {
        "2_auf_1": basis.get("2,2", 0),
        "2_auf_x": basis.get("2,3", 0),
        "3_auf_1": basis.get("3,3", 0),
        "3_auf_2": basis.get("3,3", 0)
    }

# ==========================================================
# KPI – AUFTEILUNG 3,1 / 3,2
# ==========================================================

def kpi_aufteilung_31_32(
    anzahl_33,
    anteil_31=0.5
):
    """
    Teilt die tatsächlich vorhandenen 3,3-Trades
    auf 3 → 1 und 3 → 2 auf.

    anteil_31:
        0.5 = 50 % für 3 → 1
        0.6 = 60 % für 3 → 1
        0.4 = 40 % für 3 → 1

    Der Rest geht automatisch an 3 → 2.

    Es werden niemals mehr Trades erzeugt,
    als tatsächlich in der 3,3-Gruppe vorhanden sind.
    """

    try:
        anzahl_33 = int(anzahl_33)
        anteil_31 = float(anteil_31)

    except (TypeError, ValueError):

        return {
            "3_auf_1": 0,
            "3_auf_2": 0
        }

    if anzahl_33 <= 0:

        return {
            "3_auf_1": 0,
            "3_auf_2": 0
        }

    # Anteil begrenzen: 0 % bis 100 %
    anteil_31 = max(
        0.0,
        min(1.0, anteil_31)
    )

    anteil_32 = 1.0 - anteil_31

    anzahl_31 = int(
        round(
            anzahl_33 * anteil_31
        )
    )

    anzahl_32 = (
        anzahl_33
        - anzahl_31
    )

    # Ergebnis einmal erzeugen
    aufteilung = {
        "3_auf_1": anzahl_31,
        "3_auf_2": anzahl_32
    }
    
    # DEBUG
    print("========== 3,3 AUFTEILUNG ==========")
    print("3,3 GESAMT:", anzahl_33)
    print("ANTEIL 3->1:", anteil_31)
    print("ANTEIL 3->2:", anteil_32)
    print("3->1:", aufteilung["3_auf_1"])
    print("3->2:", aufteilung["3_auf_2"])
    print("SUMME:", aufteilung["3_auf_1"] + aufteilung["3_auf_2"])

    return aufteilung

# ==========================================================
# KPI – GEWINNER ZU BE
# ==========================================================

def kpi_ersetze_gewinner(
    anzahl_gewinner,
    veraenderung_prozent,
    gewichtung=1.0
):

    try:
        anzahl_gewinner = int(anzahl_gewinner)
        veraenderung_prozent = float(veraenderung_prozent)
        gewichtung = float(gewichtung)
    except (TypeError, ValueError):
        return 0

    if anzahl_gewinner <= 0:
        return 0

    if veraenderung_prozent <= 0:
        return 0

    if gewichtung <= 0:
        return 0

    anteil = veraenderung_prozent / 100.0 * gewichtung
    anteil = min(anteil, 1.0)

    ersetzt = int(
        round(
            anzahl_gewinner * anteil
        )
    )

    ersetzt = min(
        ersetzt,
        anzahl_gewinner
    )

    print(
        "ERSETZUNG:",
        "Gewinner =", anzahl_gewinner,
        "| Prozent =", veraenderung_prozent,
        "| Anteil =", anteil,
        "| Ergebnis =", ersetzt
    )

    return ersetzt

# ==========================================================
# KPI – ERSETZUNGEN FÜR EINE TABELLENZEILE
# ==========================================================

def kpi_standard_gewichtung():
    return {
        "21": 1.0,
        "2x": 1.0,
        "31": 1.0,
        "32": 1.0,
        "33": 1.0
    }


def kpi_berechne_ersetzungen(
    basis,
    veraenderung_prozent,
    anteil_31=0.5,
    gewichtung=None
):
    if gewichtung is None:
        gewichtung = kpi_standard_gewichtung()

    w_21 = float(gewichtung.get("21", 1.0))
    w_2x = float(gewichtung.get("2x", 1.0))
    w_31 = float(gewichtung.get("31", 1.0))
    w_32 = float(gewichtung.get("32", 1.0))
    w_33 = float(gewichtung.get("33", 1.0))

    print("\n========================================")
    print("KPI BERECHNE ERSETZUNGEN")
    print("BASIS:", basis)
    print("VERÄNDERUNG:", veraenderung_prozent)
    print("ANTEIL 3->1:", anteil_31)
    print("GEWICHTUNG:", gewichtung)
    print("========================================")

    gruppen = kpi_verfuegbare_gruppen(basis)

    print("VERFÜGBARE GRUPPEN:")
    print(gruppen)

    aufteilung = kpi_aufteilung_31_32(
        gruppen["3_auf_1"],
        anteil_31
    )

    print("3er AUFTEILUNG:")
    print(aufteilung)

    # 2→1 und 2→x bleiben getrennte Gruppen.
    # 2,2 + 2,3 = allgemeine Fib-2-Gewinner (2,x)
    # 2,1 = eigene KPI-Gruppe
    ersetzt_21 = (
        kpi_ersetze_gewinner(
            basis.get("2,1", 0),
            veraenderung_prozent,
            w_21
        )
        + kpi_ersetze_gewinner(
            gruppen["2_auf_1"],
            veraenderung_prozent,
            w_2x
        )
    )

    # 3,3 bestimmt die Auswahl aus der Originalgruppe.
    # 3,1 / 3,2 steuern danach die jeweilige Teilgruppe.
    ersetzt_31 = kpi_ersetze_gewinner(
        aufteilung["3_auf_1"],
        veraenderung_prozent,
        w_31 * w_33
    )

    ersetzt_32 = kpi_ersetze_gewinner(
        aufteilung["3_auf_2"],
        veraenderung_prozent,
        w_32 * w_33
    )

    ergebnis = {
        "2_auf_1": ersetzt_21,
        "3_auf_1": ersetzt_31,
        "3_auf_2": ersetzt_32
    }

    print("========================================")
    print("ERSETZUNGEN FINAL:")
    print(ergebnis)
    print("========================================\n")

    return ergebnis

# ==========================================================
# KPI – ERSETZUNGEN AUF TRADE-EBENE
# ==========================================================

def kpi_markiere_ersetzte_trades(trades, ersetzungen):

    neue_trades = [dict(trade) for trade in trades]

    rest_21 = int(ersetzungen.get("2_auf_1", 0))
    rest_31 = int(ersetzungen.get("3_auf_1", 0))
    rest_32 = int(ersetzungen.get("3_auf_2", 0))

    # ==========================================
    # 2 → 1
    # 2,1 und 2,x (2,2 + 2,3) getrennt auswählen
    # ==========================================

    for trade in neue_trades:

        if rest_21 <= 0:
            break

        if trade.get("r", 0) <= 0:
            continue

        if (
            trade.get("fib_gesetzt") == 2
            and trade.get("fib_geworden") in (1, 2, 3)
            and trade.get("ersetzt_durch") is None
        ):
            trade["r"] = 0.0
            trade["ergebnis"] = "BE"
            trade["ersetzt_durch"] = "2_auf_1"

            rest_21 -= 1

    # ==========================================
    # 3 → 1
    # AUS DEN 3,3 TRADES
    # ==========================================

    for trade in neue_trades:

        if rest_31 <= 0:
            break

        if trade.get("r", 0) <= 0:
            continue

        if (
            trade.get("fib_gesetzt") == 3
            and trade.get("fib_geworden") == 3
            and trade.get("ersetzt_durch") is None
        ):
            trade["r"] = 0.0
            trade["ergebnis"] = "BE"
            trade["ersetzt_durch"] = "3_auf_1"

            rest_31 -= 1

    # ==========================================
    # 3 → 2
    # AUCH AUS DEN 3,3 TRADES
    #
    # NICHT fib_geworden == 2 !!!
    # ==========================================

    for trade in neue_trades:

        if rest_32 <= 0:
            break

        if trade.get("r", 0) <= 0:
            continue

        if (
            trade.get("fib_gesetzt") == 3
            and trade.get("fib_geworden") == 3
            and trade.get("ersetzt_durch") is None
        ):
            trade["r"] = 0.0
            trade["ergebnis"] = "BE"
            trade["ersetzt_durch"] = "3_auf_2"

            rest_32 -= 1

    # ==========================================
    # DEBUG
    # ==========================================

    print("MARKIERUNG FERTIG")
    print("2->1 REST:", rest_21)
    print("3->1 REST:", rest_31)
    print("3->2 REST:", rest_32)

    return neue_trades
# ==========================================================
# KPI – EIGENSTÄNDIGES SZENARIO
# ==========================================================

def kpi_szenario(
    
    trades,
    basis,
    veraenderung_prozent,
    anteil_31,
    ziel,
    fibs,
    gewichtung=None
):


    ersetzungen = kpi_berechne_ersetzungen(
        basis,
        veraenderung_prozent,
        anteil_31,
        gewichtung
    )
    print("FIBS DEBUG:")
    print("fibs länge:", len(fibs))
    print("None an positionen:", [
        i for i, fib in enumerate(fibs)
        if fib is None
    ][:20])

    einzel_ersetzung = {
        "2_auf_1": 0,
        "3_auf_1": 0,
        "3_auf_2": 0
    }

    einzel_ersetzung[ziel] = ersetzungen.get(ziel, 0)

    print("====================================")
    print("SZENARIO DEBUG")
    print("ZIEL:", ziel)
    print("VERÄNDERUNG:", veraenderung_prozent)
    print("ERSATZUNGEN GESAMT:", ersetzungen)
    print("DIESES SZENARIO:", einzel_ersetzung)
    print("====================================")

    trade_objekte = []

    for i, trade_r in enumerate(trades):

        fib = fibs[i] if i < len(fibs) else None

        if fib is None:
            trade_objekte.append({
                "r": float(trade_r),
                "fib": None,
                "fib_gesetzt": None,
                "fib_geworden": None
            })

            continue

        trade_objekte.append({
            "r": float(trade_r),
            "fib": f"{fib['gesetzt']},{fib['geworden']}",
            "fib_gesetzt": fib["gesetzt"],
            "fib_geworden": fib["geworden"]
        })

    print("TRADE OBJEKTE TEST:", trade_objekte[:5])
    print("TYPE ERSTER TRADE:", type(trade_objekte[0]) if trade_objekte else None)

    print("========== 2->1 DEBUG ==========")

    if ziel == "2_auf_1":
        passende = [
            t for t in trade_objekte
            if t["fib"] in ("2,2", "2,3")
        ]

        print("2,2 / 2,3 GESAMT:", len(passende))
        print("DAVON GEWINNER:", sum(1 for t in passende if t["r"] > 0))
        print("DAVON VERLUSTE:", sum(1 for t in passende if t["r"] < 0))
        print("DAVON BE:", sum(1 for t in passende if t["r"] == 0))
        print("ERSTE 20:", passende[:20])

    print("\n========== TRADE OBJEKTE KOMPLETT ==========")

    print("TRADES ORIGINAL:", len(trades))
    print("FIBS ORIGINAL:", len(fibs))
    print("TRADE OBJEKTE:", len(trade_objekte))

    print(
        "OHNE FIB:",
        sum(
            1
            for t in trade_objekte
            if t["fib"] is None
        )
    )

    print(
        "MIT FIB:",
        sum(
            1
            for t in trade_objekte
            if t["fib"] is not None
        )
    )

    print("============================================\n")

    print("\n========== 3,3 DEBUG ==========")

    gruppe_33 = [
        t for t in trade_objekte
        if t.get("fib") == "3,3"
    ]

    print("3,3 IN TRADE_OBJEKTE:", len(gruppe_33))

    print(
        "3,3 DAVON GEWINNER:",
        sum(
            1 for t in gruppe_33
            if t.get("r", 0) > 0
        )
    )

    print(
        "3,3 DAVON VERLUSTE:",
        sum(
            1 for t in gruppe_33
            if t.get("r", 0) < 0
        )
    )

    print(
        "3,3 DAVON BE:",
        sum(
            1 for t in gruppe_33
            if t.get("r", 0) == 0
        )
    )

    print("ERSTE 20 x 3,3:")
    for t in gruppe_33[:20]:
        print(t)

    print("================================\n")


    # ==================================================
    # SZENARIO MARKIEREN
    # ==================================================
    print("\n========== ERSETZUNGS-KONTROLLE ==========")

    print("ZIEL:", ziel)
    print("VERÄNDERUNG:", veraenderung_prozent)
    print("GEPLANTE ERSETZUNGEN:", einzel_ersetzung)

    print(
        "GEWINNER VORHER:",
        sum(
            1 for t in trade_objekte
            if t.get("r", 0) > 0
        )
    )

    print(
        "2,2 / 2,3 GEWINNER:",
        sum(
            1
            for t in trade_objekte
            if t.get("r", 0) > 0
            and t.get("fib_gesetzt") == 2
            and t.get("fib_geworden") in (2, 3)
        )
    )

    print(
        "3,3 GEWINNER:",
        sum(
            1
            for t in trade_objekte
            if t.get("r", 0) > 0
            and t.get("fib_gesetzt") == 3
            and t.get("fib_geworden") == 3
        )
    )

    print("\n========== VOR MARKIERUNG FINAL ==========")
    print("ZIEL:", ziel)
    print("EINZEL_ERSETZUNG:", einzel_ersetzung)
    print("2->1:", einzel_ersetzung.get("2_auf_1"))
    print("3->1:", einzel_ersetzung.get("3_auf_1"))
    print("3->2:", einzel_ersetzung.get("3_auf_2"))
    print("==========================================\n")
    szenario = kpi_markiere_ersetzte_trades(
        trade_objekte,
        einzel_ersetzung
    )
    print("\n========== NACH MARKIERUNG KONTROLLE ==========")

    print("ZIEL:", ziel)

    print(
        "BE NACHHER:",
        sum(
            1 for t in szenario
            if t.get("r", 0) == 0
        )
    )

    print(
        "GEWINNER NACHHER:",
        sum(
            1 for t in szenario
            if t.get("r", 0) > 0
        )
    )

    print(
        "VERLUSTE NACHHER:",
        sum(
            1 for t in szenario
            if t.get("r", 0) < 0
        )
    )

    print(
        "GESAMT:",
        len(szenario)
    )

    print("==============================================\n")

    print(
        "SZENARIO ERGEBNIS:",
        ziel,
        "TRADES:",
        len(szenario),
        "R:",
        [t.get("r") for t in szenario[:10]]
    )


    return szenario
# ==========================================================
# KPI – KENNZAHLEN AUS SZENARIO
# ==========================================================

# ==========================================================
# KPI – KENNZAHLEN AUS SZENARIO
# ==========================================================

def kpi_kennzahlen(
    trades,
    risk=1.0,
    verlustniveau=10.0
):
        print(">>> NEUE KPI_KENNZAHLEN WIRD AUSGEFÜHRT <<<")

        if not trades:
            return {
                "trades": 0,
                "wins": 0,
                "losses": 0,
                "be": 0,
                "winrate": 0.0,
                "ev": 0.0,
                "drawdown": 0.0,
                "avg_drawdown": 0.0,
                "max_trades_dd": 0,
                "drawdown_risiko": 0.0,
                "avg_win": 0.0,
            }

        # ==================================================
        # ALLE R-WERTE AUS ALLEN TRADES HOLEN
        # ==================================================

        r_werte = []

        for trade in trades:

            if not isinstance(trade, dict):
                print("WARNUNG: Trade ist kein dict:", trade)
                continue

            try:
                r = float(trade.get("r", 0))
            except (TypeError, ValueError):
                r = 0.0

            r_werte.append(r)
        print("========== ROR TRADE DEBUG ==========")
        print("ERSTE 20 R-WERTE:", r_werte[:20])
        print("MIN R:", min(r_werte))
        print("MAX R:", max(r_werte))
        print("=====================================")
        print("R-WERTE LÄNGE:", len(r_werte))
        print("TRADES LÄNGE:", len(trades))
        print("ERSTE R-WERTE:", r_werte[:10])

        # --------------------------------------------------
        # BASIS-KPIs
        # --------------------------------------------------
        print("========== TRADE KLASSIFIZIERUNG ==========")
        print("POSITIVE:", sum(1 for t in trades if float(t.get("r", 0)) > 0))
        print("NEGATIVE:", sum(1 for t in trades if float(t.get("r", 0)) < 0))
        print("ZERO:", sum(1 for t in trades if float(t.get("r", 0)) == 0))
        print("ERSETZT:", sum(1 for t in trades if t.get("ersetzt_durch") is not None))
        print("===========================================")
        wins = 0
        losses = 0
        be = 0

        for trade in trades:

            try:
                r = float(trade.get("r", 0))
            except (TypeError, ValueError):
                r = 0.0

            fib_geworden = trade.get("fib_geworden")


            # Bereits durch Robustheit ersetzt → BE
            if trade.get("ersetzt_durch") is not None:
                be += 1

            # Jeder positive Trade ist ein WIN.
            elif r > 0:
                wins += 1

            # Negativer Trade = LOSS
            elif r < 0:
                losses += 1

            # R = 0 = BE
            else:
                be += 1

        # --------------------------------------------------
        # WINNER AUFTEILUNG
        # --------------------------------------------------

        fib1_winner_trades = [
            (index, t)
            for index, t in enumerate(trades)
            if t.get("fib_geworden") == 1
            and t.get("r", 0) > 0
        ]

        fib2_winner_trades = [
            (index, t)
            for index, t in enumerate(trades)
            if t.get("fib_geworden") == 2
            and t.get("r", 0) > 0
        ]

        fib3_winner_trades = [
            (index, t)
            for index, t in enumerate(trades)
            if t.get("fib_geworden") == 3
            and t.get("r", 0) > 0
        ]

        winner_ohne_fib_trades = [
            (index, t)
            for index, t in enumerate(trades)
            if t.get("fib_geworden") is None
            and t.get("r", 0) > 0
        ]

        fib1_winner = len(fib1_winner_trades)
        fib2_winner = len(fib2_winner_trades)
        fib3_winner = len(fib3_winner_trades)
        winner_ohne_fib = len(winner_ohne_fib_trades)

        # --------------------------------------------------
        # FIB 3 WINNER DEBUG
        # --------------------------------------------------

        print("========== FIB 3 WINNER KONKRET ==========")
        print("ANZAHL:", len(fib3_winner_trades))

        for index, t in fib3_winner_trades:
            print(
                "INDEX:", index,
                "| R:", t.get("r"),
                "| FIB_GESETZT:", t.get("fib_gesetzt"),
                "| FIB:", t.get("fib"),
                "| FIB_GEWORDEN:", t.get("fib_geworden"),
                "| TRADE:", t
            )

        print("==========================================")

        # --------------------------------------------------
        # WINNER OHNE FIB DEBUG
        # --------------------------------------------------

        print("========== WINNER OHNE FIB KONKRET ==========")
        print("ANZAHL:", len(winner_ohne_fib_trades))

        for index, t in winner_ohne_fib_trades:
            print(
                "INDEX:", index,
                "| R:", t.get("r"),
                "| FIB:", t.get("fib"),
                "| FIB_GESETZT:", t.get("fib_gesetzt"),
                "| FIB_GEWORDEN:", t.get("fib_geworden"),
                "| TRADE:", t
            )

        print("============================================")

        # ==================================================
        # WINNER AUFTEILUNG
        # ==================================================

        print("========== WINNER AUFTEILUNG ==========")

        print("FIB 1 WINNER:", len(fib1_winner_trades))
        print("FIB 2 WINNER:", len(fib2_winner_trades))
        print("FIB 3 WINNER:", len(fib3_winner_trades))
        print("WINNER OHNE FIB:", len(winner_ohne_fib_trades))

        print(
            "WINNER GESAMT:",
            len(fib1_winner_trades)
            + len(fib2_winner_trades)
            + len(fib3_winner_trades)
            + len(winner_ohne_fib_trades)
        )

        print("========================================")

        # --------------------------------------------------
        # WINRATE
        # --------------------------------------------------

        gewertete_trades = wins + losses

        if gewertete_trades > 0:
            winrate = wins / gewertete_trades * 100
        else:
            winrate = 0.0
        
        # --------------------------------------------------
        # EV
        # --------------------------------------------------

        ev = sum(r_werte) / len(r_werte)
        print("========== EV DEBUG ==========")
        print("ANZAHL R-WERTE:", len(r_werte))
        print("SUMME R:", sum(r_werte))
        print("EV:", ev)
        print("==============================")

        # --------------------------------------------------
        # DRAWDOWN
        # --------------------------------------------------

        equity = 1.0
        equity_liste = []

        for r in r_werte:

            equity *= (1 + r)
            equity_liste.append(equity)

        max_dd = 0.0
        high = equity_liste[0] if equity_liste else 1.0
        drawdowns = []

        for eq in equity_liste:

            if eq > high:
                high = eq

            dd = (
                (eq - high) / high
                if high
                else 0.0
            )

            if dd < 0:

                drawdowns.append(dd)

            if dd < max_dd:
                max_dd = dd

        avg_dd = (
            sum(drawdowns) / len(drawdowns)
            if drawdowns
            else 0.0
        )

        print("========== KPI KENNZAHLEN DEBUG ==========")
        print("ANZAHL TRADES:", len(r_werte))
        print("WINS:", wins)
        print("LOSSES:", losses)
        print("WINRATE:", winrate)
        print("EV:", sum(r_werte) / len(r_werte) if r_werte else 0.0)
        print("MAX DD:", abs(max_dd))
        print("AVG DD:", abs(avg_dd))
        print("==========================================")

        avg_win = durchschnitt_gewinner(trades)

        ror = risk_of_ruin_fest(
            trades,
            risiko_pro_trade=risk,
            verlustniveau=verlustniveau,
            trades_anzahl=len(r_werte),
            simulationen=100000
        )

        kpi = {
            "trades": len(r_werte),
            "wins": wins,
            "losses": losses,
            "be": be,
            "winrate": winrate,
            "ev": sum(r_werte) / len(r_werte) if r_werte else 0.0,
            "drawdown": abs(max_dd),
            "avg_drawdown": abs(avg_dd),
            "avg_dd_trades": 0,
            "max_trades_dd": 0,
            "risk_of_ruin": ror,
            "drawdown_risiko": 0.0,
            "avg_win": avg_win,
        }

        return kpi


# ==========================================================
# KPI – KOMPLETTES SZENARIO BERECHNEN
# ==========================================================

def kpi_szenario_kennzahlen(
    trades,
    basis,
    veraenderung_prozent,
    anteil_31,
    ziel,
    fibs,
    gewichtung=None
):

    szenario = kpi_szenario(
        trades,
        basis,
        veraenderung_prozent,
        anteil_31,
        ziel,
        fibs,
        gewichtung
    )

    kennzahlen = kpi_kennzahlen(
        szenario
    )

    ersetzungen = kpi_berechne_ersetzungen(
        basis,
        veraenderung_prozent,
        anteil_31,
        gewichtung
    )

    einzel_ersetzung = {
        "2_auf_1": 0,
        "3_auf_1": 0,
        "3_auf_2": 0
    }

    einzel_ersetzung[ziel] = ersetzungen.get(
        ziel,
        0
    )

    return {
        "ziel": ziel,
        "veraenderung": veraenderung_prozent,
        "anteil_31": anteil_31,

        "ersetzungen": einzel_ersetzung,

        "kennzahlen": kennzahlen,

        "trades": szenario
    }
# ==========================================================
# KPI – ROBUSTHEITSTABELLE ERZEUGEN
# ==========================================================


def kpi_robustheitstabelle(
    trades,
    fibs,
    risk,
    verlustniveau,
    anteil_31=0.5,
    gewichtung=None,
    schritt=5
):

    basis = kpi_fib_basis(
        fibs
    )

    tabelle = []

    # ==================================================
    # TRADE-OBJEKTE EINMAL ERZEUGEN
    # ==================================================

    trade_objekte = []

    for i, trade_r in enumerate(trades):

        fib = fibs[i] if i < len(fibs) else None

        if fib is None:

            trade_objekte.append({
                "r": float(trade_r),
                "fib": None,
                "fib_gesetzt": None,
                "fib_geworden": None
            })

        else:

            trade_objekte.append({
                "r": float(trade_r),
                "fib": f"{fib['gesetzt']},{fib['geworden']}",
                "fib_gesetzt": fib["gesetzt"],
                "fib_geworden": fib["geworden"]
            })

    # ==================================================
    # ROBUSTHEITSTABELLE
    # ==================================================

    for veraenderung in range(
        schritt,
        101,
        schritt
    ):

        # --------------------------------------------------
        # ERSETZUNGEN
        # --------------------------------------------------

        ersetzungen = kpi_berechne_ersetzungen(
            basis,
            veraenderung,
            anteil_31,
            gewichtung
        )

        # --------------------------------------------------
        # GEMEINSAMES SZENARIO
        # --------------------------------------------------

        gemeinsames_szenario = kpi_markiere_ersetzte_trades(
            trade_objekte,
            ersetzungen
        )

        # --------------------------------------------------
        # R-WERTE
        # --------------------------------------------------

        r_werte = [
            float(t.get("r", 0.0))
            for t in gemeinsames_szenario
        ]

        summe_r = sum(r_werte)

        ev_test = (
            summe_r / len(r_werte)
            if r_werte
            else 0.0
        )

        # --------------------------------------------------
        # KPI BERECHNUNG
        # --------------------------------------------------

        kennzahlen = kpi_kennzahlen(
            gemeinsames_szenario,
            risk=risk,
            verlustniveau=verlustniveau
        )

        # --------------------------------------------------
        # SHARPE
        # --------------------------------------------------

        sharpe = sharpe_ratio_fest(
            r_werte,
            risk=risk
        )

        # ==================================================
        # DEBUG NUR BEI 5 / 50 / 100 %
        # ==================================================

        if veraenderung in (5, 50, 100):

            print()
            print("========== ROBUSTHEIT SHARPE PRÜFUNG ==========")
            print("STUFE:", veraenderung)
            print("ANZAHL TRADES:", len(r_werte))
            print("SUMME R:", summe_r)
            print("EV TEST:", ev_test)

            positive = sum(
                1
                for r in r_werte
                if r > 0
            )

            negative = sum(
                1
                for r in r_werte
                if r < 0
            )

            zero = sum(
                1
                for r in r_werte
                if r == 0
            )

            print("WINNER:", positive)
            print("LOSER:", negative)
            print("BE:", zero)

            print("SHARPE:", sharpe)

            print("===============================================")

        # --------------------------------------------------
        # TABELLE
        # --------------------------------------------------

        tabelle.append({
            "veraenderung":
                veraenderung,

            "2_auf_1":
                ersetzungen["2_auf_1"],

            "3_auf_1":
                ersetzungen["3_auf_1"],

            "3_auf_2":
                ersetzungen["3_auf_2"],

            "winrate":
                kennzahlen["winrate"],

            "ev":
                kennzahlen["ev"],

            "drawdown":
                kennzahlen["drawdown"],

            "avg_drawdown":
                kennzahlen["avg_drawdown"],

            "avg_dd_trades":
                kennzahlen["avg_dd_trades"],

            "max_trades_dd":
                kennzahlen["max_trades_dd"],

            "risk_of_ruin":
                kennzahlen["risk_of_ruin"],

            "drawdown_risiko":
                kennzahlen["drawdown_risiko"],

            "avg_win":
                kennzahlen["avg_win"],

            "sharpe":
                sharpe
        })

    # ==================================================
    # KONTROLLE
    # ==================================================

    print()
    print("========== NEUE KPI ROBUSTHEITSTABELLE ==========")

    for row in tabelle[:6]:
        print(row)

    print("==================================================")

    return tabelle



def weiterlauf(fibs):

    fib1 = 0
    fib2 = 0

    von1_zu2 = 0
    von1_zu3 = 0
    von2_zu3 = 0

    totaal1 = 0
    totaal2 = 0

    for fib in fibs:

        if fib is None:
            continue

        gesetzt = fib["gesetzt"]
        geworden = fib["geworden"]

        if gesetzt == 1:
            totaal1 += 1

            if geworden == 2:
                von1_zu2 += 1

            elif geworden == 3:
                von1_zu3 += 1

        elif gesetzt == 2:
            totaal2 += 1

            if geworden == 3:
                von2_zu3 += 1

    return {
    "1_auf_2": {
        "anzahl": von1_zu2,
        "prozent": von1_zu2 / totaal1 * 100 if totaal1 else 0
    },
    "1_auf_3": {
        "anzahl": von1_zu3,
        "prozent": von1_zu3 / totaal1 * 100 if totaal1 else 0
    },
    "2_auf_3": {
        "anzahl": von2_zu3,
        "prozent": von2_zu3 / totaal2 * 100 if totaal2 else 0
    }
}

# ==========================================================
# R-LISTE
# ==========================================================

def r_liste(df):

    r = []

    for index, wert in enumerate(df.iloc[:, 0]):

        if pd.isna(wert):
            continue

        wert = (
            str(wert)
            .replace("%", "")
            .replace("�", "")
            .replace("\ufffd", "")
            .replace("\xa0", "")
            .replace(",", ".")
            .strip()
        )

        if wert == "":
            continue

        r_wert = float(wert) / 100
        r.append(r_wert)

    print("========== R-LISTE DEBUG ==========")
    print("ANZAHL:", len(r))
    print("NULLEN:", sum(1 for x in r if x == 0))
    print("POSITIVE:", sum(1 for x in r if x > 0))
    print("NEGATIVE:", sum(1 for x in r if x < 0))
    print("ERSTE 30:", r[:30])
    print("===================================")

    return r
# ==========================================================
# TRADE-LISTE ERSTELLEN
# ==========================================================

def erstelle_trade_liste(
    trades,
    start_capital=10000,
    risk=1.0,
    mode="Fest"
):

    return {
        "trades": trades.copy(),
        "start_capital": start_capital,
        "risk": risk,
        "mode": mode
    }


# ==========================================================
# KAPITAL SIMULATION
# ==========================================================

def simuliere_equity(
    trades,
    start_capital=10000,
    risk=1.0,
    mode="Fest"
):
    print("MODE:", mode)

    equity = start_capital
    equity_liste = []
    kapital_trades = []

    for trade in trades:

        if mode == "Fest":
            gewinn = start_capital * (
                trade * risk / 100
            )

        else:
            gewinn = equity * (
                trade * risk / 100
            )

        equity += gewinn

        equity_liste.append(equity)
        kapital_trades.append(gewinn)
    print("\n========== EQUITY TEST ==========")
    print("MODE:", mode)
    print("ERSTE 10 EQUITY:")
    print(equity_liste[:10])
    print("=================================\n")
    return equity_liste, kapital_trades


# ==========================================================
# DRAWDOWN AUS EQUITY
# ==========================================================

def berechne_drawdown(equity):

    if not equity:
        return [], {"max_dd": 0.0, "avg_dd": 0.0}

    hoch = equity[0]

    if hoch == 0:
        return [], {"max_dd": 0.0, "avg_dd": 0.0}

    drawdown = []

    max_dd = 0
    dd_summe = 0
    dd_anzahl = 0

    for wert in equity:

        if wert > hoch:
            hoch = wert

        dd = (wert / hoch - 1)

        drawdown.append(dd)

        if dd < 0:

            max_dd = min(
                max_dd,
                dd
            )

            dd_summe += abs(dd)
            dd_anzahl += 1


    avg_dd = (
        dd_summe / dd_anzahl
        if dd_anzahl
        else 0
    )


    stats = {

        "max_dd": abs(max_dd),
        "avg_dd": avg_dd

    }


    return drawdown, stats



# ==========================================================
# GEWINNER / LOSER / BREAK EVEN
# ==========================================================

def zaehle_gewinner(trades):

    return sum(

        1

        for x in trades

        if x > 0

    )


def zaehle_loser(trades):

    return sum(

        1

        for x in trades

        if x < 0

    )


def zaehle_be(trades):

    return sum(

        1

        for x in trades

        if x == 0

    )


# ==========================================================
# HISTORISCHE WINRATE
# ==========================================================

def historische_winrate(trades):

    aktive_trades = [
        t for t in trades
        if t is not None
    ]

    relevante_trades = [
        t for t in aktive_trades
        if t != 0
    ]

    if len(relevante_trades) == 0:
        return 0

    gewinner = sum(
        1 for t in relevante_trades
        if t > 0
    )

    return gewinner / len(relevante_trades)
# ==========================================================
# EXPECTANCY (Ø R / TRADE)
# ==========================================================

def expectancy(trades):

    if len(trades) == 0:

        return 0

    return sum(trades) / len(trades)


# ==========================================================
# Ø GEWINNER
# ==========================================================

def durchschnitt_gewinner(trades):

    gewinner = []

    for t in trades:
        if isinstance(t, dict):
            r = float(t.get("r", 0))
        else:
            r = float(t)

        if r > 0:
            gewinner.append(r)

    if not gewinner:
        return 0.0

    return sum(gewinner) / len(gewinner)

# ==========================================================
# PROFIT FACTOR
# ==========================================================

def profit_factor(trades):

    gewinn = sum(

        x

        for x in trades

        if x > 0

    )

    verlust = abs(

        sum(

            x

            for x in trades

            if x < 0

        )

    )

    if verlust == 0:

        return float("inf")

    return gewinn / verlust


# ==========================================================
# SHARPE RATIO
# ==========================================================

def sharpe_ratio(trades):

    equity, *_ = simuliere_equity(
        trades,
        start_capital=10000,
        risk=1.0,
        mode="Dynamisch"
    )

    renditen = []

    for i in range(1, len(equity)):
        renditen.append(
            (equity[i] - equity[i-1]) / equity[i-1]
        )

    if len(renditen) < 2:
        return 0

    std = statistics.stdev(renditen)

    if std == 0:
        return 0
    print("========== SHARPE DYNAMISCH ==========")
    print("ANZAHL RETURNS:", len(renditen))
    print("MEAN:", statistics.mean(renditen))
    print("STD:", statistics.stdev(renditen))
    print("SHARPE:", statistics.mean(renditen) / statistics.stdev(renditen))
    print("======================================")

    return statistics.mean(renditen) / statistics.stdev(renditen)
    return statistics.mean(renditen) / std
# ==========================================================
# MAX DRAWDOWN
# ==========================================================

def max_drawdown_fest(trades):

    serie = 0
    max_serie = 0

    for trade in trades:

        if trade < 0:
            serie += 1

            if serie > max_serie:
                max_serie = serie

        else:
            serie = 0

    return max_serie * abs(min(trades))


def max_drawdown(trades):

    equity, _ = simuliere_equity(
        trades,
        start_capital=10000,
        risk=1.0,
        mode="Dynamisch"
    )

    hoch = equity[0]
    max_dd = 0

    for wert in equity:

        if wert > hoch:
            hoch = wert

        dd = (wert / hoch - 1) * 100

        max_dd = min(
            max_dd,
            dd
        )

    return abs(max_dd)



def average_drawdown(trades):

    equity, _ = simuliere_equity(
        trades,
        start_capital=10000,
        risk=1.0,
        mode="Dynamisch"
    )


    hoch = equity[0]
    dds = []


    for wert in equity:

        if wert > hoch:
            hoch = wert

        dd = (wert / hoch - 1) * 100

        if dd < 0:
            dds.append(abs(dd))


    if not dds:
        return 0


    return sum(dds) / len(dds)

def average_drawdown_fest(trades):

    equity = 100
    hoch = 100

    dd_phasen = []

    aktueller_tiefpunkt = 0


    for trade in trades:

        equity += trade * 100


        if equity > hoch:

            if aktueller_tiefpunkt < 0:

                dd_phasen.append(
                    abs(aktueller_tiefpunkt)
                )

            hoch = equity
            aktueller_tiefpunkt = 0


        else:

            dd = ((equity - hoch) / hoch) * 100

            if dd < aktueller_tiefpunkt:
                aktueller_tiefpunkt = dd



    if aktueller_tiefpunkt < 0:

        dd_phasen.append(
            abs(aktueller_tiefpunkt)
        )


    if not dd_phasen:
        return 0


    return sum(dd_phasen) / len(dd_phasen)


def trade_parameter(trades):

    gewinner = [t for t in trades if t > 0]
    verlierer = [abs(t) for t in trades if t < 0]

    avg_win = (
        sum(gewinner) / len(gewinner)
        if gewinner
        else 0
    )

    avg_loss = (
        sum(verlierer) / len(verlierer)
        if verlierer
        else 0
    )

    winrate = (
        len(gewinner) / len(trades)
        if trades
        else 0
    )

    return {

        "anzahl": len(trades),

        "winrate": winrate,

        "avg_win": avg_win,

        "avg_loss": avg_loss / 100

    }
def plot_simulation(
    anzahl_trades=361,
    winrate=0.44321329639889195,
    avg_win=0.0235,
    avg_loss=0.01,
    be_rate=0.0
):

    trades = simuliere_trades(
        anzahl_trades,
        winrate,
        avg_win,
        avg_loss,
        be_rate
    )

    plot_equity_drawdown(trades, simulation=True)

def simuliere_trades(
    anzahl_trades,
    winrate,
    avg_win,
    avg_loss,
    be_rate=0.0
):

    

    trades = []

    for _ in range(anzahl_trades):

        r = random.random()

        if r < be_rate:
            trades.append(0.0)

        elif r < be_rate + winrate:
            trades.append(avg_win)

        else:
            trades.append(-avg_loss)

    random.shuffle(trades)

    return trades

def monte_carlo_trades(trades):

    

    neue_trades = trades.copy()

    random.shuffle(neue_trades)

    return neue_trades


def berechne_simulation(

    anzahl_trades,
    winrate,
    avg_win,
    avg_loss,
    be_rate=0

):

    trades = simuliere_trades(

        anzahl_trades,
        winrate,
        avg_win,
        avg_loss,
        be_rate

    )

    equity_dyn, drawdown_dyn = equity_drawdown(trades)

    equity_fest, drawdown_fest = equity_drawdown_fest(trades)

    return {

    "equity_dyn": equity_dyn,
    "drawdown_dyn": drawdown_dyn,

    "equity_fest": equity_fest,
    "drawdown_fest": drawdown_fest,

    "max_dd_dyn": max_drawdown(trades),
    "avg_dd_dyn": average_drawdown(trades),
    "recovery_dyn": recovery_factor(trades),
    "sharpe_dyn": sharpe_ratio(trades),

    "max_dd_fest": max_drawdown_fest(trades),
    "avg_dd_fest": average_drawdown_fest(trades),
    "recovery_fest": recovery_factor_fest(trades),
    "sharpe_fest": sharpe_ratio_fest(trades),
    

}


def drawdown_risiko(
    trades,
    verlustniveau=10.0,
    simulationen=100

):

    

    treffer = 0

    for _ in range(simulationen):

        reihenfolge = trades.copy()

        random.shuffle(reihenfolge)

        equity = 1.0

        hoch = 1.0

        max_dd = 0

        for trade in reihenfolge:

            equity *= (1 + trade / 100)

            hoch = max(

                hoch,
                equity

            )

            dd = (

                hoch - equity

            ) / hoch

            if dd > max_dd:

                max_dd = dd

        if max_dd >= verlustniveau / 100:

            treffer += 1

    return treffer / simulationen

import random

def simuliere_trades(

    anzahl_trades,
    winrate,
    avg_win,
    avg_loss,
    be_rate=0.0

):

    trades = []

    for _ in range(anzahl_trades):

        r = random.random()

        if r < be_rate:

            trades.append(0.0)

        elif r < be_rate + winrate:

            trades.append(avg_win)

        else:

            trades.append(-avg_loss)

    random.shuffle(trades)

    return trades


# ==========================================================
# RECOVERY FACTOR
# ==========================================================

def recovery_factor(trades):

    gewinn = sum(trades)

    dd = max_drawdown(trades)


    if dd == 0:
        return 0


    return abs(gewinn / (dd / 100))

def recovery_factor_fest(
    trades,
    start_capital=10000,
    risk=1.0
):

    dd = max_drawdown_fest(
        trades
    )

    if dd == 0:
        return 0


    gewinn = sum(trades)


    return abs(
        gewinn / (dd / 100)
    )



def sharpe_ratio_fest(
    trades,
    start_capital=10000,
    risk=1.0
):
    """
    Sharpe Ratio für die FESTE Berechnung.

    Grundlage sind ausschließlich die einzelnen
    historischen Trade-Renditen.

    - Jeder Trade = eine Beobachtung
    - Kein Equity-Aufbau
    - Keine Annualisierung
    - Kein risikofreier Zinssatz
    - Sample-Standardabweichung
    """

    try:
        renditen = []

        for trade in trades:

            if isinstance(trade, dict):
                wert = trade.get("r", 0.0)
            else:
                wert = trade

            wert = float(wert)

            # R-Wert -> tatsächliche Rendite
            # -1R bei 1 % Risiko = -0.01
            # +2.21R bei 1 % Risiko = +0.0221
            rendite = wert * (
                float(risk) / 100.0
            )

            renditen.append(rendite)

    except (TypeError, ValueError):
        return 0.0

    if len(renditen) < 2:
        return 0.0

    mean = statistics.mean(renditen)
    std = statistics.stdev(renditen)

    if std == 0:
        return 0.0

    sharpe = mean / std

    print("========== SHARPE FEST ==========")
    print("ANZAHL TRADES:", len(renditen))
    print("MEAN:", mean)
    print("STD:", std)
    print("SHARPE:", sharpe)
    print("=================================")

    return sharpe



# Neue `risk_of_ruin_fest()`



# Risk-of-Ruin Plausibilitätstest



def risk_of_ruin_fest(
    trades,
    risiko_pro_trade,
    verlustniveau=10.0,
    trades_anzahl=None,
    simulationen=100000
):
    """
    Risk of Ruin durch Permutation der ORIGINALEN Renditen.

    Jeder historische Trade wird pro Simulation genau einmal verwendet.
    Nur die Reihenfolge wird verändert.

    Zusätzlich werden mehrere Drawdown-Grenzen getestet:
    5 %, 7.5 %, 10 %, 15 %, 20 %, 25 %.
    """

    import random

    try:
        simulationen = int(simulationen)
        ziel = float(verlustniveau)
    except (TypeError, ValueError):
        return 0.0

    if not trades or simulationen <= 0:
        return 0.0

    # ==========================================================
    # ORIGINALE RENDITEN HOLEN
    # ==========================================================

    renditen = []

    for trade in trades:

        if isinstance(trade, dict):
            wert = trade.get("r", 0.0)
        else:
            wert = trade

        try:
            wert = float(wert)
        except (TypeError, ValueError):
            continue

        renditen.append(wert)

    if not renditen:
        return 0.0

    # ==========================================================
    # ZEITHORIZONT
    # ==========================================================

    if trades_anzahl is None:
        n = len(renditen)
    else:
        n = min(
            int(trades_anzahl),
            len(renditen)
        )

    if n <= 0:
        return 0.0

    # ==========================================================
    # DRAWDOWN-GRENZEN
    # ==========================================================

    grenzen = [0.05, 0.075, 0.10, 0.15, 0.20, 0.25]

    ruin_faelle = {
        grenze: 0
        for grenze in grenzen
    }

    # ==========================================================
    # DEBUG
    # ==========================================================

    print("========== ROR ORIGINAL DATEN ==========")
    print("HISTORISCHE TRADES:", len(renditen))
    print("TRADES PRO SIMULATION:", n)
    print("POSITIVE:", sum(1 for x in renditen if x > 0))
    print("NEGATIVE:", sum(1 for x in renditen if x < 0))
    print("ZERO:", sum(1 for x in renditen if x == 0))
    print("SUMME RENDITEN:", sum(renditen))
    print("EV:", sum(renditen) / len(renditen))
    print("MIN:", min(renditen))
    print("MAX:", max(renditen))
    print("RISIKO:", risiko_pro_trade)
    print("=========================================")

    # ==========================================================
    # MONTE CARLO / PERMUTATION
    # ==========================================================

    niedrigstes_equity = 1.0

    erste_simulation = []

    for simulation_index in range(simulationen):

        # ------------------------------------------------------
        # ALLE HISTORISCHEN TRADES
        # ------------------------------------------------------

        simulation = renditen.copy()

        # Nur Reihenfolge verändern
        random.shuffle(simulation)

        simulation = simulation[:n]

        equity = 1.0

        # Diese Grenzen wurden in dieser Simulation
        # bereits erreicht.
        erreicht = {
            grenze: False
            for grenze in grenzen
        }

        for rendite in simulation:

            # Rendite ist bereits Dezimal:
            #
            # -0.01  = -1 %
            # +0.0221 = +2.21 %
            #
            equity *= (1.0 + rendite)

            # --------------------------------------------------
            # NIEDRIGSTE EQUITY
            # --------------------------------------------------

            if equity < niedrigstes_equity:
                niedrigstes_equity = equity

            # --------------------------------------------------
            # ERSTE SIMULATION
            # --------------------------------------------------

            if simulation_index == 0:
                erste_simulation.append(equity)

            # --------------------------------------------------
            # DRAWDOWN-GRENZEN
            # --------------------------------------------------

            for grenze in grenzen:

                if not erreicht[grenze]:

                    ruin_level = 1.0 - grenze

                    if equity <= ruin_level:

                        ruin_faelle[grenze] += 1
                        erreicht[grenze] = True

            # --------------------------------------------------
            # WENN ALLE GRENZEN ERREICHT WURDEN,
            # KANN DIESE SIMULATION BEENDET WERDEN.
            # --------------------------------------------------

            if all(erreicht.values()):
                break

    # ==========================================================
    # ROR AUS 10 %-GRENZE
    # ==========================================================

    ror = (
        ruin_faelle[0.10] / simulationen
    )

    # ==========================================================
    # AUSGABE
    # ==========================================================

    print("========== ROR PERMUTATIONEN ==========")
    print("HISTORISCHE TRADES:", len(renditen))
    print("TRADES PRO SIMULATION:", n)
    print("SIMULATIONEN:", simulationen)
    print("---------------------------------------")

    print(
        "MINUS 5% :",
        ruin_faelle[0.05],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.05] / simulationen
    )

    print(
        "MINUS 7.5%:",
        ruin_faelle[0.075],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.075] / simulationen
    )

    print(
        "MINUS 10%:",
        ruin_faelle[0.10],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.10] / simulationen
    )

    print(
        "MINUS 15%:",
        ruin_faelle[0.15],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.15] / simulationen
    )

    print(
        "MINUS 20%:",
        ruin_faelle[0.20],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.20] / simulationen
    )

    print(
        "MINUS 25%:",
        ruin_faelle[0.25],
        "/",
        simulationen,
        "=",
        ruin_faelle[0.25] / simulationen
    )

    print("---------------------------------------")
    print("NIEDRIGSTES EQUITY:", niedrigstes_equity)
    print("ROR GRENZE:", 1.0 - (ziel / 100.0))

    if erste_simulation:

        print(
            "ERSTE SIMULATION MIN:",
            min(erste_simulation)
        )

        print(
            "ERSTE SIMULATION ENDE:",
            erste_simulation[-1]
        )

    print("---------------------------------------")
    print("ROR 10%:", ror)
    print("========================================")

    return ror





def plot_equity_drawdown(trades, simulation=False):

    equity_dyn, drawdown_dyn = equity_drawdown(trades)

    equity_fest, drawdown_fest = equity_drawdown_fest(trades)


    fig, ax1 = plt.subplots(
        figsize=(12,20)
    )


    ax2 = ax1.twinx()


    equity_line, = ax1.plot(
        equity_dyn,
        color="dodgerblue",
        linewidth=2,
        label="Equity"
    )


    dd_line, = ax2.plot(
        drawdown_dyn,
        color="gold",
        linewidth=2,
        label="DD Dynamisch"
    )


    ax1.set_title(
        "CSV-Backtest"
    )


    ax1.set_xlabel(
        "Trades"
    )


    ax1.set_ylabel(
        "Equity (%)"
    )


    ax2.set_ylabel(
        "Drawdown (%)"
    )


    ax1.grid(
        True,
        alpha=0.3
    )


    ax1.legend(
        loc="upper left"
    )

    ax2.legend(
        loc="upper right"
    )


    plt.subplots_adjust(
        left=0.12,
        right=0.88,
        bottom=0.10,
        top=0.92
    )


    # -----------------------------
    # Umschalter
    # -----------------------------

    rax = plt.axes(
        [
            0.02,
            0.75,
            0.12,
            0.12
        ]
    )


    radio = RadioButtons(
        rax,
        (
            "Dynamisch",
            "Fest"
        ),
        active=0
    )


    def update(label):

        if label == "Dynamisch":

            equity_line.set_ydata(
                equity_dyn
            )

            dd_line.set_ydata(
                drawdown_dyn
            )

            dd_line.set_color(
                "gold"
            )


        else:

            equity_line.set_ydata(
                equity_fest
            )

            dd_line.set_ydata(
                drawdown_fest
            )

            dd_line.set_color(
                "gold"
            )


        ax1.relim()
        ax1.autoscale_view()

        ax2.relim()
        ax2.autoscale_view()


        fig.canvas.draw_idle()



    radio.on_clicked(
        update
    )


    plt.show()

def max_trades_in_drawdown(trades):

    equity = 1
    peak = 1
    count = 0
    maximum = 0

    for t in trades:

        equity *= (1 + t)

        if equity >= peak:
            peak = equity
            count = 0

        else:
            count += 1
            maximum = max(
                maximum,
                count
            )

    return maximum


def avg_trades_in_drawdown(trades):

    equity = 1
    peak = 1

    count = 0
    drawdown_phasen = []

    for t in trades:

        equity *= (1 + t)

        if equity >= peak:

            peak = equity

            if count > 0:
                drawdown_phasen.append(count)

            count = 0

        else:
            count += 1

    # Letzte noch offene Drawdown-Phase
    if count > 0:
        drawdown_phasen.append(count)

    if not drawdown_phasen:
        return 0

    return sum(drawdown_phasen) / len(drawdown_phasen)


def net_drawdown(trades, start_capital=10000):

    equity, _ = simuliere_equity(
        trades,
        start_capital=start_capital,
        risk=1.0,
        mode="Dynamisch"
    )

    min_equity = min(equity)

    dd = (start_capital - min_equity) / start_capital * 100

    return max(0, dd)


# ==========================================================
# MONTE CARLO
# ==========================================================

def monte_carlo(

    trade_liste,
    funktion=expectancy,
    simulationen=5000

    ):

    if len(trade_liste) == 0:

        return {

            "median": 0,

            "min": 0,

            "max": 0,

            "q05": 0,

            "q95": 0

        }

    ergebnisse = []

    for _ in range(simulationen):

        sample = random.choices(

            trade_liste,

            k=len(trade_liste)

        )

        ergebnisse.append(

            funktion(sample)

        )

    ergebnisse.sort()

    return {

        "median": ergebnisse[len(ergebnisse)//2],

        "min": ergebnisse[0],

        "max": ergebnisse[-1],

        "q05": ergebnisse[int(len(ergebnisse)*0.05)],

        "q95": ergebnisse[int(len(ergebnisse)*0.95)]

    }

# ==========================================================
# EQUITY + DRAWDOWN
# ==========================================================

# ==========================================================
# EQUITY + DRAWDOWN FEST
# ==========================================================

def equity_drawdown_fest(
    trades,
    start_capital=10000,
    risk=1.0
):

    equity = start_capital
    hoch = start_capital

    equity_liste = []
    drawdown_liste = []

    max_dd = 0
    dd_summe = 0
    dd_anzahl = 0

    aktuelle_dd_trades = 0
    max_dd_trades = 0


    for trade in trades:

        # Risiko immer vom Startkapital
        gewinn = start_capital * (
            trade * risk / 100
        )

        equity += gewinn


        if equity > hoch:
            hoch = equity


        drawdown = (
            equity / hoch - 1
        ) * 100


        equity_liste.append(
            equity
        )

        drawdown_liste.append(
            drawdown
        )


        if drawdown < 0:

            max_dd = min(
                max_dd,
                drawdown
            )

            dd_summe += abs(drawdown)
            dd_anzahl += 1

            aktuelle_dd_trades += 1

            max_dd_trades = max(
                max_dd_trades,
                aktuelle_dd_trades
            )

        else:

            aktuelle_dd_trades = 0



    stats = {

        "max_dd":
            abs(max_dd),

        "avg_dd":
            dd_summe / dd_anzahl
            if dd_anzahl
            else 0,

        "max_trades_dd":
            max_dd_trades
    }


    return (
        equity_liste,
        drawdown_liste,
        stats
    )



# ==========================================================
# EQUITY + DRAWDOWN DYNAMISCH
# ==========================================================

def equity_drawdown(
    trades,
    start_capital=10000,
    risk=1.0
):

    equity = start_capital
    hoch = start_capital

    equity_liste = []
    drawdown_liste = []

    max_dd = 0
    dd_summe = 0
    dd_anzahl = 0

    aktuelle_dd_trades = 0
    max_dd_trades = 0


    for trade in trades:

        # Risiko vom aktuellen Kapital
        gewinn = equity * (
            trade * risk / 100
        )

        equity += gewinn


        if equity > hoch:
            hoch = equity


        drawdown = (
            equity / hoch - 1
        ) * 100


        equity_liste.append(
            equity
        )

        drawdown_liste.append(
            drawdown
        )


        if drawdown < 0:

            max_dd = min(
                max_dd,
                drawdown
            )

            dd_summe += abs(drawdown)
            dd_anzahl += 1

            aktuelle_dd_trades += 1

            max_dd_trades = max(
                max_dd_trades,
                aktuelle_dd_trades
            )

        else:

            aktuelle_dd_trades = 0



    stats = {

        "max_dd":
            abs(max_dd),

        "avg_dd":
            dd_summe / dd_anzahl
            if dd_anzahl
            else 0,

        "max_trades_dd":
            max_dd_trades
    }


    return (
        equity_liste,
        drawdown_liste,
        stats
    )

def bester_trade(trades):

    if not trades:
        return 0

    return max(trades)


# ==========================================================
# KPI-POOL
# ==========================================================

def erstelle_kpi_pool(fibs, trades):

    if isinstance(trades, dict):
        trades = trades["trades"]

    pools = {
        "1,1": [],
        "1,2": [],
        "1,3": [],

        "2,1": [],
        "2,2": [],
        "2,3": [],

        "3,1": [],
        "3,2": [],
        "3,3": []
    }

    for i in range(min(len(fibs), len(trades))):

        fib = fibs[i]

        if fib is None:
            continue

        key = (
            f"{fib['gesetzt']},"
            f"{fib['geworden']}"
        )

        if key in pools:
            pools[key].append(i)

        else:
            print(
                "UNGÜLTIGER FIB-KEY:",
                key,
                "INDEX:",
                i
            )

    return pools
# ==========================================================
# KPI-VERTEILUNG
# ==========================================================

def verteile_entfernung(pools, gewichtung, ziel):

    verteilung = {}

    gesamtgewicht = sum(
        gewichtung.get(kpi, 0)
        for kpi in pools
    )

    if gesamtgewicht <= 0:
        return {
            kpi: 0
            for kpi in pools
        }

    for kpi, pool in pools.items():

        anteil = round(
            ziel
            * gewichtung.get(kpi, 0)
            / gesamtgewicht
        )

        verteilung[kpi] = min(
            anteil,
            len(pool)
        )

    entfernt = sum(verteilung.values())
    rest = ziel - entfernt

    if rest > 0:

        for kpi, pool in sorted(
            pools.items(),
            key=lambda x: len(x[1]),
            reverse=True
        ):

            frei = len(pool) - verteilung[kpi]

            if frei <= 0:
                continue

            add = min(frei, rest)

            verteilung[kpi] += add
            rest -= add

            if rest == 0:
                break

    return verteilung
# ==========================================================
# KPI-SIMULATION
# ==========================================================

def simuliere_kpis(
    trades,
    pools,
    gewichtung,
    prozent
):

    neue_trades = trades.copy()

    gesamt_kpi = sum(
        len(pool)
        for pool in pools.values()
    )

    ziel = round(
        gesamt_kpi * prozent / 100
    )

    if ziel <= 0:
        return neue_trades

    verteilung = verteile_entfernung(
        pools,
        gewichtung,
        ziel
    )

    random.seed(42)

    for kpi, anzahl in verteilung.items():

        if anzahl <= 0:
            continue

        kandidaten = pools[kpi].copy()

        if not kandidaten:
            continue

        if len(kandidaten) <= anzahl:
            auswahl = kandidaten
        else:
            auswahl = random.sample(
                kandidaten,
                anzahl
            )

        for index in auswahl:
            neue_trades[index] = None

    return neue_trades

def kpi_tabelle(
    trades,
    kapital_trades,
    fibs,
    pools,
    gewichtung,
    risk,
    verlustniveau
):

    tabelle = []

    ziel_kpis = (
        "2,1",
        "3,1",
        "3,2"
    )

    for prozent in range(0, 101, 5):

        for fib_kpi in ziel_kpis:

            pool = pools.get(
                fib_kpi,
                []
            )

            tl = simuliere_kpis(
                trades,
                {
                    fib_kpi: pool
                },
                {
                    fib_kpi: gewichtung.get(
                        fib_kpi,
                        1
                    )
                },
                prozent
            )

            wr = historische_winrate(tl)

            avg_win = (
                durchschnitt_gewinner(tl)
                / 100
            )

            avg_loss = (
                durchschnittlicher_verlierer(tl)
                / 100
            )

            tabelle.append(
                {
                    "stufe": prozent,

                    "fib": fib_kpi,

                    "anzahl": len(pool),

                    "winrate": wr,

                    "ev": expectancy(tl),

                    "profit_factor":
                        profit_factor(tl),

                    "sharpe":
                        sharpe_ratio_fest(tl),

                    "drawdown":
                        max_drawdown_fest(tl),

                    "avg_drawdown":
                        durchschnitt_drawdown_phasen(
                            tl
                        ),

                    "recovery":
                        recovery_factor_fest(tl),

                }
            )

    print("\n========== ROBUSTHEITSTABELLE ==========")

    for row in tabelle[:6]:
        print(row)

    print("=========================================")

    return tabelle
def durchschnitt_drawdown_phasen(trades):

    equity = 1.0
    high = 1.0

    drawdowns = []
    aktueller_dd = []

    for t in trades:

        # None = entfernter Trade aus KPI-Simulation
        if t is None:
            continue

        equity *= (1 + t / 100)

        if equity >= high:

            high = equity

            if aktueller_dd:
                drawdowns.append(
                    min(aktueller_dd)
                )

                aktueller_dd = []

        else:

            dd = (equity - high) / high

            aktueller_dd.append(dd)


    if aktueller_dd:
        drawdowns.append(
            min(aktueller_dd)
        )


    if not drawdowns:
        return 0.0


    return abs(
        sum(drawdowns) / len(drawdowns)
    ) * 100

def wende_gewinn_r_an(
    renditen,
    fibs,
    gewinn_1x=None,
    gewinn_2x=None,
    gewinn_33=None
):
    """
    Setzt die angenommenen R-Werte für Fib-Gewinner.

    Die CSV liefert Prozentwerte (intern /100).
    1,x / 2,x / 3,3 Gewinn sind R-Werte derselben Einheit.
    Verlierer und BE bleiben unverändert.
    """

    neue = list(renditen)

    for i in range(min(len(neue), len(fibs))):

        fib = fibs[i]

        if fib is None:
            continue

        if neue[i] <= 0:
            continue

        gesetzt = fib.get("gesetzt")
        geworden = fib.get("geworden")

        if gesetzt == 1 and gewinn_1x is not None:
            neue[i] = float(gewinn_1x) / 100.0

        elif (
            gesetzt == 2
            and geworden != 1
            and gewinn_2x is not None
        ):
            neue[i] = float(gewinn_2x) / 100.0

        elif (
            gesetzt == 3
            and geworden == 3
            and gewinn_33 is not None
        ):
            neue[i] = float(gewinn_33) / 100.0

    return neue


def statistik_dataframe(
    df,
    mode,
    start_capital,
    risk,
    verlustniveau,
    kpi_settings=None
):
    print("!!!!!!!! STATISTIK_DATAFRAME START !!!!!!!!")
    print("ENGINE EMPFÄNGT RISK:", risk)

    fibs = lade_fibs(df)

    print("FIBS ERSTE 40:")
    print(fibs[:40])

    daten = fib_kombinationen(fibs)

    print("\n========== FIB KOMBI TEST ==========")
    from pprint import pprint
    pprint(daten)
    print("====================================")

    kombis = daten["kombinationen"]

    fib_stats = {
        "gesetzt": daten["gesetzt"],
        "gelaufen": daten["gelaufen"]
    }
    print("\n========== FIB STATS ==========")
    from pprint import pprint
    pprint(fib_stats)
    print("================================")
    from pprint import pprint

    print("\n========== KOMBINATIONEN ==========")
    pprint(kombis)
    print("===================================")

    weiter = weiterlauf(fibs)


    trade_liste = erstelle_trade_liste(
        r_liste(df),
        start_capital,
        risk,
        mode
    )

    renditen = trade_liste["trades"]

    if kpi_settings:
        renditen = wende_gewinn_r_an(
            renditen,
            fibs,
            gewinn_1x=kpi_settings.get("gewinn_1x"),
            gewinn_2x=kpi_settings.get("gewinn_2x"),
            gewinn_33=kpi_settings.get("gewinn_33")
        )
        trade_liste["trades"] = renditen
    print("========== ROR QUELL-DATEN TEST ==========")
    print("LEN:", len(renditen))
    print("ERSTE 30:", renditen[:30])
    print("LETZTE 10:", renditen[-10:])
    print("POSITIVE:", sum(1 for x in renditen if x > 0))
    print("NEGATIVE:", sum(1 for x in renditen if x < 0))
    print("ZERO:", sum(1 for x in renditen if x == 0))
    print("SUMME:", sum(renditen))
    print("==========================================")

    # ==========================================================
    # ROR-BASISDATEN FESTHALTEN
    #
    # Diese Liste ist die unveränderte Original-Reihenfolge der
    # 361 historischen Renditen. ROR darf ausschließlich diese
    # Daten verwenden und niemals Daten aus KPI/Robustheit.
    # ==========================================================
    ror_original_trades = list(renditen)

    print("========== ROR ORIGINAL DATEN ==========")
    print("TRADES:", len(ror_original_trades))
    print("SUMME R:", sum(ror_original_trades))
    print("EV:", (sum(ror_original_trades) / len(ror_original_trades)) if ror_original_trades else 0.0)
    print("POSITIVE:", sum(1 for x in ror_original_trades if x > 0))
    print("NEGATIVE:", sum(1 for x in ror_original_trades if x < 0))
    print("ZERO:", sum(1 for x in ror_original_trades if x == 0))
    print("=========================================")

    # ==========================================================
    # KPI – TRADE-LISTE MIT FIB-ZUORDNUNG
    # ==========================================================

    kpi_trades = []

    for i in range(
        min(
            len(fibs),
            len(renditen)
        )
    ):

        fib = fibs[i]

        if fib is None:
            continue

        gesetzt = fib.get("gesetzt")
        geworden = fib.get("geworden")

        if gesetzt is None or geworden is None:
            continue

        kpi_trades.append({
            "r": float(renditen[i]),
            "fib": f"{gesetzt},{geworden}",
            "index": i
        })

    ##################################################
    # KAPITAL ENGINE
    ##################################################

    equity, kapital_trades = simuliere_equity(
        renditen,
        start_capital,
        risk,
        mode
    )

    print("========== NACH SIMULIERE_EQUITY ==========")
    print("MODE:", mode)
    print("START CAPITAL:", start_capital)
    print("ERSTE 5 KAPITAL TRADES:", kapital_trades[:5])
    print("==========================================")

    compounding_equity = float(start_capital)
    compounding_equity_liste = []
    for r in renditen:
        if abs(r) > 1:
            r = r / 100
        compounding_equity *= (1 + r)
        compounding_equity_liste.append(compounding_equity)

    print("========== COMPOUNDING EQUITY DEBUG ==========")
    print("START CAPITAL:", start_capital)
    print("ERSTE 5 EQUITY:", compounding_equity_liste[:5])
    print("LETZTE 5 EQUITY:", compounding_equity_liste[-5:])
    print("MAX EQUITY:", max(compounding_equity_liste))
    print("MIN EQUITY:", min(compounding_equity_liste))
    print("===============================================")

    drawdown_liste, dd_stats = berechne_drawdown(compounding_equity_liste)

    print("========== DRAWDOWN DEBUG ==========")
    print("MAX DD:", dd_stats["max_dd"])
    print("AVG DD:", dd_stats["avg_dd"])
    print("ERSTE 5 DRAWDOWN:", drawdown_liste[:5])
    print("================================")

    drawdown = dd_stats["max_dd"]

    avg_drawdown = dd_stats["avg_dd"]

    ##################################################
    # RISIKO / STATISTIK
    ##################################################

    print("========== SHARPE AUFRUF ==========")
    print("MODE:", mode)

    if mode == "Fest":
        print(">>> VOR SHARPE FEST <<<")
        sharpe = sharpe_ratio_fest(
            renditen,
            start_capital,
            risk
        )
        print(">>> NACH SHARPE FEST:", sharpe, "<<<")

        recovery = recovery_factor_fest(
            renditen,
            start_capital,
            risk
        )


    else:
        sharpe = sharpe_ratio(renditen)
        recovery = recovery_factor(renditen)




 

    ##################################################
    # KPI ROBUSTHEIT – NEUES SYSTEM
    ##################################################

    anteil_31 = 0.5
    gewichtung = None

    if kpi_settings:
        anteil_31 = kpi_settings.get("anteil_31", 0.5)
        gewichtung = {
            "21": kpi_settings.get("gewicht_21", 1.0),
            "2x": kpi_settings.get("gewicht_2x", 1.0),
            "31": kpi_settings.get("gewicht_31", 1.0),
            "32": kpi_settings.get("gewicht_32", 1.0),
            "33": kpi_settings.get("gewicht_33", 1.0)
        }

    tabelle = kpi_robustheitstabelle(
        trades=kapital_trades,
        fibs=fibs,
        anteil_31=anteil_31,
        gewichtung=gewichtung,
        schritt=5,
        risk=risk,
        verlustniveau=verlustniveau
    )

    print("\n========== NEUE KPI ROBUSTHEITSTABELLE ==========")

    for row in tabelle[:6]:
        print(row)

    print("==================================================")


    verlierer = [
        x
        for x in renditen
        if x < 0
    ]

    kapital_verlierer = [
        x
        for x in kapital_trades
        if x < 0
    ]
    print("AVG LOSS TEST")
    print(kapital_trades[:10])

    verluste = [
        x for x in kapital_trades
        if x < 0
    ]

    print("VERLUSTE:", verluste)
    print("AVG:", sum(verluste)/len(verluste))

    # ==========================================================
    # RISK OF RUIN – VOLLSTÄNDIG UNABHÄNGIG VON KPI
    # ==========================================================
    # Wichtig: Hier werden ausschließlich die vor jeder
    # Robustheits-/KPI-Berechnung gespeicherten Original-Trades
    # verwendet.
    # ==========================================================
    print("========== ROR ORIGINAL DATEN CHECK ==========")
    print("LEN ORIGINAL RENDITEN:", len(ror_original_trades))
    print("POSITIVE:", sum(1 for x in ror_original_trades if x > 0))
    print("NEGATIVE:", sum(1 for x in ror_original_trades if x < 0))
    print("ZERO:", sum(1 for x in ror_original_trades if x == 0))
    print("SUMME R:", sum(ror_original_trades))
    print("EV:", (sum(ror_original_trades) / len(ror_original_trades)) if ror_original_trades else 0.0)
    print("=============================================")

    ror = risk_of_ruin_fest(
        trades=ror_original_trades,
        risiko_pro_trade=risk,
        verlustniveau=verlustniveau,
        trades_anzahl=len(ror_original_trades),
        simulationen=100000
    )

    print("========== FINAL ROR ==========")
    print("ROR-BASIS: ORIGINALE RENDITEN")
    print("TRADES:", len(ror_original_trades))
    print("ROR:", ror)
    print("===============================")


    drawdown_liste, dd_stats = berechne_drawdown(equity)

    drawdown = dd_stats["max_dd"]

    avg_drawdown = dd_stats["avg_dd"]
    print("\n========== BEST TRADE DEBUG ==========")
    print("RISK:", risk)
    print("ANZAHL KAPITAL TRADES:", len(kapital_trades))
    print("MAX KAPITAL TRADE:", max(kapital_trades) if kapital_trades else 0)
    print(
        "BEST TRADE VOR / 100:",
        max(kapital_trades) if kapital_trades else 0
    )
    print(
        "BEST TRADE NACH / 100:",
        max(kapital_trades) / 100 if kapital_trades else 0
    )
    print("======================================")
    print("========== STATISTIK_DATAFRAME ENDE ==========")
    print("DRAWDOWN:", drawdown)
    print("AVG_DRAWDOWN:", avg_drawdown)
    print("==============================================")

    return {


        "winner":
            zaehle_gewinner(renditen),


        "loser":
            zaehle_loser(renditen),

        "be":
            zaehle_be(renditen),


        "best_trade":
            max(kapital_trades) / 100,


        "winrate":
            historische_winrate(renditen),


        "avg_win":
            durchschnitt_gewinner(kapital_trades) / 100,


        "avg_loss":
            durchschnittlicher_verlierer(kapital_trades) / 100,


        "ev":
            expectancy(kapital_trades),


        "profit_factor":
            profit_factor(kapital_trades),

        "sharpe":
            sharpe,
        
        "trades_bis_3_cons_losses":
            trades_bis_3_cons_losses(
                renditen
            ),
        
        "ulcer_index":
            ulcer_index(drawdown_liste),

        "drawdown":
            drawdown,


        "avg_drawdown":
            avg_drawdown,

        "avg_dd_trades":
            avg_trades_in_drawdown(
                renditen
            ),
            
        "max_trades_dd":
            max_trades_in_drawdown(
                renditen
            ),


        "max_consecutive_losses":
            max_consecutive_losses(
                renditen
            ),


        "recovery":
            recovery,

        "risk_of_ruin":
            ror,

        "drawdown_risiko":
            drawdown_risiko(
                kapital_trades,
                verlustniveau=verlustniveau
            ),

        "monte_carlo":
            monte_carlo(
                renditen
            ),


        "fib_stats":
            fib_stats,


        "kombinationen":
            kombis,


        "weiterlauf":
            weiter,


        "kpi_tabelle":
            tabelle,


        "equity":
            pd.Series(equity),


        "drawdown_curve":
            pd.Series(drawdown_liste),


        "trades":
            renditen,


        "fibs":
            fibs

    }

    
# ==========================================================
# MAX CONSECUTIVE LOSSES
# ==========================================================
def durchschnittlicher_verlierer(trades):

    verlierer = [
        t for t in trades
        if t is not None and t < 0
    ]

    if not verlierer:
        return 0

    return sum(verlierer) / len(verlierer)

def max_consecutive_losses(trades):

    aktuell = 0
    maximum = 0

    for trade in trades:

        if trade < 0:

            aktuell += 1

            if aktuell > maximum:
                maximum = aktuell

        else:

            aktuell = 0

    return maximum


def max_consecutive_wins(trades):

    aktuell = 0
    maximum = 0

    for trade in trades:

        if trade > 0:

            aktuell += 1

            if aktuell > maximum:
                maximum = aktuell

        else:

            aktuell = 0

    return maximum
# ==========================================================
# BESTER / 
# ==========================================================

def bester_trade(trades):

    print("\n========== BESTER TRADE DEBUG ==========")
    print("ANZAHL TRADES:", len(trades) if trades else 0)

    if trades:
        print("ERSTE 10 TRADES:", trades[:10])
        print("MAX TRADE:", max(trades))
    else:
        print("KEINE TRADES")

    print("========================================")

    if not trades:
        return 0

    return max(trades)

# ==========================================================
# TRADES BIS 3 CONS LOSSES
# ==========================================================

# ==========================================================
# TRADES BIS 3 CONS LOSSES – DURCHSCHNITTLICHER ABSTAND
# ==========================================================

def trades_bis_3_cons_losses(trades):

    streak_enden = []
    consecutive_losses = 0

    for i, r in enumerate(trades):

        if r < 0:
            consecutive_losses += 1

            if consecutive_losses == 3:
                streak_enden.append(i + 1)

        else:
            consecutive_losses = 0

    # Weniger als 2 Streaks → kein Abstand berechenbar
    if len(streak_enden) < 2:
        return 0

    abstaende = [
        streak_enden[i] - streak_enden[i - 1]
        for i in range(1, len(streak_enden))
    ]

    return sum(abstaende) / len(abstaende)


def ulcer_index(drawdown_liste):

    if not drawdown_liste:
        return 0.0

    drawdowns_prozent = [
        dd * 100
        for dd in drawdown_liste
    ]

    return (
        sum(dd ** 2 for dd in drawdowns_prozent)
        / len(drawdowns_prozent)
    ) ** 0.5


# ==========================================================
# MONTE CARLO KPI
# ==========================================================

def monte_carlo_kpi(
    trades,
    simulations=100,
    start_capital=10000,
    risk=1.0,
    mode="Dynamisch"
):
    """
    Monte Carlo simulation using historical trades in different orders.

    Returns equity curves and KPIs for:
    - Best path
    - 10th percentile path
    - Median path
    - 90th percentile path
    - Worst path
    """
    if not trades or simulations <= 0:
        return {
            "equity_curves": [],
            "paths": {}
        }

    all_equity_curves = []
    all_results = []

    for _ in range(simulations):
        shuffled = trades.copy()
        random.shuffle(shuffled)

        equity, kapital_trades = simuliere_equity(
            [t * 100 for t in shuffled],
            start_capital=start_capital,
            risk=risk,
            mode=mode
        )

        all_equity_curves.append(equity)

        wins = sum(1 for t in shuffled if t > 0)
        losses = sum(1 for t in shuffled if t < 0)
        be = sum(1 for t in shuffled if t == 0)
        winrate = wins / len(shuffled) if shuffled else 0

        all_results.append({
            "equity": equity,
            "final_equity": equity[-1] if equity else 0,
            "trades": len(shuffled),
            "wins": wins,
            "losses": losses,
            "be": be,
            "winrate": winrate,
            "trades_bis_3_cons_losses": trades_bis_3_cons_losses(shuffled),
            "max_consecutive_losses": max_consecutive_losses(shuffled),
            "net_drawdown": net_drawdown([t * 100 for t in shuffled], start_capital=start_capital),
            "max_trades_dd": max_trades_in_drawdown(shuffled),
            "risk_of_ruin": risk_of_ruin_fest(
                shuffled,
                risiko_pro_trade=risk,
                verlustniveau=10.0,
                simulationen=10000
            ),
            "max_consecutive_wins": max_consecutive_wins(shuffled),
        })

    all_results_sorted = sorted(all_results, key=lambda x: x["final_equity"])
    n = len(all_results_sorted)

    def get_percentile_result(pct):
        idx = min(int(n * pct), n - 1)
        return all_results_sorted[idx]

    paths = {
        "Best": get_percentile_result(0.99),
        "+10 Percentile": get_percentile_result(0.90),
        "Median": get_percentile_result(0.50),
        "-10 Percentile": get_percentile_result(0.10),
        "Worst": get_percentile_result(0.01),
    }

    curve_length = len(all_equity_curves[0]) if all_equity_curves else 0
    percentile_curves = {
        "best": [],
        "p90": [],
        "median": [],
        "p10": [],
        "worst": []
    }

    for i in range(curve_length):
        values_at_step = [curve[i] for curve in all_equity_curves]
        values_at_step.sort()
        
        percentile_curves["best"].append(values_at_step[-1])
        percentile_curves["p90"].append(values_at_step[int(len(values_at_step) * 0.90)])
        percentile_curves["median"].append(values_at_step[len(values_at_step) // 2])
        percentile_curves["p10"].append(values_at_step[int(len(values_at_step) * 0.10)])
        percentile_curves["worst"].append(values_at_step[0])

    curve_key_to_path = {
        "best": "Best",
        "p90": "+10 Percentile",
        "median": "Median",
        "p10": "-10 Percentile",
        "worst": "Worst"
    }

    for curve_key, path_title in curve_key_to_path.items():
        curve = percentile_curves.get(curve_key, [])
        if curve:
            min_equity = min(curve)
            net_dd_pct = (start_capital - min_equity) / start_capital * 100
            paths[path_title]["net_drawdown"] = net_dd_pct

    return {
        "equity_curves": percentile_curves,
        "paths": paths
    }


# ==========================================================
# POISSON-APPROXIMATION
# ==========================================================

from datetime import datetime, timedelta
from collections import defaultdict


def _parse_trade_date(date_str):

    if not date_str or pd.isna(date_str):
        return None

    text = str(date_str).strip()

    if text in ("", "-", "nan", "None"):
        return None

    for fmt in ("%d.%m.%y", "%d.%m.%Y", "%Y-%m-%d", "%m/%d/%Y"):

        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue

    return None


def _group_trades_by_timeframe(trades, timeframe):

    groups = defaultdict(list)

    for trade in trades:

        dt = _parse_trade_date(getattr(trade, "date", None))

        if dt is None:
            continue

        if timeframe == "weekly":
            key = dt.strftime("%Y-W%W")
        elif timeframe == "monthly":
            key = dt.strftime("%Y-%m")
        elif timeframe == "yearly":
            key = dt.strftime("%Y")
        else:
            key = "all"

        groups[key].append(trade)

    return groups


def _count_loss_series(trades, threshold_pct):

    if not trades:
        return 0

    count = 0
    i = 0
    n = len(trades)

    while i < n:

        if trades[i].r < 0:

            start = i

            while i < n and trades[i].r < 0:
                i += 1

            cum_pnl = sum(t.r for t in trades[start:i])

            if cum_pnl <= -threshold_pct / 100.0:
                count += 1

        else:
            i += 1

    return count


def _count_win_series(trades, threshold_pct):

    if not trades:
        return 0

    count = 0
    i = 0
    n = len(trades)

    while i < n:

        if trades[i].r > 0:

            start = i

            while i < n and trades[i].r > 0:
                i += 1

            cum_pnl = sum(t.r for t in trades[start:i])

            if cum_pnl >= threshold_pct / 100.0:
                count += 1

        else:
            i += 1

    return count


def _count_consecutive_loss_events(trades, min_length):

    if not trades:
        return 0

    count = 0
    i = 0
    n = len(trades)

    while i < n:

        if trades[i].r < 0:

            start = i

            while i < n and trades[i].r < 0:
                i += 1

            length = i - start

            if length >= min_length:
                count += 1

        else:
            i += 1

    return count


def _count_consecutive_win_events(trades, min_length):

    if not trades:
        return 0

    count = 0
    i = 0
    n = len(trades)

    while i < n:

        if trades[i].r > 0:

            start = i

            while i < n and trades[i].r > 0:
                i += 1

            length = i - start

            if length >= min_length:
                count += 1

        else:
            i += 1

    return count


def poisson_analysis(trades, threshold_pct=5.0, min_consecutive=3, timeframe="weekly"):

    if not trades:
        return {
            "p_loss_series": 0.0,
            "p_win_series": 0.0,
            "p_consecutive_losses": 0,
            "p_consecutive_wins": 0,
            "beobachtungen_loss_series": 0,
            "beobachtungen_win_series": 0,
            "beobachtungen_consecutive_losses": 0,
            "beobachtungen_consecutive_wins": 0,
            "erwartete_loss_series": 0.0,
            "erwartete_win_series": 0.0,
            "erwartete_consecutive_losses": 0.0,
            "erwartete_consecutive_wins": 0.0,
        }

    groups = _group_trades_by_timeframe(trades, timeframe)

    if not groups:
        return {
            "p_loss_series": 0.0,
            "p_win_series": 0.0,
            "p_consecutive_losses": 0,
            "p_consecutive_wins": 0,
            "beobachtungen_loss_series": 0,
            "beobachtungen_win_series": 0,
            "beobachtungen_consecutive_losses": 0,
            "beobachtungen_consecutive_wins": 0,
            "erwartete_loss_series": 0.0,
            "erwartete_win_series": 0.0,
            "erwartete_consecutive_losses": 0.0,
            "erwartete_consecutive_wins": 0.0,
        }

    loss_series_counts = []
    win_series_counts = []
    cons_loss_counts = []
    cons_win_counts = []
    trades_per_window = []

    for key, group in groups.items():

        loss_series_counts.append(_count_loss_series(group, threshold_pct))
        win_series_counts.append(_count_win_series(group, threshold_pct))
        cons_loss_counts.append(_count_consecutive_loss_events(group, min_consecutive))
        cons_win_counts.append(_count_consecutive_win_events(group, min_consecutive))
        trades_per_window.append(len(group))

    num_windows = len(groups)
    total_trades_all = sum(trades_per_window)

    beobachtungen_loss_series = sum(loss_series_counts) / num_windows
    beobachtungen_win_series = sum(win_series_counts) / num_windows
    beobachtungen_consecutive_losses = sum(cons_loss_counts) / num_windows
    beobachtungen_consecutive_wins = sum(cons_win_counts) / num_windows

    if total_trades_all > 0:

        rate_loss_series = sum(loss_series_counts) / total_trades_all
        rate_win_series = sum(win_series_counts) / total_trades_all
        rate_cons_loss = sum(cons_loss_counts) / total_trades_all
        rate_cons_win = sum(cons_win_counts) / total_trades_all

    else:

        rate_loss_series = 0.0
        rate_win_series = 0.0
        rate_cons_loss = 0.0
        rate_cons_win = 0.0

    erwartete_loss_series = sum(rate_loss_series * n for n in trades_per_window) / num_windows
    erwartete_win_series = sum(rate_win_series * n for n in trades_per_window) / num_windows
    erwartete_consecutive_losses = sum(rate_cons_loss * n for n in trades_per_window) / num_windows
    erwartete_consecutive_wins = sum(rate_cons_win * n for n in trades_per_window) / num_windows

    p_loss_series = threshold_pct
    p_win_series = threshold_pct
    p_consecutive_losses = min_consecutive
    p_consecutive_wins = min_consecutive

    return {
        "p_loss_series": p_loss_series,
        "p_win_series": p_win_series,
        "p_consecutive_losses": p_consecutive_losses,
        "p_consecutive_wins": p_consecutive_wins,
        "beobachtungen_loss_series": beobachtungen_loss_series,
        "beobachtungen_win_series": beobachtungen_win_series,
        "beobachtungen_consecutive_losses": beobachtungen_consecutive_losses,
        "beobachtungen_consecutive_wins": beobachtungen_consecutive_wins,
        "erwartete_loss_series": erwartete_loss_series,
        "erwartete_win_series": erwartete_win_series,
        "erwartete_consecutive_losses": erwartete_consecutive_losses,
        "erwartete_consecutive_wins": erwartete_consecutive_wins,
    }


# ==========================================================
# TEILPROFITE
# ==========================================================

def apply_partial_profits(
    trades,
    fibs,
    fib1_pct=50,
    fib2_pct=50,
    fib1_freq=1,
    fib2_freq=1,
    kpi_partial_profits=None,
    start_capital=10000,
    risk=1.0,
    mode="Fest",
    verlustniveau=10.0
):
    import time
    start = time.time()
    print("========== APPLY_PARTIAL_PROFITS START ==========")

    if not trades:
        return {
            "modified_trades": [],
            "kpi_data": {}
        }

    modified = []
    fib1_counter = 0
    fib2_counter = 0
    kpi_counters = {"21": 0, "31": 0, "32": 0}

    for i, trade in enumerate(trades):
        if not isinstance(trade, dict):
            modified.append(trade)
            continue

        r = float(trade.get("r", 0))
        fib = fibs[i] if i < len(fibs) else None
        gesetzt = fib.get("gesetzt") if fib else None
        geworden = fib.get("geworden") if fib else None

        new_trade = dict(trade)

        if r <= 0 or gesetzt is None or geworden is None:
            modified.append(new_trade)
            continue

        levels_above = list(range(gesetzt + 1, geworden + 1))
        if not levels_above:
            modified.append(new_trade)
            continue

        r_at_levels = {}
        if geworden > gesetzt:
            for lvl in levels_above:
                r_at_levels[lvl] = r * (lvl - gesetzt) / (geworden - gesetzt)
        else:
            r_at_levels[geworden] = r

        partial_parts = []
        remaining_pct = 100.0
        prev_r = 0.0

        for idx, lvl in enumerate(levels_above):
            r_at_lvl = r_at_levels.get(lvl, 0.0)

            if idx == 0:
                pct = fib1_pct
                freq = fib1_freq
                fib1_counter += 1
                occurrence = fib1_counter
            elif idx == 1:
                pct = fib2_pct
                freq = fib2_freq
                fib2_counter += 1
                occurrence = fib2_counter
            else:
                pct = 0
                freq = 1
                occurrence = 1

            if pct > 0 and freq > 0 and occurrence % freq == 0:
                partial_parts.append((pct / 100.0) * r_at_lvl)
                remaining_pct -= pct
                prev_r = r_at_lvl

        remaining_profit = (remaining_pct / 100.0) * (r - prev_r)
        modified_r = sum(partial_parts) + remaining_profit
        new_trade["r"] = modified_r

        if kpi_partial_profits:
            fib_key = f"{gesetzt},{geworden}"
            for kpi_key, kpi_settings in kpi_partial_profits.items():
                if not isinstance(kpi_settings, dict):
                    continue
                kpi_pct = kpi_settings.get("pct", 0)
                kpi_freq = kpi_settings.get("freq", 1)

                if kpi_pct <= 0:
                    continue

                if kpi_key == "21" and fib_key in ("2,2", "2,3"):
                    kpi_counters["21"] += 1
                    if kpi_freq > 0 and kpi_counters["21"] % kpi_freq == 0:
                        new_trade["r"] = r * (kpi_pct / 100.0)
                elif kpi_key == "31" and fib_key == "3,3":
                    kpi_counters["31"] += 1
                    if kpi_freq > 0 and kpi_counters["31"] % kpi_freq == 0:
                        new_trade["r"] = r * (kpi_pct / 100.0)
                elif kpi_key == "32" and fib_key == "3,3":
                    kpi_counters["32"] += 1
                    if kpi_freq > 0 and kpi_counters["32"] % kpi_freq == 0:
                        new_trade["r"] = r * (kpi_pct / 100.0)

        modified.append(new_trade)

    kpi_data = _calculate_kpi_from_trades(
        modified,
        start_capital=start_capital,
        risk=risk,
        mode=mode,
        verlustniveau=verlustniveau
    )

    end = time.time()
    print(f"========== APPLY_PARTIAL_PROFITS ENDE: {end - start:.2f}s ==========")

    return {
        "modified_trades": modified,
        "kpi_data": kpi_data
    }


def _calculate_kpi_from_trades(trades, start_capital=10000, risk=1.0, mode="Fest", verlustniveau=10.0):
    import time
    start = time.time()
    print("========== CALC_KPI_FROM_TRADES START ==========")

    if not trades:
        end = time.time()
        print(f"========== CALC_KPI_FROM_TRADES ENDE (empty): {end - start:.2f}s ==========")
        return {
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "be": 0,
            "winrate": 0.0,
            "ev": 0.0,
            "drawdown": 0.0,
            "avg_drawdown": 0.0,
            "max_trades_dd": 0,
            "drawdown_risiko": 0.0,
            "avg_win": 0.0,
            "risk_of_ruin": 0.0,
            "profit_factor": 0.0,
            "sharpe": 0.0,
            "equity_curve": [],
            "drawdown_curve": [],
        }

    # HINWEIS: Es gibt HIER absichtlich KEIN "if abs(r) > 1: r = r / 100"
    # mehr. Die r-Werte kommen bereits als fertige R-Vielfache aus
    # r_liste() (dort wird einmalig durch 100 geteilt). R-Vielfache
    # groesser als 1 (z.B. 1,5R oder 2R bei einem Gewinner) sind normal
    # und duerfen kein zweites Mal durch 100 geteilt werden - das hat
    # bisher einen Grossteil der Gewinner-Trades verfaelscht.
    r_werte = []
    for trade in trades:
        if not isinstance(trade, dict):
            continue
        try:
            r = float(trade.get("r", 0))
        except (TypeError, ValueError):
            r = 0.0
        r_werte.append(r)

    wins = sum(1 for r in r_werte if r > 0)
    losses = sum(1 for r in r_werte if r < 0)
    be = sum(1 for r in r_werte if r == 0)
    total = len(r_werte)
    winrate = (wins / (wins + losses)) if (wins + losses) > 0 else 0.0
    avg_win = sum(r for r in r_werte if r > 0) / wins if wins > 0 else 0.0

    # ==========================================================
    # GLEICHE EQUITY-LOGIK WIE IM DASHBOARD (statistik_dataframe):
    # simuliere_equity() beruecksichtigt Risiko-% und Modus
    # (Fest = additiv auf Startkapital, sonst = compoundend auf
    # aktuellem Kapital). Vorher wurde hier ein simples
    # "equity *= (1 + r)" ohne jeden Bezug zu Risiko/Modus benutzt,
    # was zu abweichenden Equity-Kurven und DD-Werten fuehrte.
    # ==========================================================
    equity_liste, kapital_trades = simuliere_equity(
        r_werte,
        start_capital=start_capital,
        risk=risk,
        mode=mode
    )

    drawdown_liste, dd_stats = berechne_drawdown(equity_liste)
    max_dd = dd_stats["max_dd"]
    avg_dd = dd_stats["avg_dd"]

    profit_factor_wert = profit_factor(kapital_trades)

    if mode == "Fest":
        sharpe = sharpe_ratio_fest(
            r_werte,
            start_capital=start_capital,
            risk=risk
        )
    else:
        sharpe = sharpe_ratio(r_werte)

    ror = risk_of_ruin_fest(
        r_werte,
        risiko_pro_trade=risk,
        verlustniveau=verlustniveau,
        trades_anzahl=total,
        simulationen=100000
    )

    print("========== CALC KPI FROM TRADES DEBUG ==========")
    print("ANZAHL TRADES:", total)
    print("WINS:", wins)
    print("LOSSES:", losses)
    print("WINRATE:", winrate)
    print("EV:", sum(r_werte) / total if total > 0 else 0.0)
    print("MAX DD:", abs(max_dd))
    print("AVG DD:", abs(avg_dd))
    print("PROFIT FACTOR:", profit_factor_wert)
    print("SHARPE:", sharpe)
    print("ROR:", ror)
    print("=================================================")

    end = time.time()
    print(f"========== CALC_KPI_FROM_TRADES ENDE: {end - start:.2f}s ==========")

    return {
        "trades": total,
        "wins": wins,
        "losses": losses,
        "be": be,
        "winrate": winrate,
        "ev": sum(r_werte) / total if total > 0 else 0.0,
        "drawdown": abs(max_dd),
        "avg_drawdown": abs(avg_dd),
        "max_trades_dd": 0,
        "drawdown_risiko": 0.0,
        "avg_win": avg_win * 100,
        "profit_factor": profit_factor_wert,
        "sharpe": sharpe,
        "risk_of_ruin": ror,
        "equity_curve": equity_liste,
        "drawdown_curve": drawdown_liste,
    }