"""
Risk of Ruin - eigenes, an Myfxbook-artige Rechner angelehntes
parametrisches Monte-Carlo-Modell (ersetzt die urspruengliche
permutationsbasierte Definition aus Teil 2, Abschnitte 16-19;
verbindlich festgelegt im Chat, Abschnitt D3).

WICHTIGE EINORDNUNG: Dies ist UNSER EIGENES Modell im Stil solcher
Rechner (aggregierte Kennzahlen + Monte Carlo statt Einzeltrade-
Permutation) - KEINE verifizierte Rekonstruktion des tatsaechlichen,
internen Myfxbook-Algorithmus. Wir kennen dessen genaue proprietaere
Methode nicht; "Myfxbook-artig" bezieht sich nur auf die Art der
Eingaben, nicht auf eine geprueften Uebereinstimmung mit deren
tatsaechlicher Berechnung.

Sechs Eingaben:
  1. Winrate
  2. Ø Gewinn (effektiver R-Wert, siehe effective_return.py)
  3. Ø Verlust (effektiver R-Wert, positiv)
  4. Risiko pro Trade (globales Risiko-Setting)
  5. Verlustniveau (Ruin-Schwelle)
  6. Anzahl Trades pro Simulationslauf

Jede Simulation zieht `num_trades` unabhaengige Ja/Nein-Entscheidungen
(Treffer mit Wahrscheinlichkeit = winrate). Ein Treffer ist ein fester
Sprung um +avg_win, ein Fehlschlag ein fester Sprung um -avg_loss -
BEWUSST OHNE Streuung um diese Durchschnittswerte (verbindlich so
festgelegt, keine zusaetzliche Verteilungsannahme).

Break-Even-Trades werden in dieser Simulation NICHT nachgebildet - das
ist eine bewusste, dokumentierte Entscheidung (nicht stillschweigend):
Winrate ist bereits ohne BE definiert (Gewinner / (Gewinner+Verlierer),
Teil 3 Abschnitt 8), die Simulation zieht deshalb konsistent nur
zwischen den zwei Ausgaengen Gewinn/Verlust.

Maximal 1.000 Simulationen (harte Grenze, keine 100.000 mehr).
"""
from __future__ import annotations

import random
from typing import Optional

from .equity import build_equity_curve
from .types import RiskFraction, RiskMode, RMultiple

MAX_SIMULATIONS = 1000


def risk_of_ruin(
    winrate: float,
    avg_win: RMultiple,
    avg_loss: RMultiple,
    risk: RiskFraction,
    mode: RiskMode,
    verlustniveau: RiskFraction,
    num_trades: int,
    simulations: int,
    rng: Optional[random.Random] = None,
) -> float:
    """Berechnet den Risk of Ruin nach der Myfxbook-artigen Methode.

    `avg_win` ist positiv, `avg_loss` wird als positiver Wert erwartet
    (Anzeige-Konvention aus Teil 3 Abschnitt 6) und in der Simulation
    als Verlust (negativ) verwendet.

    Wirft ValueError, wenn `simulations` > MAX_SIMULATIONS (1.000) ist -
    das ist eine bewusste harte Grenze, keine stille Kappung.
    """
    if not (0.0 <= winrate <= 1.0):
        raise ValueError(f"winrate muss zwischen 0 und 1 liegen, war {winrate!r}.")
    if avg_loss < 0:
        raise ValueError("avg_loss wird als POSITIVER Wert erwartet (siehe Teil 3, Abschnitt 6).")
    if num_trades <= 0:
        raise ValueError("num_trades muss > 0 sein.")
    if simulations <= 0:
        raise ValueError("simulations muss > 0 sein.")
    if simulations > MAX_SIMULATIONS:
        raise ValueError(
            f"simulations ({simulations}) ueberschreitet die festgelegte "
            f"Obergrenze von {MAX_SIMULATIONS} (siehe Chat, Abschnitt D3)."
        )

    if rng is None:
        rng = random.Random()

    ruin_count = 0
    for _ in range(simulations):
        synthetic_r = [
            avg_win if rng.random() < winrate else -avg_loss
            for _ in range(num_trades)
        ]
        equity = build_equity_curve(synthetic_r, risk, mode)
        min_equity = min(equity)
        if (1.0 - min_equity) >= verlustniveau:
            ruin_count += 1

    return ruin_count / simulations
