"""
Teilprofit-Transformation (Spezifikation Teil 4 + Abschnitt D2 -
finale, verbindliche Definition nach ausfuehrlicher Klaerung im Chat).

MODELL (User-Vorgabe, aktualisiert):
- Fib 1, Fib 2 und Fib 3 sind frei einstellbare, FESTE R-Level.
- Bei Trades mit Fib-Tag wird die R-Spalte der CSV fuer die GEWINNWERTE
  IGNORIERT. Entscheidend ist nur das tatsaechlich erreichte Level
  `geworden` (1/2/3); `gesetzt` ist nur das Ziel und spielt fuer die
  Teilprofite keine Rolle:
    geworden = 1: 100 % bei Fib1-R.
    geworden = 2: Fib1 % bei Fib1-R, Rest bei Fib2-R.
    geworden = 3: Fib1 % bei Fib1-R, Fib2 % bei Fib2-R, Rest bei Fib3-R.
  Beispiel (3,1): Fib3 wurde gesetzt, der Trade lief aber nur bis Fib1
  -> nur Fib1 greift, Fib2/Fib3 nicht. Der offene Rest endet am
  erreichten Level `geworden`.
- Folge: Bei Fib1 = 0 % und 50 % erreichen gleich viele Trades Fib3
  (die Anzahl kommt aus `geworden=3`). Bei 50 % ist nur weniger Kapital
  auf Fib3 -> der Fib3-Gewinn ist kleiner als bei 0 %.
- KLASSIFIKATION: Die CSV-Klassifikation bestimmt den Pfad. Der offene
  Rest zaehlt bei Gewinnern das erreichte Fib-Level, bei Verlierern -1R
  und bei BE 0. Ein Teil-Exit kann einen BE-Trade dadurch ueber 0 heben;
  die Winrate kann sich also erhoehen.

PROZENTSAETZE:
  Prozentwerte beziehen sich auf die URSPRUENGLICHE Position. Ihre Summe
  darf 100 % nicht ueberschreiten (wird einmalig geprueft). Ein bei g=2
  nicht verbrauchter Rest geht auf Fib2-R, bei g=3 auf Fib3-R.

RESTLAUFZEIT (Variante 2):
  Der nicht durch Fib1/Fib2 geschlossene Rest laeuft bis zum Fib3-Ziel
  (bei g=3). Ist Fib3-R leer, bis zum tatsaechlichen finalen R.

    g=1: R = Fib1
    g=2: R = pct1*Fib1 + (100-pct1)*Fib2
    g=3: R = pct1*Fib1 + pct2*Fib2 + (100-pct1-pct2)*Fib3

HAEUFIGKEIT (verbindlich, siehe Chat):
  1x/2x/3x ist unabhaengig vom Positionsanteil und bezeichnet, wie oft
  die Regel unter den dafuer tatsaechlich in Frage kommenden Trades
  angewendet wird - ein eigener Zaehler je Level (Fib1-Zaehler zaehlt
  nur Trades, bei denen Fib1 ueberhaupt anwendbar ist; Fib2-Zaehler
  entsprechend). Das erledigt das im Chat besprochene Anliegen aus
  Abschnitt D2 (kein Zaehler, der durch fachlich irrelevante Trades
  laeuft) bereits durch die korrigierte Anwendbarkeits-Regel selbst.

NOCH ALS ANNAHME (nicht explizit im Chat bestaetigt, aber konsistent
mit Abschnitt D1 - bitte gegenlesen):
  Die festen Fib1/Fib2-R-Level werden mit dem TRADE-EIGENEN Risiko-
  Anteil skaliert (genau wie R_roh -> R_effektiv in D1), damit ein
  Trade mit halbem Risiko auch bei seinen Teilprofit-Leveln konsistent
  "halbiert" behandelt wird.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from .fib_stats import FibValue
from .types import RMultiple


@dataclass(frozen=True)
class TeilprofitStufe:
    """Einstellungen fuer eine Teilgewinn-Stufe (Fib 1 oder Fib 2 im UI)."""
    r_level: float     # fester R-Level, z.B. 1.5 fuer "1.5R" (VOR Risiko-Skalierung)
    prozent: float      # 0-100, Anteil der URSPRUENGLICHEN Position
    haeufigkeit: int    # 1 = jedes Mal, 2 = jedes 2. anwendbare Mal, ...


def _validate_settings(fib1: TeilprofitStufe, fib2: TeilprofitStufe) -> None:
    if fib1.prozent + fib2.prozent > 100:
        raise ValueError(
            f"Summe der Teilprofit-Prozente ({fib1.prozent} + {fib2.prozent}) "
            "darf 100 nicht ueberschreiten."
        )
    for stufe, name in ((fib1, "Fib 1"), (fib2, "Fib 2")):
        if stufe.prozent < 0 or stufe.haeufigkeit < 0:
            raise ValueError(f"{name}: Prozent und Haeufigkeit muessen >= 0 sein.")


def apply_teilprofit(
    r_effektiv_values: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    trade_risiken: Sequence[Optional[float]],
    fib1: TeilprofitStufe,
    fib2: TeilprofitStufe,
    fib3_r_level: Optional[float] = None,
) -> List[RMultiple]:
    """Wendet das Teilprofit-Modell auf die Trade-Liste an.

    Modell (User-Vorgabe): Bei Trades mit Fib-Tag wird die R-Spalte der
    CSV IGNORIERT. Entscheidend ist nur das tatsaechlich erreichte Level
    `geworden` (1/2/3); `gesetzt` ist nur das Ziel und spielt fuer die
    Teilprofite keine Rolle:
      geworden = 1: 100 % bei Fib1-R.
      geworden = 2: Fib1 % bei Fib1-R, Rest bei Fib2-R.
      geworden = 3: Fib1 % bei Fib1-R, Fib2 % bei Fib2-R, Rest bei Fib3-R.
    Beispiel (3,1): Fib3 gesetzt, aber nur Fib1 erreicht -> nur Fib1
    greift. Fib2 = 100 % rettet einen solchen BE-Trade daher NICHT.
    Dadurch laufen bei Fib1 = 0 % und 50 % gleich viele Trades bis Fib3;
    bei 50 % ist nur weniger Kapital dort (kleinerer Fib3-Gewinn).

    Die CSV-Klassifikation bestimmt den Pfad: Gewinner (R>0), Verlierer
    (R<0), BE (R=0). Der offene Rest zaehlt bei Gewinnern das erreichte
    Fib-Level, bei Verlierern -1R und bei BE 0. Ein Teil-Exit kann einen
    BE-Trade dadurch ueber 0 heben. Gewinner ohne Fib-Tag behalten ihr
    reales R.

    `fib3_r_level=None` -> der Rest bei g=3 laeuft bis zum realen R.
    """
    _validate_settings(fib1, fib2)

    if not (len(r_effektiv_values) == len(fibs) == len(trade_risiken)):
        raise ValueError("r_effektiv_values, fibs und trade_risiken muessen gleich lang sein.")

    fib1_counter = 0
    fib2_counter = 0
    result: List[RMultiple] = []

    for r, fib, trade_risiko in zip(r_effektiv_values, fibs, trade_risiken):
        if fib is None:
            # Kein Fib-Pfad: Verlust einheitlich -1R, BE bleibt 0, Gewinner real.
            result.append(RMultiple(-1.0) if r < 0 else r)
            continue

        risiko = 1.0 if trade_risiko is None else trade_risiko
        level1 = fib1.r_level * risiko
        level2 = fib2.r_level * risiko

        _gesetzt, geworden = fib
        # Nur das tatsaechlich erreichte Level zaehlt. `gesetzt` ist nur
        # das Ziel: Bei (3,1) wurde Fib3 gesetzt, der Trade lief aber nur
        # bis Fib1 -> nur Fib1 ist anwendbar, Fib2/Fib3 nicht.
        g = geworden

        if g <= 1:
            winner_rest = level1
        elif g == 2:
            winner_rest = level2
        else:
            winner_rest = (fib3_r_level * risiko) if fib3_r_level is not None else r

        use_pct1 = 0.0
        use_pct2 = 0.0
        if g >= 1:
            fib1_counter += 1
            if fib1.prozent > 0 and fib1.haeufigkeit > 0 and fib1_counter % fib1.haeufigkeit == 0:
                use_pct1 = fib1.prozent
        if g >= 2:
            fib2_counter += 1
            if fib2.prozent > 0 and fib2.haeufigkeit > 0 and fib2_counter % fib2.haeufigkeit == 0:
                use_pct2 = fib2.prozent

        realized = (use_pct1 * level1 + use_pct2 * level2) / 100.0
        remaining_pct = 100.0 - use_pct1 - use_pct2
        if r > 0:
            rest_value = winner_rest
        elif r < 0:
            rest_value = -1.0  # Verluste einheitlich -1R (User-Vorgabe)
        else:
            rest_value = 0.0
        result.append(RMultiple(realized + (remaining_pct / 100.0) * rest_value))

    return result
