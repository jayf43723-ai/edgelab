"""
Equity-Kurve, Drawdown und Ulcer Index (Spezifikation Teil 2).

Das ist die EINZIGE Stelle im Rechenkern, die eine Equity-Kurve erzeugt.
Max DD, Avg DD, Avg/Max Trades in DD und Ulcer Index lesen ausschliesslich
das Ergebnis von build_equity_curve()/compute_drawdown() - sie berechnen
niemals selbst eine eigene Equity (Teil 2, Abschnitt 4 und 20).

Alle Werte sind Dezimalanteile: 1.0 = 100 % Startkapital. Die Umrechnung
in Prozent fuer die Anzeige ist Aufgabe der GUI (Teil 1, Abschnitt 2/10),
siehe types.fraction_to_percent() als Hilfsfunktion dafuer.
"""
from __future__ import annotations

from typing import List, Sequence

from .types import DrawdownPhase, DrawdownResult, RMultiple, RiskFraction, RiskMode

START_EQUITY = 1.0  # entspricht 100 %


def build_equity_curve(
    r_values: Sequence[RMultiple],
    risk: RiskFraction,
    mode: RiskMode,
) -> List[float]:
    """Teil 2, Abschnitte 1-3.

    Rueckgabe hat len(r_values) + 1 Eintraege. Index 0 ist immer
    START_EQUITY (1.0 = 100 %, vor dem ersten Trade). Danach ein Wert
    nach jedem Trade.

    FEST:       equity[i] = equity[i-1] + r * risk
    DYNAMISCH:  equity[i] = equity[i-1] * (1 + r * risk)

    `mode` hat bewusst KEINEN Default (Teil 3, Abschnitt 15 / Teil 5,
    Abschnitt 4: kein Modus darf intern heimlich erzwungen werden).
    """
    equity = [START_EQUITY]
    for r in r_values:
        prev = equity[-1]
        if mode == RiskMode.FEST:
            equity.append(prev + r * risk)
        elif mode == RiskMode.DYNAMISCH:
            equity.append(prev * (1.0 + r * risk))
        else:
            raise ValueError(f"Unbekannter Risiko-Modus: {mode!r}")
    return equity


def compute_drawdown(equity: Sequence[float]) -> DrawdownResult:
    """Teil 2, Abschnitte 5-13.

    `equity` muss die volle Kurve inkl. Startwert (Index 0) sein, wie sie
    build_equity_curve() zurueckgibt.

    Running Peak: hoechster Equity-Wert bis zu diesem Punkt (Abschnitt 5).
    DD je Punkt: equity/peak - 1 (Abschnitt 6).
    Eine Drawdown-Phase beginnt, wenn Equity < Peak, und endet bei einem
    neuen Allzeithoch (Abschnitt 8). Fuer Avg DD / Avg Trades in DD zaehlt
    NUR der tiefste Punkt bzw. die Laenge jeder Phase, nicht jeder
    einzelne Underwater-Punkt (Abschnitte 9 und 12).
    """
    if not equity:
        raise ValueError("Equity-Kurve darf nicht leer sein.")

    peaks: List[float] = []
    peak = equity[0]
    for e in equity:
        if e > peak:
            peak = e
        peaks.append(peak)

    drawdown_curve = [
        (e / p - 1.0) if p else 0.0 for e, p in zip(equity, peaks)
    ]

    phases: List[DrawdownPhase] = []
    in_phase = False
    phase_start = 0
    phase_peak = equity[0]
    phase_trough_idx = 0
    phase_trough_val = equity[0]

    def close_phase(end_index: "int | None") -> DrawdownPhase:
        trough_depth = 1.0 - (phase_trough_val / phase_peak) if phase_peak else 0.0
        trades_in_phase = (end_index if end_index is not None else len(equity) - 1) - phase_start
        return DrawdownPhase(
            start_index=phase_start,
            trough_index=phase_trough_idx,
            end_index=end_index,
            peak=phase_peak,
            trough=phase_trough_val,
            trough_depth=trough_depth,
            trades_in_phase=trades_in_phase,
        )

    for i in range(1, len(equity)):
        if drawdown_curve[i] < 0:
            if not in_phase:
                in_phase = True
                phase_start = i
                phase_peak = peaks[i]
                phase_trough_idx = i
                phase_trough_val = equity[i]
            elif equity[i] < phase_trough_val:
                phase_trough_val = equity[i]
                phase_trough_idx = i
        else:
            if in_phase:
                phases.append(close_phase(end_index=i))
                in_phase = False

    if in_phase:
        phases.append(close_phase(end_index=None))

    if phases:
        max_dd = max(p.trough_depth for p in phases)
        avg_dd = sum(p.trough_depth for p in phases) / len(phases)
        avg_trades_in_dd = sum(p.trades_in_phase for p in phases) / len(phases)
        max_trades_in_dd = max(p.trades_in_phase for p in phases)
    else:
        # Teil 2, Abschnitt 10: keine Drawdowns -> 0 %, nicht None.
        max_dd = 0.0
        avg_dd = 0.0
        avg_trades_in_dd = 0.0
        max_trades_in_dd = 0

    return DrawdownResult(
        equity_curve=list(equity),
        peaks=peaks,
        drawdown_curve=drawdown_curve,
        phases=phases,
        max_dd=max_dd,
        avg_dd=avg_dd,
        avg_trades_in_dd=avg_trades_in_dd,
        max_trades_in_dd=max_trades_in_dd,
    )


def ulcer_index(drawdown_curve: Sequence[float]) -> float:
    """Teil 2, Abschnitte 14-15.

    Wurzel aus dem Mittelwert der quadrierten Drawdowns ueber JEDEN
    Punkt der Kurve (auch 0 %-Drawdown-Punkte) - nicht nur ueber die
    Phasen-Tiefpunkte wie bei Avg DD.

    Anmerkung/Annahme: der Startpunkt (Index 0, Drawdown immer 0) wird
    mitgezaehlt, da die Spezifikation "jeder Equity-Punkt" verlangt und
    keine Ausnahme fuer den Startwert nennt. Bei laengeren Trade-Serien
    hat das nur vernachlaessigbaren Einfluss.
    """
    if not drawdown_curve:
        return 0.0
    squared = [d * d for d in drawdown_curve]
    return (sum(squared) / len(squared)) ** 0.5
