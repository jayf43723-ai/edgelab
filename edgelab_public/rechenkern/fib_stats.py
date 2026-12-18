"""
Fib-Häufigkeiten und Weiterlauf-Statistiken
(Spezifikation Teil 4, Abschnitte 3-6; Fib-Statistiken-Tab aus Teil 7).

Ein Fib-Wert je Trade ist ein Paar (gesetzt, geworden):
  gesetzt  = Fib-Gruppe, in der der Trade eroeffnet war (1, 2 oder 3)
  geworden = Fib-Gruppe, bis zu der der Trade tatsaechlich gelaufen ist

WICHTIGER EMPIRISCHER FUND (siehe Chat): "Trades mit gueltigem Fib-Wert"
und "Gewinner-Trades (R > 0)" sind NICHT exakt dieselbe Menge - in der
realen Beispiel-CSV haben 3 Gewinner keinen Fib-Wert und 8 Nicht-Gewinner
(Verlierer/BE) einen. Das gilt bereits im Original-Screenshot (dort
Wins=98 vs. Gesetzt-Summe=103) und ist keine Berechnungslücke, sondern
ein Fakt der Datengrundlage. Die Funktionen hier zaehlen deshalb bewusst
IMMER alle Trades mit gueltigem Fib-Wert, unabhaengig vom R-Vorzeichen -
sie treffen keine Annahme ueber den Zusammenhang zwischen R und Fib.
"""
from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple

FibValue = Optional[Tuple[int, int]]  # (gesetzt, geworden) oder None


def gesetzt_counts(fibs: Sequence[FibValue]) -> Dict[int, int]:
    """"Gesetzt"-Tabelle: Anzahl Trades je Ausgangsgruppe (1, 2, 3)."""
    counts = {1: 0, 2: 0, 3: 0}
    for fib in fibs:
        if fib is not None:
            counts[fib[0]] += 1
    return counts


def geworden_counts(fibs: Sequence[FibValue]) -> Dict[int, int]:
    """"Gelaufen"-Tabelle: Anzahl Trades je tatsaechlich erreichter
    Endgruppe (1, 2, 3) - UNABHAENGIG von der Ausgangsgruppe (gesetzt).

    Das ist dieselbe einfache Zaehlung, die als Basis fuer die neue
    Fund-Statistiken-Tabelle (Abschnitt F: "Fund Bias | N1 | N2 | N3")
    dient - dort zusaetzlich nach Fund-Bias-Kategorie gruppiert.
    """
    counts = {1: 0, 2: 0, 3: 0}
    for fib in fibs:
        if fib is not None:
            counts[fib[1]] += 1
    return counts


def combination_counts(fibs: Sequence[FibValue]) -> Dict[Tuple[int, int], int]:
    """"Häufigkeiten"-Tabelle: Anzahl Trades je (gesetzt, geworden)-Paar."""
    counts: Dict[Tuple[int, int], int] = {}
    for fib in fibs:
        if fib is not None:
            counts[fib] = counts.get(fib, 0) + 1
    return counts


def weiterlauf(fibs: Sequence[FibValue]) -> Dict[str, Optional[float]]:
    """Teil 4, Abschnitte 4-5.

    1->2 und 1->3: Nenner ist IMMER die Gesamtzahl der Fib-1-Trades.
    2->3:          Nenner ist IMMER die Gesamtzahl der Fib-2-Trades.
    Keine andere Fib-Gruppe darf in den jeweiligen Nenner einfliessen.

    None (statt 0.0), wenn der jeweilige Nenner 0 ist.
    """
    fib1 = [f for f in fibs if f is not None and f[0] == 1]
    fib2 = [f for f in fibs if f is not None and f[0] == 2]

    def ratio(numerator: int, denominator: int) -> Optional[float]:
        return numerator / denominator if denominator else None

    return {
        "1->2": ratio(sum(1 for f in fib1 if f[1] == 2), len(fib1)),
        "1->3": ratio(sum(1 for f in fib1 if f[1] == 3), len(fib1)),
        "2->3": ratio(sum(1 for f in fib2 if f[1] == 3), len(fib2)),
    }


def weiterlauf_mit_ci(fibs: Sequence[FibValue]) -> Dict[str, Dict[str, Optional[float]]]:
    """Fib-Weiterlauf (1->2, 1->3, 2->3) inkl. N und 95 %-Konfidenzintervall
    (Wilson-Score) - fuer den neuen KPI-Tab (siehe Chat: KPI-Ersetzung
    entfaellt komplett, nur der N + 95%-CI-Tabellenstil wird uebernommen,
    inhaltlich fuer die echten Fib-Weiterlaeufe aus Teil 4).

    Dieselbe Nenner-Regel wie weiterlauf() (Teil 4, Abschnitt 5): 1->2
    und 1->3 nutzen n = Anzahl Fib-1-Trades, 2->3 nutzt n = Anzahl
    Fib-2-Trades.

    Rueckgabe je Transition: {"n", "anzahl", "anteil", "ci_lower", "ci_upper"}.
    Alle Werte None (ausser n=0/anzahl=0), wenn n == 0.
    """
    from .confidence_interval import wilson_score_interval

    fib1 = [f for f in fibs if f is not None and f[0] == 1]
    fib2 = [f for f in fibs if f is not None and f[0] == 2]

    def _row(zaehler: int, n: int) -> Dict[str, Optional[float]]:
        anteil = (zaehler / n) if n else None
        ci = wilson_score_interval(zaehler, n) if n else None
        return {
            "n": n,
            "anzahl": zaehler,
            "anteil": anteil,
            "ci_lower": ci[0] if ci else None,
            "ci_upper": ci[1] if ci else None,
        }

    return {
        "1->2": _row(sum(1 for f in fib1 if f[1] == 2), len(fib1)),
        "1->3": _row(sum(1 for f in fib1 if f[1] == 3), len(fib1)),
        "2->3": _row(sum(1 for f in fib2 if f[1] == 3), len(fib2)),
    }
