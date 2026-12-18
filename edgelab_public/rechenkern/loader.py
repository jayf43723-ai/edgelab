"""
CSV-Einleseschicht (Datenschicht) - bewusst minimal.

Liest Spalte 0 (R-Wert), Spalte 1 (Fib-Wert), Spalte 2 (trade-eigenes
Risiko), Spalte 3 (Datum) und Spalte 4 (Fund-Bias-Rohtext) ein. Die drei
Anti-Confidence-Spalten (5-7) werden hier bewusst NOCH NICHT verarbeitet.

WICHTIGE ERKENNTNISSE (siehe Chat):
1) Der Rohwert in Spalte 0 (z.B. "2,28%") ist bereits der R-Multiple-Wert
   selbst (also R = 2.28), NICHT durch 100 zu teilen.
2) Spalte 2 ist das tatsaechliche Risiko DIESES Trades relativ zum
   "normalen" Risiko (z.B. "1" = normales Risiko, "0,5" = halbes Risiko).
3) Spalte 3 enthaelt das Datum im Format "TT.MM.JJ" (z.B. "03.01.25").
   Wird als datetime geparst (None, wenn nicht parsebar) - fuer "Ø/Jahr"
   in den Fund-Statistiken (Abschnitt I).
4) Spalte 4 enthaelt den rohen Fund-Bias-Text, der erst durch
   fund_bias.py in eine der 11 Farbkategorien uebersetzt wird.
"""
from __future__ import annotations

import csv
from datetime import datetime
from typing import List, Optional, Tuple

from .fib_stats import FibValue


def _parse_r(raw: str) -> float:
    """R-Wert aus der CSV-Zelle lesen. Kein /100 (siehe Moduldoc oben)."""
    text = (raw or "").strip()
    if text in ("", "-", "nan", "None"):
        return 0.0
    cleaned = (
        text.replace("%", "")
        .replace("\ufffd", "")  # kaputtes Sonderzeichen in der Beispieldatei
        .replace("\xa0", "")
        .replace(",", ".")
        .strip()
    )
    if cleaned in ("", "-"):
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _parse_fib(raw: str) -> FibValue:
    """Fib-Wert 'gesetzt,geworden' aus der CSV-Zelle lesen, z.B. '1,2'."""
    text = (raw or "").strip()
    if text in ("", "-", "nan", "None"):
        return None
    text = text.replace(" ", "").replace(".", ",")
    parts = text.split(",")
    if len(parts) != 2:
        return None
    try:
        return (int(parts[0]), int(parts[1]))
    except ValueError:
        return None


def _parse_trade_risk(raw: str) -> Optional[float]:
    """Trade-eigenes Risiko aus der CSV-Zelle lesen, z.B. '1' oder '0,5'.

    None, wenn die Zelle leer ist (kein automatisches 1.0, Teil 5).
    """
    text = (raw or "").strip()
    if text in ("", "-", "nan", "None"):
        return None
    cleaned = text.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_date(raw: str) -> Optional[datetime]:
    """Datum aus der CSV-Zelle lesen, z.B. '03.01.25' oder '03.01.2025'.

    None, wenn leer oder in keinem der beiden Formate parsebar - 1:1
    dieselben zwei Formate wie im Altcode (app.py::compute_years_from_trades).
    """
    text = (raw or "").strip()
    if text in ("", "-", "nan", "None"):
        return None
    for fmt in ("%d.%m.%y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _parse_fund_bias_raw(raw: str) -> str:
    """Fund-Bias-Rohtext unveraendert zurueckgeben (leer, falls nicht
    vorhanden). Die eigentliche Kategorisierung passiert in fund_bias.py.
    """
    return (raw or "").strip()


def _lese_zeilen(csv_path: str) -> List[List[str]]:
    try:
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            return list(csv.reader(f))
    except UnicodeDecodeError:
        with open(csv_path, newline="", encoding="cp1252") as f:
            return list(csv.reader(f))


_WLBE = {"W": 1.0, "L": -1.0, "BE": 0.0}


def ist_wlbe_datei(csv_path: str) -> bool:
    """Erkennt das W/L/BE-Format (siehe Chat): Spalte 3 enthaelt das Ergebnis
    "W", "L" oder "BE" (z.B. "USDCHF,Long,L,06.08.19,1.2135,1,1"), es gibt
    KEINE R-Werte. Mindestens 80 % der nichtleeren Zeilen muessen so aussehen.
    """
    try:
        zeilen = [z for z in _lese_zeilen(csv_path) if z]
    except OSError:
        return False
    if not zeilen:
        return False
    treffer = sum(1 for z in zeilen if len(z) > 2 and z[2].strip().upper() in _WLBE)
    return treffer / len(zeilen) >= 0.8


def load_trades_wlbe(
    csv_path: str,
) -> Tuple[List[float], List[FibValue], List[Optional[float]], List[str], List[Optional[datetime]]]:
    """Liest eine W/L/BE-Datei (Spalten: Paar, Richtung, W/L/BE, Datum, Kurs,
    Fib "gesetzt,geworden") und gibt dieselben fuenf Listen wie
    load_trades_raw() zurueck.

    WICHTIG: Es gibt keine R-Werte. r_values enthaelt NUR die Vorzeichen-
    Platzhalter W=+1, L=-1, BE=0 - damit zaehlen Gewinner/Verlierer/BE und
    die Winrate W/(W+L) korrekt. Alle R-basierten Kennzahlen (EV, Drawdown,
    Sharpe, Avg Win/Loss) sind mit diesen Platzhaltern NICHT aussagekraeftig
    und duerfen nicht angezeigt werden (siehe ohne_r im KPI-Adapter).
    trade_risks sind ausdruecklich 1.0 (es gibt keine R-Werte zu skalieren).
    """
    zeilen = [z for z in _lese_zeilen(csv_path) if z]
    r_values: List[float] = []
    fibs: List[FibValue] = []
    dates: List[Optional[datetime]] = []
    for z in zeilen:
        ergebnis = z[2].strip().upper() if len(z) > 2 else ""
        if ergebnis not in _WLBE:
            raise ValueError(
                f"Unbekanntes Ergebnis in Spalte 3: {z[2] if len(z) > 2 else ''!r} (erwartet W, L oder BE)."
            )
        r_values.append(_WLBE[ergebnis])
        fibs.append(_parse_fib(z[5] if len(z) > 5 else ""))
        dates.append(_parse_date(z[3] if len(z) > 3 else ""))
    n = len(r_values)
    return r_values, fibs, [1.0] * n, [""] * n, dates


def load_trades_raw(
    csv_path: str,
) -> Tuple[List[float], List[FibValue], List[Optional[float]], List[str], List[Optional[datetime]]]:
    """Liest eine Trade-CSV ein und gibt
    (r_values, fibs, trade_risks, fund_bias_raw, dates) zurueck.

    Alle fuenf Listen sind gleich lang und index-parallel.
    """
    if ist_wlbe_datei(csv_path):
        raise ValueError(
            "Diese Datei ist im W/L/BE-Format (Spalte 3 = W/L/BE, keine R-Werte). "
            "Dieser Tab braucht R-Werte - das W/L/BE-Format ist nur im "
            "KPI-Robustheit-Tab auswertbar (dort: n, W, L, BE, Winrate)."
        )
    r_values: List[float] = []
    fibs: List[FibValue] = []
    trade_risks: List[Optional[float]] = []
    fund_bias_raw: List[str] = []
    dates: List[Optional[datetime]] = []

    try:
        f = open(csv_path, newline="", encoding="utf-8")
        rows = list(csv.reader(f))
        f.close()
    except UnicodeDecodeError:
        f = open(csv_path, newline="", encoding="cp1252")
        rows = list(csv.reader(f))
        f.close()

    for row in rows:
        if not row:
            continue
        r_values.append(_parse_r(row[0] if len(row) > 0 else ""))
        fibs.append(_parse_fib(row[1] if len(row) > 1 else ""))
        trade_risks.append(_parse_trade_risk(row[2] if len(row) > 2 else ""))
        dates.append(_parse_date(row[3] if len(row) > 3 else ""))
        fund_bias_raw.append(_parse_fund_bias_raw(row[4] if len(row) > 4 else ""))

    return r_values, fibs, trade_risks, fund_bias_raw, dates


def load_r_values_and_fibs(csv_path: str) -> Tuple[List[float], List[FibValue]]:
    """Abwaertskompatibler Zugang, nur R-Werte und Fib-Werte."""
    r_values, fibs, _trade_risks, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    return r_values, fibs

