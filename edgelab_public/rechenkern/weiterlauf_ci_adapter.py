"""
Weiterlauf+95%-CI-Adapter (Spezifikation Teil 4 + Abschnitt H, finale
Version).

WICHTIG (siehe Chat, finale Entscheidung): Diese Tabelle lebt jetzt im
FIB-STATISTIKEN-Tab, NICHT mehr im KPI-Tab. Der KPI-Tab zeigt
stattdessen den Veraenderung%-Robustheitstest (siehe kpi_ersetzung.py).

Zeigt die echten Fib-Weiterlaeufe (1->2, 1->3, 2->3) mit N und
95 %-Konfidenzintervall.

Braucht NUR die Fib-Werte, keine R-Werte - Weiterlauf ist eine reine
Fib-Klassifikations-Statistik (Teil 4), unabhaengig von R_effektiv/Risiko.
"""
from __future__ import annotations

from typing import Dict, Optional

from .fib_stats import weiterlauf_mit_ci
from .loader import load_trades_raw


def compute_weiterlauf_ci_results(csv_path: str) -> Dict[str, Dict[str, Optional[float]]]:
    """Liefert die Fib-Weiterlauf-Zeilen fuer den Fib-Statistiken-Tab.

    Rueckgabe: {"1->2": {...}, "1->3": {...}, "2->3": {...}}, jede mit
    den Schluesseln n/anzahl/anteil/ci_lower/ci_upper (siehe
    fib_stats.weiterlauf_mit_ci fuer Details).
    """
    _r_roh, fibs, _trade_risiken, _fund_bias_raw, _dates = load_trades_raw(csv_path)
    return weiterlauf_mit_ci(fibs)
