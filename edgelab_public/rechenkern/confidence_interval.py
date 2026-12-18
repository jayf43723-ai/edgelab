"""
Konfidenzintervall für einen beobachteten Anteil (Wilson-Score-Methode).

Verwendung: KPI-Tab zeigt die Fib-Weiterlauf-Anteile (Teil 4) zusammen
mit ihrer statistischen Unsicherheit (siehe Chat - KPI-Tab, Variante 2).

Warum Wilson-Score statt der einfachen Normal-Approximation (Wald):
Wilson ist robuster bei kleinen Stichproben und bei Anteilen nahe 0 %
oder 100 % (die Wald-Approximation kann dort Grenzen außerhalb [0, 1]
liefern und die Unsicherheit unterschätzen) - eine in der Statistik
etablierte Standardmethode fuer genau diesen Fall (kleine N, moeglicherweise
extreme Anteile), keine fachliche Kennzahl-Definition, die erst mit dem
Nutzer abgestimmt werden muesste.
"""
from __future__ import annotations

import math
from typing import Optional, Tuple

Z_95 = 1.959963984540054  # z-Wert fuer ein zweiseitiges 95 %-Konfidenzniveau


def wilson_score_interval(
    successes: int, n: int, z: float = Z_95
) -> Optional[Tuple[float, float]]:
    """95 %-Konfidenzintervall (Wilson-Score) fuer den Anteil successes/n.

    Rueckgabe als (untere_grenze, obere_grenze), beide als Dezimalanteile
    zwischen 0 und 1. None, wenn n == 0 (kein Anteil berechenbar - Teil 3,
    Abschnitt 20-Prinzip: keine Kennzahl vortaeuschen, wo keine
    Datengrundlage vorhanden ist).
    """
    if n <= 0:
        return None
    if successes < 0 or successes > n:
        raise ValueError(f"successes ({successes}) muss zwischen 0 und n ({n}) liegen.")

    p_hat = successes / n
    z2 = z * z
    denominator = 1.0 + z2 / n
    center = (p_hat + z2 / (2 * n)) / denominator
    margin = (
        z * math.sqrt((p_hat * (1 - p_hat) / n) + (z2 / (4 * n * n)))
    ) / denominator

    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)
    return (lower, upper)
