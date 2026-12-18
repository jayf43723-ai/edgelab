"""
Fib-Statistiken-Adapter (Spezifikation Teil 4/6, Abschnitt A/H).

WICHTIGER UNTERSCHIED ZU DEN ANDEREN ADAPTERN: Hier gibt es (anders als
beim KPI-Tab) eine bereits vorhandene, wiederverwendbare Render-Funktion
- app.py::update_fib_side(side, results). Dieser Adapter liefert deshalb
GENAU das Dict-Format, das diese Funktion bereits erwartet (durch
Code-Pruefung von update_fib_side() UND der Ur-Funktion
engine_v2.py::fib_kombinationen()/weiterlauf() ermittelt):

  results = {
    "winner": int, "loser": int, "be": int, "winrate": float (0-1),
    "kombinationen": {"1,1": {"anzahl": n, "quote": pct}, ...},
    "fib_stats": {
        "gesetzt":  {"FIB 1": {"anzahl": n, "prozent": pct}, ...},
        "gelaufen": {"FIB 1": {"anzahl": n, "prozent": pct}, ...},
    },
    "weiterlauf": {
        "1_auf_2": {"anzahl": n, "prozent": pct},
        "1_auf_3": {"anzahl": n, "prozent": pct},
        "2_auf_3": {"anzahl": n, "prozent": pct},
    },
    "trades": [...],  # von update_fib_side() nicht wirklich verwendet, nur fuer den Required-Keys-Check
    "fibs": [{"r":..., "gesetzt":..., "geworden":...} oder None, ...],
  }

WICHTIG zu den Nennern: "quote"/"prozent" bei kombinationen/gesetzt/
gelaufen nutzen als Nenner IMMER die Gesamtzahl aller fib-gueltigen
Trades (nicht Wins, nicht die jeweilige Fib-Gruppe) - exakt wie im
Altcode (engine_v2.py::fib_kombinationen). NUR bei "weiterlauf" gilt
die gruppenspezifische Nenner-Regel aus Teil 4 (Fib-1-Anzahl fuer
1->2/1->3, Fib-2-Anzahl fuer 2->3).

Der Tab hat laut Screenshot zwei nebeneinanderliegende Panels mit je
einem "Auswahl:"-Dropdown, der im Altcode (app.py, "FIB SIDES") die
Trades nach ihrem TRADE-EIGENEN Risiko (CSV-Spalte 2) filtert - "ins"
= alle Trades, "1 %"/"0,5 %" = nur Trades mit passendem Risiko-Anteil.
"""
from __future__ import annotations

import math
from typing import Dict, Optional

from .effective_return import build_effective_r_values
from .fib_stats import combination_counts, gesetzt_counts, geworden_counts, weiterlauf
from .loader import load_trades_raw
from .trade_kpis import break_evens, losers, winners, winrate as _winrate


def compute_fib_statistiken_results(
    csv_path: str, risk_filter: Optional[float] = None
) -> Dict[str, object]:
    """Berechnet ein Fib-Statistiken-Panel im von update_fib_side()
    erwarteten Format.

    `risk_filter`: None = alle Trades ("ins"), sonst nur Trades mit
    passendem trade-eigenem Risiko-Anteil (z.B. 1.0 oder 0.5).
    """
    r_roh, fibs, trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)

    if risk_filter is not None:
        indices = [
            i for i, tr in enumerate(trade_risiken)
            if tr is not None and math.isclose(tr, risk_filter)
        ]
        r_effektiv = [r_effektiv[i] for i in indices]
        fibs = [fibs[i] for i in indices]

    gesamt = sum(1 for f in fibs if f is not None)

    komb_counts = combination_counts(fibs)
    ges_counts = gesetzt_counts(fibs)
    gel_counts = geworden_counts(fibs)
    wl = weiterlauf(fibs)

    def _pct(n: int) -> float:
        return (n / gesamt * 100.0) if gesamt else 0.0

    kombinationen = {
        f"{g},{l}": {"anzahl": komb_counts.get((g, l), 0), "quote": _pct(komb_counts.get((g, l), 0))}
        for g in (1, 2, 3)
        for l in (1, 2, 3)
    }

    fib_stats = {
        "gesetzt": {
            f"FIB {g}": {"anzahl": ges_counts[g], "prozent": _pct(ges_counts[g])}
            for g in (1, 2, 3)
        },
        "gelaufen": {
            f"FIB {l}": {"anzahl": gel_counts[l], "prozent": _pct(gel_counts[l])}
            for l in (1, 2, 3)
        },
    }

    weiterlauf_dict = {
        "1_auf_2": {
            "anzahl": komb_counts.get((1, 2), 0),
            "prozent": (wl["1->2"] * 100.0) if wl["1->2"] is not None else 0.0,
        },
        "1_auf_3": {
            "anzahl": komb_counts.get((1, 3), 0),
            "prozent": (wl["1->3"] * 100.0) if wl["1->3"] is not None else 0.0,
        },
        "2_auf_3": {
            "anzahl": komb_counts.get((2, 3), 0),
            "prozent": (wl["2->3"] * 100.0) if wl["2->3"] is not None else 0.0,
        },
    }

    fibs_dict_format = [
        {"r": r, "gesetzt": f[0], "geworden": f[1]} if f is not None else None
        for r, f in zip(r_effektiv, fibs)
    ]

    return {
        "winner": len(winners(r_effektiv)),
        "loser": len(losers(r_effektiv)),
        "be": len(break_evens(r_effektiv)),
        "winrate": _winrate(r_effektiv) or 0.0,
        "kombinationen": kombinationen,
        "fib_stats": fib_stats,
        "weiterlauf": weiterlauf_dict,
        "trades": r_effektiv,
        "fibs": fibs_dict_format,
    }
