"""
Effektiver Trade-Return (Spezifikation, Abschnitt D1 - VERBINDLICHE DEFINITION).

Jeder Trade hat neben seinem rohen R-Wert (CSV-Spalte 0) auch ein
EIGENES Risiko (CSV-Spalte 2, z.B. "1" = normales Risiko, "0,5" =
halbes Risiko). R ist per Definition relativ zum tatsaechlich bei
DIESEM Trade eingegangenen Risiko zu verstehen. Um Trades mit
unterschiedlichem Positionsrisiko auf eine gemeinsame Skala zu bringen,
wird zuerst ein "effektiver" R-Wert gebildet:

    R_effektiv = R_roh * Trade-Risiko-Anteil

Beispiel: R_roh = 2 (2R Gewinn), Trade-Risiko-Anteil = 0.5 (halbes
Risiko) -> R_effektiv = 1.0 (entspricht einem "normalen" 1R-Trade).

ERST DANACH wird das globale Risiko-Setting (Benutzereingabe, z.B. 1 %)
angewendet, um eine tatsaechliche Kontoveraenderung in Prozent zu
erhalten - das passiert bereits in equity.py/trade_kpis.py (Return =
R * Risiko). Das globale Risiko wird also NUR EINMAL angewendet, NICHT
hier zusaetzlich - sonst wuerde doppelt skaliert (siehe Chat).

AB SOFORT GILT: alle anderen Module (trade_kpis.py, equity.py,
risk_of_ruin.py) bekommen ausschliesslich R_effektiv als Eingabe,
niemals R_roh direkt. Winrate/Gewinner/Verlierer/BE aendern sich durch
diesen Schritt NICHT, weil nur das Vorzeichen zaehlt und der
Trade-Risiko-Anteil immer positiv ist.
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from .types import RMultiple


def effective_r(r_roh: float, trade_risiko_anteil: Optional[float]) -> RMultiple:
    """Ein einzelner R-Wert, skaliert auf die normale Risikoeinheit.

    `trade_risiko_anteil` darf nicht None oder <= 0 sein. Ein fehlender
    oder ungueltiger Wert wird NICHT stillschweigend als 1.0 angenommen
    (Teil 5: keine versteckten Standardwerte) - wenn eine CSV fuer einen
    Trade keinen Risiko-Wert hat, muss das explizit behandelt werden,
    bevor dieser Trade in den Rechenkern geht. Siehe
    build_effective_r_values() fuer den Fall "die GANZE Datei hat keine
    Risiko-Spalte" - das wird dort separat und bewusst erkannt.
    """
    if trade_risiko_anteil is None:
        raise ValueError(
            "Trade hat keinen Risiko-Wert (CSV-Spalte 2 leer) - kein "
            "automatischer Standardwert erlaubt (Teil 5)."
        )
    if trade_risiko_anteil <= 0:
        raise ValueError(
            f"Trade-Risiko-Anteil muss > 0 sein, war {trade_risiko_anteil!r}."
        )
    return RMultiple(r_roh * trade_risiko_anteil)


def build_effective_r_values(
    r_roh_values: Sequence[float],
    trade_risiken: Sequence[Optional[float]],
) -> List[RMultiple]:
    """Wandelt eine ganze Trade-Liste von R_roh in R_effektiv um.

    Beide Sequenzen muessen gleich lang und index-parallel sein - das
    entspricht genau der Rueckgabe von loader.load_trades_raw().

    FRUEHER gab es hier einen Sonderfall: fehlte die Risiko-Spalte in der
    GESAMTEN Datei, wurde automatisch mit 1.0 gerechnet. Das ist WIDER-
    RUFEN (siehe Chat) - unsere Definition ist eindeutig: ein fehlender
    oder ungueltiger Risiko-Wert wird NIE automatisch ersetzt, auch nicht
    wenn er in der kompletten Datei fehlt. Jeder fehlende Wert ist ein
    Fehler (Teil 5), den effective_r() weiterreicht.
    """
    if len(r_roh_values) != len(trade_risiken):
        raise ValueError("r_roh_values und trade_risiken muessen gleich lang sein.")

    return [effective_r(r, risiko) for r, risiko in zip(r_roh_values, trade_risiken)]
