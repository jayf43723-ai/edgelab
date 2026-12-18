"""
Teilprofite-Adapter: verbindet den neuen Rechenkern mit der BESTEHENDEN
CustomTkinter-Anzeige (app.py::run_teilprofite()), ohne die Render-
Funktion selbst anzufassen. Analog zu dashboard_adapter.py.

PIPELINE (Teil 4/Abschnitt E): Original-Trades -> R_effektiv (Abschnitt D1)
-> Teilprofit-Transformation (Abschnitt E) -> DIESELBEN KPI-Funktionen wie
im Dashboard, nur auf der transformierten Liste. Keine eigene KPI-Welt
fuer Teilprofite (Teil 4, Abschnitt 9).

WICHTIGER UNTERSCHIED ZUM ALTCODE:
run_teilprofite() hat die Renditen bisher ZUSAETZLICH durch
engine.wende_gewinn_r_an() veraendert, wenn im KPI-Tab Einstellungen
vorhanden waren (siehe Kommentar im Altcode selbst: "Teilprofite hat
das bisher nie gemacht... hier jetzt identisch zu run_analysis()
angewendet" - das war der Versuch, eine Dashboard/Teilprofite-Abweichung
zu reparieren, indem BEIDE Tabs kontaminiert wurden). Dieser Adapter
macht weder das eine noch das andere - KPI-Ersetzung existiert nicht
mehr (Abschnitt E), Teilprofite nutzt ausschliesslich die eigene
Fib1/Fib2-Transformation.

ACHTUNG - ANDERE EINHEITEN-KONVENTION ALS DASHBOARD:
Die bestehende Render-Funktion in app.py zeigt "avg_win" OHNE eigene
*100-Multiplikation an (f"{kpi_data.get('avg_win', 0):.2f}%"), waehrend
update_summary() (Dashboard) *100 SELBST rechnet. Das ist eine bereits
im Altcode bestehende Inkonsistenz zwischen den beiden Tabs - dieser
Adapter liefert deshalb "avg_win" BEREITS als fertige Prozentzahl
(z.B. 1.79 fuer "1.79%"), waehrend "drawdown"/"avg_drawdown"/
"risk_of_ruin" weiterhin als Dezimalanteil geliefert werden (dort *100
in der Render-Funktion). Beides ist unten im Code kommentiert.

WICHTIGE LUECKE, DIE NOCH GEKLAERT WERDEN MUSS (siehe Chat):
Nach Abschnitt E brauchen Fib1/Fib2 je einen FESTEN R-Level (z.B. 1.5R,
2.6R) zusaetzlich zu Prozent/Haeufigkeit. Im bisherigen Teilprofite-Tab
(Screenshot 3) gibt es dafuer KEIN Eingabefeld - nur Prozent% und
Haeufigkeit. Die einzige Stelle im Altprogramm, an der R-Level-artige
Werte eingegeben wurden (Screenshot 4: "1,x Gewinn", "2,x Gewinn"),
gehoerte zur inzwischen gestrichenen KPI-Ersetzung. Diese Funktion
nimmt die R-Level deshalb als EXPLIZITE Parameter entgegen (kein
Default) - die GUI braucht dafuer vermutlich zwei neue Eingabefelder.
"""
from __future__ import annotations

from typing import Dict, Optional

from .effective_return import build_effective_r_values
from .equity import build_equity_curve, compute_drawdown
from .loader import load_trades_raw
from .risk_of_ruin import risk_of_ruin as compute_risk_of_ruin
from .teilprofit import TeilprofitStufe, apply_teilprofit
from .trade_kpis import (
    average_loss,
    average_win,
    break_evens,
    expected_value,
    losers,
    profit_factor,
    sharpe_ratio,
    winners,
    winrate,
)
from .types import parse_mode_label, risk_percent_to_fraction
from .dashboard_adapter import DEFAULT_ROR_SIMULATIONS


def compute_teilprofit_results(
    csv_path: str,
    mode_label: str,
    risk_percent: float,
    verlustniveau_percent: float,
    fib1_r_level: float,
    fib1_percent: float,
    fib1_haeufigkeit: int,
    fib2_r_level: float,
    fib2_percent: float,
    fib2_haeufigkeit: int,
    fib3_r_level: Optional[float] = None,
    ror_simulations: int = DEFAULT_ROR_SIMULATIONS,
    ror_num_trades: Optional[int] = None,
) -> Dict[str, object]:
    """Berechnet alle Teilprofite-Kennzahlen ueber den neuen Rechenkern.

    Rueckgabe-Dict passt zu app.py::run_teilprofite() (siehe Modul-
    Docstring fuer die Einheiten-Feinheiten je Schluessel).
    """
    mode = parse_mode_label(mode_label)
    risk = risk_percent_to_fraction(risk_percent)
    verlustniveau = risk_percent_to_fraction(verlustniveau_percent)

    r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    # User-Vorgabe: jede Position gleich behandeln (1 % Trade-Risiko), die
    # 0,5-Werte aus CSV-Spalte 2 werden ignoriert.
    trade_risiken = [1.0] * len(trade_risiken)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)

    fib1 = TeilprofitStufe(r_level=fib1_r_level, prozent=fib1_percent, haeufigkeit=fib1_haeufigkeit)
    fib2 = TeilprofitStufe(r_level=fib2_r_level, prozent=fib2_percent, haeufigkeit=fib2_haeufigkeit)
    # Fehlende Risiko-Werte wurden bereits oben in build_effective_r_values()
    # abgefangen (wirft dort einen Fehler) - kein zusaetzlicher Standardwert
    # hier noetig oder erlaubt (siehe Chat: nie automatisch ersetzen).
    transformiert = apply_teilprofit(r_effektiv, fibs, trade_risiken, fib1, fib2, fib3_r_level=fib3_r_level)

    equity = build_equity_curve(transformiert, risk, mode)
    dd = compute_drawdown(equity)

    wr = winrate(transformiert)
    ev_r = expected_value(transformiert)
    avg_win_r = average_win(transformiert)
    pf = profit_factor(transformiert)
    sharpe = sharpe_ratio(transformiert, risk)

    num_trades = ror_num_trades if ror_num_trades is not None else len(transformiert)
    avg_loss_r = average_loss(transformiert)
    ror = 0.0
    if wr is not None and avg_win_r is not None and avg_loss_r is not None and num_trades > 0:
        ror = compute_risk_of_ruin(
            winrate=wr,
            avg_win=avg_win_r,
            avg_loss=avg_loss_r,
            risk=risk,
            mode=mode,
            verlustniveau=verlustniveau,
            num_trades=num_trades,
            simulations=ror_simulations,
        )

    return {
        "trades": len(transformiert),
        "wins": len(winners(transformiert)),
        "losses": len(losers(transformiert)),
        "be": len(break_evens(transformiert)),
        "winrate": wr or 0.0,
        "ev": (ev_r * risk) if ev_r is not None else 0.0,
        # ACHTUNG: hier BEREITS *100 (fertige Prozentzahl), siehe Modul-
        # Docstring - anders als bei Dashboard/avg_win!
        "avg_win": (avg_win_r * risk * 100.0) if avg_win_r is not None else 0.0,
        # NEU (siehe Chat): Avg Win/Loss INTERN als reine R-Werte; Anzeige-
        # Prozent = core_kpis.r_to_account_pct(R, risk) - die einzige
        # Umrechnung. "avg_win" oben bleibt unveraendert (Desktop-Kompat.,
        # bereits *100 - genau diese Mischung der Einheiten ist der Grund
        # fuer die neuen R-Schluessel).
        "avg_win_r": avg_win_r if avg_win_r is not None else 0.0,
        "avg_loss_r": avg_loss_r if avg_loss_r is not None else 0.0,
        "risk": risk,
        "drawdown": dd.max_dd,
        "avg_drawdown": dd.avg_dd,
        "risk_of_ruin": ror,
        "profit_factor": pf,
        "sharpe": sharpe or 0.0,
        "equity_curve": [e * 100.0 for e in equity],
        "drawdown_curve": dd.drawdown_curve,
    }


def compute_teilprofit_sweep(
    csv_path: str,
    mode_label: str,
    risk_percent: float,
    fib1_r_level: float,
    fib2_r_level: float,
    schritt: int = 10,
    haeufigkeit: int = 1,
    fib3_r_level: Optional[float] = None,
) -> Dict[str, object]:
    """Parameter Sweep fuer Teilprofite: alle (Fib1 %, Fib2 %)-Kombinationen
    in `schritt`-Schritten (0..100) mit Fib1 + Fib2 <= 100, bewertet nach EV.

    Wie im Altcode (run_teilprofite_sweep): Haeufigkeit 1 fuer beide Stufen;
    bei gleichem EV gewinnt die ERSTE Kombination in der Reihenfolge
    Fib1 aufsteigend, dann Fib2 aufsteigend. Neu gegenueber dem Altcode:
    laeuft komplett ueber den Rechenkern (R_effektiv -> Teilprofit-
    Transformation -> dieselben KPI-Funktionen wie sonst), die R-Level
    kommen aus dem Formular statt aus stillen Engine-Standardwerten.

    Daten werden EINMAL geladen; pro Kombination nur Transformation +
    Equity + Drawdown (kein Risk of Ruin - der wird fuer den Sweep nicht
    gebraucht und waere pro Kombination teuer).
    """
    if schritt <= 0 or 100 % schritt != 0:
        raise ValueError("schritt muss ein Teiler von 100 sein (z.B. 10).")

    mode = parse_mode_label(mode_label)
    risk = risk_percent_to_fraction(risk_percent)

    r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    # User-Vorgabe: jede Position gleich behandeln (1 % Trade-Risiko), die
    # 0,5-Werte aus CSV-Spalte 2 werden ignoriert.
    trade_risiken = [1.0] * len(trade_risiken)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)

    werte = list(range(0, 101, schritt))
    zeilen = []
    best = None
    for p1 in werte:
        for p2 in werte:
            if p1 + p2 > 100:
                continue
            fib1 = TeilprofitStufe(r_level=fib1_r_level, prozent=float(p1), haeufigkeit=haeufigkeit)
            fib2 = TeilprofitStufe(r_level=fib2_r_level, prozent=float(p2), haeufigkeit=haeufigkeit)
            transformiert = apply_teilprofit(r_effektiv, fibs, trade_risiken, fib1, fib2, fib3_r_level=fib3_r_level)
            dd = compute_drawdown(build_equity_curve(transformiert, risk, mode))
            ev_r = expected_value(transformiert)
            wr = winrate(transformiert)
            zeile = {
                "fib1": p1,
                "fib2": p2,
                "ev": (ev_r * risk) if ev_r is not None else 0.0,
                "winrate": wr or 0.0,
                "max_dd": dd.max_dd,
            }
            zeilen.append(zeile)
            if best is None or zeile["ev"] > best["ev"]:
                best = zeile

    return {"zeilen": zeilen, "best": best}
