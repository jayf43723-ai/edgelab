"""Zentrale Kern-Kennzahlen - EINE Quelle fuer Dashboard UND Robustheitstabelle.

Siehe Chat: die komplette Robustheitstabelle muss in jeder Zeile dieselben
Kennzahl-Funktionen verwenden wie das normale Dashboard, keine separaten
Formeln in der Tabelle. Deshalb rechnen dashboard_adapter.compute_dashboard_
results() und kpi_ersetzung.robustheitstabelle() beide ueber
compute_core_kpis().

Einheiten-Regel (siehe Chat): Avg Win / Avg Loss werden INTERN
ausschliesslich als R-Werte gefuehrt (avg_win_r / avg_loss_r, R_effektiv-
Mittelwerte). Die Umrechnung auf Prozent fuer die Anzeige passiert an
GENAU EINER Stelle: r_to_account_pct() = R * Risiko * 100. Nirgends sonst
wird ein Avg-Wert mit 100 multipliziert - das verhindert die doppelte
bzw. fehlende Umrechnung (z.B. 1,90R faelschlich als "189,90%" statt
"1,90%" bei 1% Risiko).
"""
from __future__ import annotations

from typing import Dict, Optional, Sequence

from .equity import build_equity_curve, compute_drawdown, ulcer_index
from .trade_kpis import (
    average_loss,
    average_win,
    break_evens,
    expected_value,
    losers,
    max_consecutive_losses,
    sharpe_ratio,
    trades_until_3_consecutive_losses,
    winners,
    winrate,
)
from .types import RiskFraction, RiskMode, RMultiple


def r_to_account_pct(r_value: Optional[float], risk: RiskFraction) -> Optional[float]:
    """Einzige Umrechnung R -> Konto-Prozent fuer die Anzeige:
    R * Risiko * 100 (Risiko als Bruch, z.B. 0.01 fuer 1%).

    Beispiel: Avg Win 1,90 R bei 1% Risiko -> 1,90 (also "1,90%").
    None bleibt None.
    """
    if r_value is None:
        return None
    return r_value * risk * 100.0


def compute_core_kpis(
    r_effektiv: Sequence[RMultiple],
    risk: RiskFraction,
    mode: RiskMode,
) -> Dict[str, object]:
    """Alle Kern-Kennzahlen einer R_effektiv-Liste.

    Winrate = Gewinner / (Gewinner + Verlierer), Break Even zaehlt NICHT
    mit (siehe trade_kpis.winrate). Alle Avg-/EV-Werte sind R-Werte.
    """
    equity = build_equity_curve(r_effektiv, risk, mode)
    dd = compute_drawdown(equity)
    return {
        "n": len(r_effektiv),
        "winners": len(winners(r_effektiv)),
        "losers": len(losers(r_effektiv)),
        "be": len(break_evens(r_effektiv)),
        "winrate": winrate(r_effektiv),
        "ev_r": expected_value(r_effektiv),
        "avg_win_r": average_win(r_effektiv),
        "avg_loss_r": average_loss(r_effektiv),
        "max_dd": dd.max_dd,
        "avg_dd": dd.avg_dd,
        "avg_dd_trades": dd.avg_trades_in_dd,
        "max_trades_dd": dd.max_trades_in_dd,
        "max_consecutive_losses": max_consecutive_losses(r_effektiv),
        "trades_bis_3_cons_losses": trades_until_3_consecutive_losses(r_effektiv),
        "sharpe": sharpe_ratio(r_effektiv, risk),
        "ulcer_index": ulcer_index(dd.drawdown_curve),
        "equity": equity,
        "drawdown_curve": dd.drawdown_curve,
    }
