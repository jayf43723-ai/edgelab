"""
KPI-Tab-Adapter (Spezifikation Abschnitt H, finale Version).

Der KPI-Tab zeigt jetzt den Veraenderung%-Robustheitstest (Ebene 2 der
alten KPI-Ersetzung, siehe kpi_ersetzung.py) - NICHT mehr die Weiterlauf-
Tabelle (die ist in Fib-Statistiken umgezogen, siehe weiterlauf_ci_adapter.py).

Bewusst UNABHAENGIG vom Dashboard: dieser Adapter veraendert an keiner
Stelle die normalen Trades, die fuer Dashboard/Teilprofite verwendet
werden - er arbeitet nur mit einer eigenen, lokalen Kopie fuer die
Robustheitstabelle.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .effective_return import build_effective_r_values
from .fib_stats import gesetzt_counts
from .kpi_ersetzung import (
    ErsetzungsEinstellungen,
    GewinnRNormalisierung,
    basis_zeile,
    pool_konfidenzintervalle,
    pool_uebersicht,
    robustheitstabelle,
    wende_gewinn_r_normalisierung_an,
)
from .loader import ist_wlbe_datei, load_trades_raw, load_trades_wlbe
from .trade_kpis import winners
from .types import parse_mode_label, risk_percent_to_fraction


def compute_kpi_robustheit_results(
    csv_path: str,
    mode_label: str,
    risk_percent: float,
    einstellungen: ErsetzungsEinstellungen,
    schritt: int = 5,
    normalisierung: Optional[GewinnRNormalisierung] = None,
) -> Dict[str, object]:
    """Berechnet die Robustheitstabelle plus die Gruppenanzahl-Anzeige
    (Fib1/Fib2/Fib3, Insgesamt Gewinner) fuer den KPI-Tab.

    normalisierung (Ebene 1, optional): wird - falls angegeben - auf eine
    lokale Kopie von R_effektiv angewendet, BEVOR Ebene 2 laeuft (exakt
    die Altcode-Reihenfolge). Bleibt normalisierung=None, verhaelt sich
    diese Funktion exakt wie zuvor.
    """
    mode = parse_mode_label(mode_label)
    risk = risk_percent_to_fraction(risk_percent)

    # W/L/BE-Datei (keine R-Werte, siehe loader.load_trades_wlbe): nur Zaehlungen
    # und Winrate sind aussagekraeftig; Ebene 1 (Gewinn-R) ist ohne R-Werte
    # nicht anwendbar und wird ignoriert.
    ohne_r = ist_wlbe_datei(csv_path)
    if ohne_r:
        r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_wlbe(csv_path)
        normalisierung = None
    else:
        r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)
    if normalisierung is not None:
        r_effektiv = wende_gewinn_r_normalisierung_an(r_effektiv, fibs, normalisierung)

    tabelle = robustheitstabelle(r_effektiv, fibs, risk, mode, einstellungen, schritt=schritt)
    ges = gesetzt_counts(fibs)
    ci = pool_konfidenzintervalle(fibs)
    basis = basis_zeile(r_effektiv, risk, mode)
    pools = pool_uebersicht(r_effektiv, fibs, einstellungen)

    return {
        "kpi_tabelle": tabelle,
        "fib1": ges[1],
        "fib2": ges[2],
        "fib3": ges[3],
        "insgesamt_gewinner": len(winners(r_effektiv)),
        "konfidenzintervalle": ci,
        # NEU (siehe Chat): Basis = 0 % (nichts ersetzt, nach Ebene 1),
        # Pool-Uebersicht = eindeutige Definition + Bestand der Pools,
        # risk = fuer die EINE R->Prozent-Umrechnung bei der Anzeige.
        "basis": basis,
        "pools": pools,
        "risk": risk,
        "ohne_r": ohne_r,
    }
