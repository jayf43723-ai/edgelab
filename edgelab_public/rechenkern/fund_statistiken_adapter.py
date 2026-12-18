"""
Fund-Statistiken-Adapter (Spezifikation Teil 6 Abschnitt 5, Abschnitt F/I).

Liefert jetzt ALLE drei Bestandteile des Fund-Statistiken-Tabs aus einer
einzigen, autoritativen Berechnung (Teil 1, Grundprinzip: eine Kennzahl,
ein Ort):

1. Bestehend: WR / Trades / Ø-Jahr je der 11 Fund-Kategorien, sowie die
   drei Gruppen-Zusammenfassungen "Fund 0,5" / "Orange + Lila" /
   "Blau + Weiß" - 1:1 aus dem Altcode uebernommen
   (fund_stats.py::calculate_fund_statistics, app.py::compute_group_stats,
   app.py::compute_years_from_trades) und NICHT neu interpretiert.
   WICHTIG: nutzt ALLE Trades (Gewinner+Verlierer+BE) je Kategorie, nicht
   nur die fib-gueltigen - "wins" hier = R_effektiv > 0, unabhaengig vom
   Fib-Wert.
2. Neu (Teil 6, Abschnitt 5): "Fund Bias x Fib Weiterlauf" - N Fib1/
   Fib1->2/Fib1->3/N Fib2/Fib2->3 je Kategorie (nur fib-gueltige Trades).
3. Neu (Abschnitt F): "Fund Bias x Fib-Verteilung" - Fib1/Fib2/Fib3
   (= geworden-Zaehlung) je Kategorie (nur fib-gueltige Trades).

Fund-Bias-Zuordnung unveraendert aus fund_bias.py (1:1 aus dem Altcode
uebernommen, siehe Chat: "nicht neu interpretieren").
"""
from __future__ import annotations

from typing import Dict, List

from .date_utils import years_span
from .effective_return import build_effective_r_values
from .fib_stats import gesetzt_counts, geworden_counts, weiterlauf
from .fund_bias import FUND_CATEGORIES, classify_fund_bias_raw
from .loader import load_trades_raw

FUND_GROUPS = {
    "Fund 0,5": ["Hellgrün 1", "Dunkelgrün 1", "Hellgrün 2", "Dunkelgrün 2", "Rot", "Braun", "Gelb"],
    "Orange + Lila": ["Orange", "Lila"],
    "Blau + Weiß": ["Blau", "Weiß"],
}


def _fib_row_for(fib_subset) -> Dict[str, object]:
    wl = weiterlauf(fib_subset)
    ges = gesetzt_counts(fib_subset)
    gel = geworden_counts(fib_subset)
    return {
        "n_fib1": ges[1],
        "fib1_2": wl["1->2"],
        "fib1_3": wl["1->3"],
        "n_fib2": ges[2],
        "fib2_3": wl["2->3"],
        "n1": gel[1],
        "n2": gel[2],
        "n3": gel[3],
    }


def compute_fund_statistiken_results(csv_path: str) -> Dict[str, Dict[str, object]]:
    """Berechnet alle drei Fund-Statistiken-Bestandteile in einem Rutsch.

    Rueckgabe je Kategorie (und "Alle"): {
        "wr": float (Prozent, 0-100), "trades": int,
        "avg_trades_per_year": float,
        "n_fib1", "fib1_2", "fib1_3", "n_fib2", "fib2_3", "n1", "n2", "n3": ...
    }
    Zusaetzlich unter den Schluesseln "Fund 0,5"/"Orange + Lila"/
    "Blau + Weiß" dieselbe Struktur fuer die drei Gruppen-Zusammenfassungen.
    """
    r_roh, fibs, trade_risiken, fund_bias_raw, dates = load_trades_raw(csv_path)
    r_effektiv = build_effective_r_values(r_roh, trade_risiken)
    kategorien = [classify_fund_bias_raw(fb) for fb in fund_bias_raw]

    jahre = years_span(dates)

    def _wr_trades_jahr(indices: List[int]) -> Dict[str, float]:
        trades = len(indices)
        wins = sum(1 for i in indices if r_effektiv[i] > 0)
        wr = (wins / trades * 100.0) if trades else 0.0
        avg_pro_jahr = (trades / jahre) if jahre > 0 else 0.0
        return {"wr": wr, "trades": trades, "avg_trades_per_year": avg_pro_jahr}

    result: Dict[str, Dict[str, object]] = {}
    category_indices: Dict[str, List[int]] = {k: [] for k in FUND_CATEGORIES}
    for i, k in enumerate(kategorien):
        category_indices[k].append(i)

    for kategorie in FUND_CATEGORIES:
        indices = category_indices[kategorie]
        subset_fibs = [fibs[i] for i in indices]
        row = _wr_trades_jahr(indices)
        row.update(_fib_row_for(subset_fibs))
        result[kategorie] = row

    alle_row = _wr_trades_jahr(list(range(len(r_effektiv))))
    alle_row.update(_fib_row_for(fibs))
    result["Alle"] = alle_row

    # Drei Gruppen-Zusammenfassungen (1:1 wie app.py::compute_group_stats):
    # Trades summiert, WR als trade-gewichteter Durchschnitt, Ø/Jahr summiert.
    for gruppen_name, mitglieder in FUND_GROUPS.items():
        total_trades = 0
        total_wr_gewichtet = 0.0
        total_avg_jahr = 0.0
        for kategorie in mitglieder:
            data = result[kategorie]
            total_trades += data["trades"]
            total_wr_gewichtet += data["wr"] * data["trades"]
            total_avg_jahr += data["avg_trades_per_year"]
        wr = (total_wr_gewichtet / total_trades) if total_trades else 0.0
        result[gruppen_name] = {
            "wr": wr,
            "trades": total_trades,
            "avg_trades_per_year": total_avg_jahr,
        }

    return result
