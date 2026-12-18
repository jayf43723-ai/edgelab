"""
Datumsbezogene Hilfsfunktion fuer "Ø/Jahr" in den Fund-Statistiken
(Spezifikation Abschnitt I).

1:1 uebernommen aus dem Altcode (app.py::compute_years_from_trades) -
nicht neu interpretiert, siehe Chat ("Fund-Bias-Zuordnung... nicht neu
interpretieren", dasselbe Prinzip gilt hier fuer die Jahres-Berechnung,
da sie eng mit der bestehenden Fund-Statistik-Logik verzahnt ist).
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional


def years_span(dates: List[Optional[datetime]]) -> float:
    """Zeitspanne zwischen dem fruehesten und spaetesten Datum in Jahren.

    (max - min).days / 365.25, mit einer Untergrenze von 0.01 (verhindert
    Division durch 0 bei sehr kurzen Zeitspannen). 0.0, wenn weniger als
    2 gueltige Daten vorliegen.
    """
    valid = [d for d in dates if d is not None]
    if len(valid) < 2:
        return 0.0
    span_days = (max(valid) - min(valid)).days
    years = span_days / 365.25
    return max(years, 0.01)
