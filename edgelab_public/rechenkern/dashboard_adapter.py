"""
Dashboard-Adapter: verbindet den neuen Rechenkern mit der BESTEHENDEN
CustomTkinter-Anzeige (app.py::update_summary()), ohne die Render-
Funktion selbst anzufassen.

Warum ein Adapter statt update_summary() umzuschreiben:
`update_summary(results)` in app.py erwartet ein flaches Dict mit
bestimmten Schluesseln (siehe unten). Dieser Adapter liefert genau
dieses Dict, aber komplett aus dem neuen Rechenkern berechnet - die
CustomTkinter-Widgets selbst bleiben unangetastet (Teil 1, Punkt 12:
bestehendes Design/Navigation bleibt erhalten).

WICHTIGER UNTERSCHIED ZUM ALTCODE:
engine_v2.py::statistik_dataframe() hat bisher, wenn kpi_settings
gesetzt waren, die Dashboard-Trades zusaetzlich durch
wende_gewinn_r_an() (Teil der KPI-Ersetzung) veraendert - das
widerspricht Teil 6 ("Dashboard nutzt die normalen urspruenglichen
Trades"). Dieser Adapter macht das NICHT: Dashboard-Werte kommen
ausschliesslich aus R_effektiv, ohne jede Teilprofit-/KPI-Ersetzungs-
Transformation.

ERWARTETE SCHLUESSEL (aus app.py::update_summary() UND update_table()
abgelesen):
  trades          -> Liste von Dezimalanteilen (R_effektiv * risk, z.B.
                     0.0228 = 2.28 %) - update_table() zeigt sie direkt
                     als "trade*100" an, KEIN Roh-R!
  winner          -> int
  loser           -> int
  avg_win         -> float, Dezimalanteil (z.B. 0.0228 = 2.28 %)
  avg_loss        -> float, Dezimalanteil, POSITIV
  best_trade      -> float, Dezimalanteil
  drawdown        -> float, Dezimalanteil (Max DD)
  avg_drawdown    -> float, Dezimalanteil (Avg DD)
  avg_dd_trades   -> float
  max_trades_dd   -> int
  max_consecutive_losses -> int
  risk_of_ruin    -> float, Dezimalanteil
  trades_bis_3_cons_losses -> int ODER None (siehe Hinweis unten)
  sharpe          -> float
  ulcer_index     -> float
  equity          -> Liste, PROZENT-Einheiten (100.0 = Start, NICHT 1.0!)
                     fuer den Chart (update_summary() plottet sie direkt,
                     Achsentitel ist bereits "Return %" - im Altcode kam
                     hier faelschlich eine Euro-Kapitalkurve rein trotz
                     "%"-Achsenbeschriftung, siehe Abschnitt G)
  drawdown_curve  -> Liste, Dezimalanteile <= 0 (wird von update_summary()
                     selbst *100 gerechnet - hier NICHT vorskalieren)
  fibs            -> Liste von {"gesetzt":..., "geworden":...} oder None,
                     index-parallel zu "trades" - fuer die Fib-Spalte in
                     der Trade-Tabelle (update_table())

HINWEIS zu trades_bis_3_cons_losses:
Kommt nach Teil 3 Abschnitt 19 als None zurueck, wenn 3 Verluste in
Folge nie vorkommen - die Anzeige soll dafuer "-" zeigen, nicht "0".
app.py::update_summary() macht das aktuell NICHT richtig
(f"{get('trades_bis_3_cons_losses', 0):.0f}" wuerde bei None sogar
abstuerzen, da der Schluessel ja vorhanden waere). Diese eine Zeile in
update_summary() muss mit angepasst werden - siehe INTEGRATION.md.
"""
from __future__ import annotations

from typing import Dict, Optional

from .core_kpis import compute_core_kpis
from .effective_return import build_effective_r_values
from .loader import load_trades_raw
from .risk_of_ruin import risk_of_ruin as compute_risk_of_ruin
from .trade_kpis import (
    average_loss,
    average_win,
    best_trade,
    losers,
    max_consecutive_losses,
    sharpe_ratio,
    trades_until_3_consecutive_losses,
    winners,
    winrate,
)
from .types import RiskMode, parse_mode_label, risk_percent_to_fraction

# Bewusst hartcodiert, bis es eine eigene GUI-Einstellung dafuer gibt
# (siehe Rueckfrage im Chat). Maximalwert per Abschnitt D3.
DEFAULT_ROR_SIMULATIONS = 1000


def compute_dashboard_results(
    csv_path: str,
    mode_label: str,
    risk_percent: float,
    verlustniveau_percent: float,
    ror_simulations: int = DEFAULT_ROR_SIMULATIONS,
    ror_num_trades: Optional[int] = None,
) -> Dict[str, object]:
    """Berechnet alle Dashboard-Kennzahlen ueber den neuen Rechenkern.

    `mode_label` ist bewusst der rohe String aus der GUI-Dropdown
    ("Fest" / "Dynamisch"), damit an dieser einen Stelle - und nur hier -
    die Umwandlung in RiskMode passiert.
    """
    mode = parse_mode_label(mode_label)

    risk = risk_percent_to_fraction(risk_percent)
    verlustniveau = risk_percent_to_fraction(verlustniveau_percent)

    r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    # User-Vorgabe: jede Position gleich behandeln (1 % Trade-Risiko). Die
    # 0,5-Werte aus CSV-Spalte 2 werden fuer Dashboard/Teilprofite ignoriert,
    # damit beide Tabs mit identischen Positionsgroessen vergleichbar sind.
    trade_risiken = [1.0] * len(trade_risiken)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)

    # EINE gemeinsame Kennzahl-Quelle fuer Dashboard UND Robustheitstabelle
    # (core_kpis.compute_core_kpis) - keine separaten Formeln mehr.
    core = compute_core_kpis(r_effektiv, risk, mode)
    equity = core["equity"]
    avg_win_r = core["avg_win_r"]
    avg_loss_r = core["avg_loss_r"]
    best_r = best_trade(r_effektiv)
    wr = core["winrate"]

    num_trades = ror_num_trades if ror_num_trades is not None else len(r_effektiv)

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

    fibs_dict_format = [
        {"gesetzt": f[0], "geworden": f[1]} if f is not None else None
        for f in fibs
    ]

    return {
        "trades": [r * risk for r in r_effektiv],
        "fibs": fibs_dict_format,
        "winner": core["winners"],
        "loser": core["losers"],
        # ACHTUNG Einheiten: avg_win/avg_loss/best_trade sind hier bereits
        # * risk (Dezimalanteil), weil update_summary() sie direkt *100
        # zur Anzeige nimmt. RoR oben bekommt dagegen bewusst die
        # unskalierten R-Werte, weil risk_of_ruin() selbst mit risk
        # multipliziert (Teil 2, Abschnitt 19) - siehe D1-Einheitentabelle.
        "avg_win": (avg_win_r * risk) if avg_win_r is not None else 0.0,
        "avg_loss": (avg_loss_r * risk) if avg_loss_r is not None else 0.0,
        # NEU (siehe Chat): Avg Win/Loss INTERN als reine R-Werte. Die Anzeige
        # in Prozent ist core_kpis.r_to_account_pct(avg_*_r, risk) - die
        # einzige Umrechnung. "avg_win"/"avg_loss" oben bleiben unveraendert
        # (Desktop-Kompatibilitaet, = R * risk als Dezimalanteil).
        "avg_win_r": avg_win_r if avg_win_r is not None else 0.0,
        "avg_loss_r": avg_loss_r if avg_loss_r is not None else 0.0,
        "risk": risk,
        "best_trade": (best_r * risk) if best_r is not None else 0.0,
        "drawdown": core["max_dd"],
        "avg_drawdown": core["avg_dd"],
        "avg_dd_trades": core["avg_dd_trades"],
        "max_trades_dd": core["max_trades_dd"],
        "max_consecutive_losses": core["max_consecutive_losses"],
        "risk_of_ruin": ror,
        "trades_bis_3_cons_losses": core["trades_bis_3_cons_losses"],
        "sharpe": core["sharpe"] or 0.0,
        "ulcer_index": core["ulcer_index"],
        # Fuer den Equity-Chart in update_summary() - siehe Modul-Docstring.
        "equity": [e * 100.0 for e in equity],
        "drawdown_curve": core["drawdown_curve"],
    }
