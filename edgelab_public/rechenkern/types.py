"""
Zentrale Datentypen des Rechenkerns.

Legt fest, was ein R-Wert, ein Risiko und ein Return ist, damit diese
drei Groessen im restlichen Code nicht mehr versehentlich verwechselt
werden koennen (Spezifikation Teil 1, Punkt 9 und Teil 5, Punkt 11).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, NewType, Optional

# R-Multiple: das Handelsergebnis relativ zum eingegangenen Risiko.
# +2.0 bedeutet "+2R", -1.0 bedeutet "-1R". NIEMALS ein Prozentwert.
RMultiple = NewType("RMultiple", float)

# Risiko pro Trade als Dezimalanteil. 1 % Risiko = 0.01, nicht 1.0.
RiskFraction = NewType("RiskFraction", float)


class RiskMode(str, Enum):
    FEST = "fest"
    DYNAMISCH = "dynamisch"


def parse_mode_label(mode_label: str) -> "RiskMode":
    """Wandelt den rohen GUI-Dropdown-Text ("Fest"/"Dynamisch") in RiskMode
    um. Einzige Stelle im Rechenkern, an der dieser String interpretiert
    wird - alle Adapter (Dashboard, Teilprofite, ...) nutzen dieselbe
    Funktion, damit es nicht zwei leicht unterschiedliche Implementierungen
    gibt (Teil 1, Grundprinzip).
    """
    if mode_label == "Fest":
        return RiskMode.FEST
    if mode_label == "Dynamisch":
        return RiskMode.DYNAMISCH
    raise ValueError(f"Unbekannter Berechnungsmodus aus der GUI: {mode_label!r}")


def risk_percent_to_fraction(risk_percent: float) -> RiskFraction:
    """Wandelt eine Benutzereingabe wie 1.0 (= 1 %) in 0.01 um.

    Dies ist die EINZIGE Stelle im Rechenkern, an der ein Prozentwert
    durch 100 geteilt wird. Sonst passiert das nirgendwo automatisch
    (Teil 1, Punkt 9 / Teil 5, Punkt 11).
    """
    return RiskFraction(risk_percent / 100.0)


def fraction_to_percent(value: float) -> float:
    """Einzige Stelle, an der ein interner Dezimalanteil fuer die Anzeige
    in Prozent umgerechnet wird. Gehoert eigentlich der GUI, ist hier nur
    als Hilfsfunktion verfuegbar, damit nicht jede Anzeige selbst *100
    rechnet und sich dabei vertut.
    """
    return value * 100.0


@dataclass(frozen=True)
class Settings:
    """Alle Benutzereinstellungen, die eine Berechnung beeinflussen.

    Wird IMMER explizit an jede Funktion uebergeben, die sie braucht.
    Keine Funktion im Rechenkern darf einen eigenen Standardwert fuer
    risk, mode oder verlustniveau verwenden (Teil 5, Punkte 1-9).
    """
    risk: RiskFraction
    mode: RiskMode
    verlustniveau: RiskFraction


@dataclass(frozen=True)
class DrawdownPhase:
    """Eine einzelne Drawdown-Phase (Teil 2, Abschnitt 8)."""
    start_index: int
    trough_index: int
    end_index: Optional[int]  # None = Phase am Ende der Serie noch offen
    peak: float
    trough: float
    trough_depth: float  # positiver Dezimalanteil, z.B. 0.0636 fuer 6.36 %
    trades_in_phase: int


@dataclass(frozen=True)
class DrawdownResult:
    """Ergebnis von compute_drawdown() (Teil 2, Abschnitte 5-13)."""
    equity_curve: List[float]
    peaks: List[float]
    drawdown_curve: List[float]  # <= 0 je Punkt: equity/peak - 1
    phases: List[DrawdownPhase]
    max_dd: float          # positiver Dezimalanteil
    avg_dd: float           # positiver Dezimalanteil
    avg_trades_in_dd: float
    max_trades_in_dd: int
