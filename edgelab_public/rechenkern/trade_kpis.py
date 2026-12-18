"""
Trade-basierte Kennzahlen (Spezifikation Teil 3, Abschnitte 1-9, 16-19).

Diese Funktionen werten nur die Liste der R-Werte direkt aus - sie
haengen NICHT von der Equity-Kurve ab. Alles, was auf der Equity-Kurve
aufbaut (Max DD, Avg DD, Ulcer Index, ...), steht in equity.py.

Jede Funktion gibt None zurueck, wenn die Kennzahl fuer die vorliegenden
Daten nicht berechenbar ist (Teil 3, Abschnitt 20). Es wird NIE eine 0
zurueckgegeben, um einen nicht-berechenbaren Fall zu verstecken - das
Entscheiden, was die GUI dafuer anzeigt (z.B. "-"), ist nicht Aufgabe
dieser Funktionen.
"""
from __future__ import annotations

import math
import statistics
from typing import List, Optional, Sequence

from .types import RMultiple, RiskFraction


def count_trades(r_values: Sequence[RMultiple]) -> int:
    """Teil 3, Abschnitt 1. Gewinner, Verlierer und BE zaehlen zusammen."""
    return len(r_values)


def winners(r_values: Sequence[RMultiple]) -> List[RMultiple]:
    """Teil 3, Abschnitt 2. Jeder Trade mit R > 0."""
    return [r for r in r_values if r > 0]


def losers(r_values: Sequence[RMultiple]) -> List[RMultiple]:
    """Teil 3, Abschnitt 3. Jeder Trade mit R < 0."""
    return [r for r in r_values if r < 0]


def break_evens(r_values: Sequence[RMultiple]) -> List[RMultiple]:
    """Teil 3, Abschnitt 4. Jeder Trade mit R = 0."""
    return [r for r in r_values if r == 0]


def winrate(r_values: Sequence[RMultiple]) -> Optional[float]:
    """Teil 3, Abschnitt 8 / Teil 1, Abschnitt 8.

    Gewinner / (Gewinner + Verlierer). Break Even geht NICHT in den
    Nenner ein. None, wenn es weder Gewinner noch Verlierer gibt.
    """
    w = len(winners(r_values))
    l = len(losers(r_values))
    if w + l == 0:
        return None
    return w / (w + l)


def average_win(r_values: Sequence[RMultiple]) -> Optional[RMultiple]:
    """Teil 3, Abschnitt 5. None, wenn es keine Gewinner gibt."""
    w = winners(r_values)
    if not w:
        return None
    return sum(w) / len(w)


def average_loss(r_values: Sequence[RMultiple]) -> Optional[RMultiple]:
    """Teil 3, Abschnitt 6. Rueckgabe als POSITIVER Wert (Anzeige-
    Konvention aus der Spezifikation). None, wenn es keine Verlierer gibt.
    """
    l = losers(r_values)
    if not l:
        return None
    return abs(sum(l) / len(l))


def best_trade(r_values: Sequence[RMultiple]) -> Optional[RMultiple]:
    """Teil 3, Abschnitt 7. Ein Verlust (oder Break-Even) darf NIE als
    "Bester Trade" ausgegeben werden (siehe Chat).

    WIDERRUFEN: die alte Annahme "max() schliesst Verluste automatisch
    aus" war falsch - bei z.B. [-2R, -1R] liefert max() -1R, und das
    waere faelschlich als bester Trade angezeigt worden. Gibt es keinen
    einzigen Gewinner (R > 0), ist das jetzt ein Fehler statt eines
    stillschweigend falschen Werts. None weiterhin nur bei leerer Liste.
    """
    if not r_values:
        return None
    best = max(r_values)
    if best <= 0:
        raise ValueError(
            "Bester Trade: kein Gewinner-Trade vorhanden (alle R <= 0) - "
            "ein Verlust darf nie als 'Bester Trade' ausgegeben werden."
        )
    return best


def worst_trade(r_values: Sequence[RMultiple]) -> Optional[RMultiple]:
    """Teil 3, Abschnitt 8.

    ACHTUNG: Laut Spezifikation nur anzeigen, wenn diese Kennzahl aktuell
    tatsaechlich in einem Tab existiert (Teil 3, Abschnitte 8 und 26).
    Diese Funktion existiert im Rechenkern fuer spaetere Verwendung,
    ist aber bewusst an KEINE GUI angebunden.
    """
    if not r_values:
        return None
    return min(r_values)


def expected_value(r_values: Sequence[RMultiple]) -> Optional[RMultiple]:
    """EV nach Teil 3, Abschnitt 9. Alle Trades zaehlen mit, auch BE.
    Wird NICHT aus Winrate/Ø Gewinn/Ø Verlust rekonstruiert (Abschnitt 10).
    """
    if not r_values:
        return None
    return sum(r_values) / len(r_values)


def profit_factor(r_values: Sequence[RMultiple]) -> float:
    """Teil 3, Abschnitt 11-12.

    +inf, wenn es keine Verluste gibt (mathematisch korrekt). Wie die
    GUI +inf darstellt (z.B. als "∞"), ist nicht Aufgabe dieser Funktion.
    """
    gross_profit = sum(winners(r_values))
    gross_loss = abs(sum(losers(r_values)))
    if gross_loss == 0:
        return math.inf
    return gross_profit / gross_loss


def max_consecutive_losses(r_values: Sequence[RMultiple]) -> int:
    """Teil 3, Abschnitt 16-17. Gewinner ODER Break Even beenden die Serie."""
    longest = 0
    current = 0
    for r in r_values:
        if r < 0:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def trades_until_3_consecutive_losses(r_values: Sequence[RMultiple]) -> Optional[int]:
    """Teil 3, Abschnitt 18-19.

    Gibt die Anzahl Trades zurueck, nach der die Serie von 3 Verlusten
    in Folge ERSTMALS vollstaendig ist (der 3. Verlust-Trade selbst
    zaehlt mit). None, wenn 3 Verluste in Folge nie vorkommen - die GUI
    zeigt dafuer "-" an, NICHT 0 (Abschnitt 20).
    """
    current = 0
    for i, r in enumerate(r_values, start=1):
        if r < 0:
            current += 1
            if current == 3:
                return i
        else:
            current = 0
    return None


def trade_returns(r_values: Sequence[RMultiple], risk: RiskFraction) -> List[float]:
    """Teil 3, Abschnitt 13. Return = R * Risiko. Wird fuer Sharpe gebraucht."""
    return [r * risk for r in r_values]


def sharpe_ratio(r_values: Sequence[RMultiple], risk: RiskFraction) -> Optional[float]:
    """Teil 3, Abschnitt 13-15.

    Mittelwert der Trade-Returns geteilt durch deren Sample-Standard-
    abweichung (n-1). Keine Annualisierung, kein Risk-Free-Abzug.
    None, wenn weniger als 2 Trades vorliegen oder die Standard-
    abweichung 0 ist (sonst Division durch 0).

    GEKLAERT (siehe Chat): Sharpe ist als reine Trade-Return-Kennzahl
    definiert (Return = R * Risiko) und haengt NICHT vom Fest/Dynamisch-
    Modus ab - deshalb nimmt diese Funktion bewusst keinen `mode`-
    Parameter entgegen.
    """
    returns = trade_returns(r_values, risk)
    if len(returns) < 2:
        return None
    stdev = statistics.stdev(returns)
    if stdev == 0:
        return None
    return statistics.mean(returns) / stdev
