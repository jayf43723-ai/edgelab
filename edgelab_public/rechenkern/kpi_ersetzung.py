"""
KPI-Robustheitstest: Veränderung% + Gewichtung + 3 Schalter + 3,1-Anteil
(Spezifikation Abschnitt H, finale Version).

WICHTIG - GESCHICHTE DIESES MODULS:
Der Altcode hatte ZWEI unabhängige Mechanismen unter "KPI-Ersetzung":
  Ebene 1 (wende_gewinn_r_an): ersetzte ALLE Gewinner einer Fib-Gruppe
    durch einen einzigen angenommenen R-Wert. Das war der Mechanismus,
    der frueher heimlich ins Dashboard durchsickerte.
  Ebene 2 (kpi_berechne_ersetzungen/kpi_markiere_ersetzte_trades): der
    eigentliche Veraenderung%-Stresstest.
Damals verbindlich entschieden: NUR Ebene 2 wird uebernommen, Ebene 1
entfaellt ersatzlos - keine Gefahr einer Dashboard-Kontamination mehr,
weil der Mechanismus dafuer gar nicht mehr existiert.

UPDATE (siehe Chat): Ebene 1 wurde doch wieder gewuenscht und unten als
GewinnRNormalisierung/wende_gewinn_r_normalisierung_an() neu aufgebaut -
diesmal bewusst ISOLIERT: sie wird ausschliesslich innerhalb von
compute_kpi_robustheit_results() auf eine lokale Kopie von R_effektiv
angewendet, VOR Ebene 2. Dashboard und Teilprofite laden ihre Trades
ueber eigene, unabhaengige Aufrufe von build_effective_r_values() und
sehen diese Kopie nie - die urspruengliche Kontaminationsgefahr besteht
strukturell nicht mehr, weil es keinen gemeinsamen R-Zustand mehr gibt.

POOL-DEFINITION (Entscheidung des Nutzers, siehe Chat): "2->1" ersetzt ALLE
Gewinner, die bis Fib 2 oder weiter gelaufen sind - (2,2) und (2,3).
Frueher (Altcode/Handoff) waren das (2,1)+(2,2), und (2,3) war als
"Altcode-Bug" ausgeschlossen - das ist ausdruecklich ueberholt. "3->1/3->2"
bleiben (3,3) mit der 50%-Anteilsregel. Zaehlung, Markierung und
Pool-Uebersicht benutzen dieselben Konstanten (POOL_2_AUF_1/POOL_3_QUELLE).

MODELL (verbindlich):
- Fuer jeden aktiven Pfad (2->1, 3->1, 3->2) unabhaengig:
    ersetzt = round(Pool-Groesse * min(Veraenderung% / 100 * Gewichtung, 1))
  Eine hoehere Gewichtung laesst den Pool schneller "voll" laufen (100%
  Ersetzung bei einem kleineren Veraenderung%-Wert) - kein kuenstliches
  Vergroessern des Pools selbst (der bleibt exakt wie in der CSV).
- Pools:
    "2->1": (gesetzt=2, geworden=1)-Trades [Gewichtung "2,1"]
            PLUS (gesetzt=2, geworden=2)-Trades [Gewichtung "2,x"]
            (beide Teilergebnisse werden addiert)
    "3->1"/"3->2": die (gesetzt=3, geworden=3)-Trades werden zuerst per
            3,1-Anteil aufgeteilt (z.B. 50% -> je zur Haelfte), dann wird
            auf jeden Teil-Pool unabhaengig obige Formel angewendet
            (Gewichtung "3,1"*"3,3" bzw. "3,2"*"3,3").
- Ersetzung: der betroffene Trade wird auf R_effektiv = 0 (Break Even)
  gesetzt. Ein Trade wird nie doppelt ersetzt.
- Ein deaktivierter Schalter (kpi_2x_enabled=False usw.) bedeutet: dieser
  Pfad ersetzt 0 Trades, unabhaengig von Gewichtung/Veraenderung%.
- Die Auswahl INNERHALB eines Pools folgt der Reihenfolge der Trades in
  der CSV (die ersten N in Frage kommenden Trades werden ersetzt) - wie
  im Altcode, deterministisch und reproduzierbar.

Die Robustheitstabelle sweept Veraenderung% in Schritten (Standard: 5)
von "schritt" bis 100 und berechnet fuer jede Stufe dieselben KPI-
Funktionen wie ueberall sonst im Rechenkern (keine eigene KPI-Welt,
Teil 4 Abschnitt 9 gilt auch hier).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .core_kpis import compute_core_kpis
from .fib_stats import FibValue
from .types import RiskFraction, RiskMode, RMultiple

# ---------------------------------------------------------------------------
# EINZIGE Definition der ersetzbaren Pools (siehe Chat: "Definition von
# Fib 1 und dem ersetzbaren Gewinner-Pool eindeutig"). Zaehlung
# (berechne_ersetzungen), Markierung (markiere_ersetzte_trades) und
# Pool-Uebersicht (pool_uebersicht) benutzen ALLE genau diese Konstanten -
# es gibt keine zweite, abweichende Definition mehr.
#   2 -> 1        : Gewinner mit (gesetzt, geworden) in POOL_2_AUF_1, also
#                   ALLE Gewinner, die bis (mindestens) Fib 2 gelaufen sind:
#                   (2,2) und (2,3). (2,1) lief nur bis Fib 1 -> nicht im Pool.
#                   (Entscheidung des Nutzers, siehe Chat - frueher stand hier
#                   (2,1)+(2,2) und (2,3) war ausdruecklich ausgeschlossen.)
#   3 -> 1 / 3->2 : Gewinner mit (gesetzt, geworden) in POOL_3_QUELLE,
#                   per anteil_31 auf 3->1 und 3->2 aufgeteilt
# ---------------------------------------------------------------------------
POOL_2_AUF_1 = ((2, 2), (2, 3))
POOL_3_QUELLE = ((3, 3),)


@dataclass(frozen=True)
class ErsetzungsEinstellungen:
    """Entspricht den drei Schaltern + Gewichtungen + 3,1-Anteil im UI."""
    kpi_21_enabled: bool
    kpi_31_enabled: bool
    kpi_32_enabled: bool
    gewichtung_21: float
    gewichtung_2x: float
    gewichtung_31: float
    gewichtung_32: float
    gewichtung_33: float
    anteil_31: float  # 0.0 - 1.0


# ---------------------------------------------------------------------------
# Ebene 1: Gewinn-R-Normalisierung (wiederaufgebaut, siehe Chat + Modul-Docstring)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GewinnRNormalisierung:
    """Ebene 1: ersetzt ALLE Gewinner einer Fib-Gruppe durch einen einzigen,
    fest eingegebenen R-Wert - OHNE zusaetzliche Skalierung durch das
    trade-eigene Risiko (Nutzerzitat: "alle Fib-2-Gewinne machen 1,5%
    Gewinn bei 1% Risiko, und das fuer alle Fibs" -> R_effektiv wird also
    direkt auf den eingegebenen Wert gesetzt, fuer jeden betroffenen
    Gewinner gleich).

    Fib-Gruppen-Zugehoerigkeit (verbindlich, siehe Chat):
      - Fib 1: alle Gewinner mit geworden == 1 (gesetzt beliebig)
      - Fib 2: alle Gewinner mit geworden == 2 (gesetzt beliebig, ALSO
        AUSDRUECKLICH INKLUSIVE (1,2)- und (3,2)-Trades)
      - Fib 3: NUR (gesetzt=3, geworden=3) - bewusst NICHT auf (1,3)/(2,3)
        erweitert, obwohl die auch geworden=3 haben (historisches Zitat
        aus dem Altcode: "alle 3,3-Gewinner", explizit bestaetigt)

    ACHTUNG, EIGENE DEFINITION - NICHT verwechseln mit den Ebene-2-Pools
    unten (berechne_ersetzungen): der dortige "2->1"-Pool besteht aus den
    Gewinnern (2,2)+(2,3), siehe POOL_2_AUF_1. "Fib 2" meint hier (Ebene 1)
    alle Gewinner mit geworden=2 - also auch (1,2) und (3,2), aber NICHT
    (2,3) (geworden=3). Zwei getrennte Definitionen, gewollt (siehe Chat).

    Ein Feld auf None lassen = dieses Level bleibt unveraendert (kein
    impliziter Standardwert).
    """
    fib1_r: Optional[float] = None
    fib2_r: Optional[float] = None
    fib3_r: Optional[float] = None

    def __post_init__(self) -> None:
        # Ein Gewinn-R <= 0 wuerde Gewinner stillschweigend in BE/Verlierer
        # verwandeln (kuenstliche Aenderung der Gewinnerzahl) - nicht erlaubt.
        for name in ("fib1_r", "fib2_r", "fib3_r"):
            wert = getattr(self, name)
            if wert is not None and not wert > 0:
                raise ValueError(
                    f"Ebene 1: {name} muss groesser als 0 sein (ein Gewinn-R <= 0 "
                    "wuerde Gewinner in Verlierer/BE verwandeln)."
                )


def wende_gewinn_r_normalisierung_an(
    r_effektiv: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    normalisierung: GewinnRNormalisierung,
) -> List[RMultiple]:
    """Wendet Ebene 1 an (siehe GewinnRNormalisierung-Docstring).

    Nur Gewinner (R_effektiv > 0) werden ueberhaupt betrachtet - Verlierer
    und Break-Even-Trades bleiben unberuehrt, auch wenn sie zufaellig
    einen Fib-Wert tragen (siehe Handoff-Doku: nicht ausnahmslos nur
    Gewinner haben einen Fib-Wert). Da "geworden" pro Trade genau einen
    Wert hat, kann ein Trade nie mehr als eine der drei Regeln treffen.
    """
    neue_r = list(r_effektiv)
    for i, (r, f) in enumerate(zip(neue_r, fibs)):
        if r is None or r <= 0 or f is None:
            continue
        gesetzt, geworden = f
        if normalisierung.fib1_r is not None and geworden == 1:
            neue_r[i] = normalisierung.fib1_r
        elif normalisierung.fib2_r is not None and geworden == 2:
            neue_r[i] = normalisierung.fib2_r
        elif normalisierung.fib3_r is not None and gesetzt == 3 and geworden == 3:
            neue_r[i] = normalisierung.fib3_r
    return neue_r


# ---------------------------------------------------------------------------
# Konfidenzintervalle je Pool (neu, siehe Chat)
# ---------------------------------------------------------------------------


def _wilson_score_intervall(erfolge: int, n: int, z: float = 1.959964) -> Tuple[float, float]:
    """95%-Wilson-Score-Konfidenzintervall fuer eine Trefferquote (Anteil).

    Robuster als die einfache Normalapproximation bei kleinen n oder
    Anteilen nahe 0/1 (bleibt immer innerhalb [0, 1], bricht dort nicht
    zusammen) - Standardmethode fuer genau diesen Fall (kleine Pools).
    """
    if n <= 0:
        return (0.0, 0.0)
    p = erfolge / n
    denom = 1.0 + z * z / n
    mitte = (p + z * z / (2 * n)) / denom
    spanne = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, mitte - spanne), min(1.0, mitte + spanne))


def pool_konfidenzintervalle(fibs: Sequence[FibValue]) -> List[Dict[str, object]]:
    """95%-Konfidenzintervall der Trefferquote fuer die Fib-Uebergaenge
    2->1, 3->1, 3->2.

    "X -> Y": von ALLEN Trades, die bei Fib X gesetzt wurden (gesetzt=X,
    unabhaengig vom tatsaechlichen geworden-Ergebnis), wie viele sind
    tatsaechlich auf geworden=Y gelandet?
      N = Anzahl gesetzt=X (alle geworden-Auspraegungen zusammengezaehlt)
      k = davon Anzahl mit geworden=Y
    Reine Fib-Uebergangshaeufigkeit - unabhaengig von Gewinn/Verlust,
    Gewichtung, Veraenderung% oder den drei Schaltern (das sind alles
    Eigenschaften der Ersetzungs-SIMULATION, nicht der Rohdaten selbst).

    Verifiziert (siehe Chat): mit n=24/k=3 (2->1), n=25/k=3 (3->1) und
    n=25/k=2 (3->2) reproduziert die Wilson-Formel exakt die vom Nutzer
    vorgegebenen Beispielwerte 4,3-31,0% / 4,2-30,0% / 2,2-25,0%.
    """
    def _zaehlen(gesetzt_ziel: int, geworden_ziel: Optional[int] = None) -> int:
        if geworden_ziel is None:
            return sum(1 for f in fibs if f is not None and f[0] == gesetzt_ziel)
        return sum(1 for f in fibs if f == (gesetzt_ziel, geworden_ziel))

    zeilen: List[Dict[str, object]] = []
    for label, gesetzt_ziel, geworden_ziel in (("2 → 1", 2, 1), ("3 → 1", 3, 1), ("3 → 2", 3, 2)):
        n = _zaehlen(gesetzt_ziel)
        k = _zaehlen(gesetzt_ziel, geworden_ziel)
        lo, hi = _wilson_score_intervall(k, n)
        zeilen.append({
            "kennzahl": label,
            "n": n,
            "ci_low": lo,
            "ci_high": hi,
            "trefferquote": (k / n) if n else None,
        })
    return zeilen


def _pool_gewinner(r_effektiv, fibs, tupel) -> int:
    """Anzahl GEWINNER (R > 0), deren (gesetzt, geworden) in `tupel` liegt."""
    return sum(1 for r, f in zip(r_effektiv, fibs) if f in tupel and r > 0)


def _anzahl_ersetzen(pool_groesse: int, veraenderung_prozent: float, tempo: float = 1.0) -> int:
    """Veraenderung% X -> X% * tempo des EIGENEN, tatsaechlich vorhandenen
    Pools, nie mehr als 100 % davon.

    tempo ist das RELATIVE Tempo des Pfads (>= 1, siehe berechne_ersetzungen):
    der Pfad mit der kleinsten Gewichtung hat tempo=1 (linear), alle anderen
    entsprechend mehr. Der tatsaechliche CSV-Bestand (pool_groesse) ist die
    harte Obergrenze - die Gewichtung vergroessert den Pool nie, sie bestimmt
    nur, wie frueh ein Pfad seinen eigenen Pool abgebaut hat.
    """
    if pool_groesse <= 0 or veraenderung_prozent <= 0:
        return 0
    anteil = min(veraenderung_prozent / 100.0 * max(tempo, 0.0), 1.0)
    return min(round(pool_groesse * anteil), pool_groesse)


def berechne_ersetzungen(
    r_effektiv: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    veraenderung_prozent: float,
    einstellungen: ErsetzungsEinstellungen,
) -> Dict[str, int]:
    """Berechnet, wie viele Trades je Pfad bei diesem Veraenderung%-Wert
    ersetzt werden - nur die Zaehlung, noch keine Markierung.

    KORRIGIERT (siehe Chat, zwei Aenderungen):
    1. Die Pool-Groesse zaehlt nur GEWINNER (R > 0) mit dem jeweiligen
       Fib-Wert - exakt das, was markiere_ersetzte_trades() tatsaechlich
       markieren KANN (vorher zaehlten auch Verlierer mit, die nie
       markiert werden).
    2. "2->1" ist EIN Pool ((2,2)+(2,3) zusammen, nicht zwei getrennt
       gewichtete), jeder der drei Pfade hat sein EIGENES, unabhaengiges
       Veraenderung%-Tempo auf seinem EIGENEN Pool - KEIN gemeinsamer
       Gesamt-Topf ueber die Pfade (z.B. bei 50%: 2->1 nimmt 50% vom
       2->1-Pool, 3->1 nimmt 50% vom 3->1-Pool, unabhaengig voneinander).
       Gewichtung (wieder freigeschaltet, siehe Chat): sie vergroessert den
       Pool NIE - der CSV-Bestand an Gewinnern ist immer die harte
       Obergrenze. Sie bestimmt nur das VERHAELTNIS, in dem die aktiven
       Pfade abgebaut werden: Gesamtgewichtung je Pfad (2->1 = gewichtung_21
       * gewichtung_2x, 3->1 = gewichtung_31 * gewichtung_33, 3->2 =
       gewichtung_32 * gewichtung_33); der Pfad mit der kleinsten
       Gesamtgewichtung laeuft linear (X% Veraenderung = X% seines Pools),
       die anderen entsprechend schneller, hoechstens bis 100% ihres
       eigenen Pools. Gleiche Gewichtungen (egal wie hoch) = alle linear.
       Bei 100% ist jeder aktive Pool immer vollstaendig ersetzt.
       anteil_31 bleibt zustaendig fuer die Aufteilung des gemeinsamen
       (3,3)-Quellpools auf 3->1 und 3->2 - eine eigene Einstellung.
    """
    pool_21 = _pool_gewinner(r_effektiv, fibs, POOL_2_AUF_1)
    count_33 = _pool_gewinner(r_effektiv, fibs, POOL_3_QUELLE)

    anteil_31 = max(0.0, min(1.0, einstellungen.anteil_31))
    pool_31 = round(count_33 * anteil_31)
    pool_32 = count_33 - pool_31

    pools = {"2_auf_1": pool_21, "3_auf_1": pool_31, "3_auf_2": pool_32}
    aktiv = {
        "2_auf_1": einstellungen.kpi_21_enabled,
        "3_auf_1": einstellungen.kpi_31_enabled,
        "3_auf_2": einstellungen.kpi_32_enabled,
    }
    # Gesamtgewichtung je Pfad = Pfad-Gewichtung * Gruppen-Gewichtung:
    #   2->1: gewichtung_21 * gewichtung_2x   (2,x = der (2,2)+(2,3)-Pool)
    #   3->1: gewichtung_31 * gewichtung_33   (3,3 = der gemeinsame (3,3)-Pool)
    #   3->2: gewichtung_32 * gewichtung_33
    gewicht = {
        "2_auf_1": einstellungen.gewichtung_21 * einstellungen.gewichtung_2x,
        "3_auf_1": einstellungen.gewichtung_31 * einstellungen.gewichtung_33,
        "3_auf_2": einstellungen.gewichtung_32 * einstellungen.gewichtung_33,
    }
    for pfad, aktiv_flag in aktiv.items():
        if aktiv_flag and not gewicht[pfad] > 0:   # auch NaN/0/negativ
            raise ValueError(
                "Gewichtung muss groesser als 0 sein (Pfad "
                + pfad.replace("_auf_", " -> ") + ")."
            )

    # Relatives Tempo: nur die AKTIVEN Pfade mit nicht-leerem Pool zaehlen fuer
    # die Normierung; der Pfad mit der kleinsten Gesamtgewichtung laeuft linear.
    relevant = [gewicht[p] for p in pools if aktiv[p] and pools[p] > 0]
    kleinste = min(relevant) if relevant else 1.0

    ersetzt = {
        pfad: (_anzahl_ersetzen(pools[pfad], veraenderung_prozent, gewicht[pfad] / kleinste) if aktiv[pfad] else 0)
        for pfad in pools
    }
    return ersetzt


def markiere_ersetzte_trades(
    r_effektiv: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    ersetzungen: Dict[str, int],
) -> List[RMultiple]:
    """Setzt die berechnete Anzahl Trades je Pfad auf R_effektiv = 0.

    Nur Gewinner-Trades (R > 0) werden ueberhaupt betrachtet. Ein Trade
    wird nie doppelt ersetzt (auch nicht ueber 3->1/3->2 hinweg, die aus
    demselben (3,3)-Pool stammen).
    """
    neue_r: List[RMultiple] = list(r_effektiv)
    schon_ersetzt = [False] * len(neue_r)

    rest_21 = ersetzungen.get("2_auf_1", 0)
    rest_31 = ersetzungen.get("3_auf_1", 0)
    rest_32 = ersetzungen.get("3_auf_2", 0)

    # 2 -> 1: gesetzt=2, geworden in {1, 2} - BUGFIX gegenueber Altcode
    # (dort wurde auch geworden=3 faelschlich akzeptiert).
    for i, (r, f) in enumerate(zip(neue_r, fibs)):
        if rest_21 <= 0:
            break
        if r <= 0 or f is None or schon_ersetzt[i]:
            continue
        if f in POOL_2_AUF_1:
            neue_r[i] = 0.0
            schon_ersetzt[i] = True
            rest_21 -= 1

    # 3 -> 1: aus dem (3,3)-Pool
    for i, (r, f) in enumerate(zip(neue_r, fibs)):
        if rest_31 <= 0:
            break
        if r <= 0 or f is None or schon_ersetzt[i]:
            continue
        if f in POOL_3_QUELLE:
            neue_r[i] = 0.0
            schon_ersetzt[i] = True
            rest_31 -= 1

    # 3 -> 2: aus dem verbleibenden (3,3)-Pool
    for i, (r, f) in enumerate(zip(neue_r, fibs)):
        if rest_32 <= 0:
            break
        if r <= 0 or f is None or schon_ersetzt[i]:
            continue
        if f in POOL_3_QUELLE:
            neue_r[i] = 0.0
            schon_ersetzt[i] = True
            rest_32 -= 1

    return neue_r


def _zeile(
    veraenderung: int,
    ersetzungen: Dict[str, int],
    r_liste: Sequence[RMultiple],
    risk: RiskFraction,
    mode: RiskMode,
) -> Dict[str, object]:
    """Eine Tabellenzeile - alle Kennzahlen aus compute_core_kpis(), also
    derselben Funktion wie das Dashboard (siehe core_kpis-Modul-Docstring).
    Avg Win/Avg Loss/EV sind R-Werte; die Prozent-Anzeige ist
    core_kpis.r_to_account_pct().
    """
    k = compute_core_kpis(r_liste, risk, mode)
    return {
        "veraenderung": veraenderung,
        "2_auf_1": ersetzungen["2_auf_1"],
        "3_auf_1": ersetzungen["3_auf_1"],
        "3_auf_2": ersetzungen["3_auf_2"],
        "n": k["n"],
        "winners": k["winners"],
        "losers": k["losers"],
        "be": k["be"],
        "winrate": k["winrate"],
        "ev": k["ev_r"],
        "drawdown": k["max_dd"],
        "avg_drawdown": k["avg_dd"],
        "avg_dd_trades": k["avg_dd_trades"],
        "max_trades_dd": k["max_trades_dd"],
        "avg_win_r": k["avg_win_r"],
        "avg_loss_r": k["avg_loss_r"],
        # veralteter Alias (nur Desktop-Kompatibilitaet) - ist ein R-WERT,
        # KEIN Prozentwert und KEIN Dezimalanteil. Neue Stellen: avg_win_r.
        "avg_win": k["avg_win_r"],
        "sharpe": k["sharpe"],
    }


def basis_zeile(
    r_effektiv: Sequence[RMultiple],
    risk: RiskFraction,
    mode: RiskMode,
) -> Dict[str, object]:
    """0 % Veraenderung = exakt unveraenderte Basis (nichts wird ersetzt)."""
    null = {"2_auf_1": 0, "3_auf_1": 0, "3_auf_2": 0}
    return _zeile(0, null, list(r_effektiv), risk, mode)


def pool_uebersicht(
    r_effektiv: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    einstellungen: ErsetzungsEinstellungen,
) -> Dict[str, object]:
    """Eindeutige Bestandsaufnahme: wie viele Trades/Gewinner/Verlierer/BE
    es je (gesetzt, geworden)-Kombination gibt und welche davon in welchem
    ersetzbaren Pool liegen. Nutzt dieselben Pool-Konstanten wie Zaehlung
    und Markierung (POOL_2_AUF_1 / POOL_3_QUELLE).
    """
    def _bucket(treffer) -> Dict[str, int]:
        werte = [r for r, f in zip(r_effektiv, fibs) if treffer(f)]
        return {
            "n": len(werte),
            "winners": sum(1 for r in werte if r > 0),
            "losers": sum(1 for r in werte if r < 0),
            "be": sum(1 for r in werte if r == 0),
        }

    def _label(f) -> str:
        if f in POOL_2_AUF_1:
            return "2 → 1"
        if f in POOL_3_QUELLE:
            return "3 → 1 / 3 → 2"
        return "-"

    raster = []
    bekannt = set()
    for gesetzt in (1, 2, 3):
        for geworden in (1, 2, 3):
            f = (gesetzt, geworden)
            bekannt.add(f)
            b = _bucket(lambda x, f=f: x == f)
            b.update({"gesetzt": gesetzt, "geworden": geworden, "pool": _label(f)})
            raster.append(b)
    sonstige = _bucket(lambda x: x not in bekannt)

    pool_21 = _pool_gewinner(r_effektiv, fibs, POOL_2_AUF_1)
    count_33 = _pool_gewinner(r_effektiv, fibs, POOL_3_QUELLE)
    anteil_31 = max(0.0, min(1.0, einstellungen.anteil_31))
    pool_31 = round(count_33 * anteil_31)
    pool_32 = count_33 - pool_31
    aktiv = (
        (pool_21 if einstellungen.kpi_21_enabled else 0)
        + (pool_31 if einstellungen.kpi_31_enabled else 0)
        + (pool_32 if einstellungen.kpi_32_enabled else 0)
    )
    # Bilanz je Fib-Gruppe (gesetzt = 1/2/3, wie die Gruppenanzahl-Kacheln):
    # warum werden bei 100 % nicht ALLE Gewinner einer Gruppe ersetzt?
    ers100 = berechne_ersetzungen(r_effektiv, fibs, 100, einstellungen)
    pfade_je_gruppe = {2: ("2_auf_1",), 3: ("3_auf_1", "3_auf_2")}
    pool_tupel = POOL_2_AUF_1 + POOL_3_QUELLE
    gruppen = []
    for g in (1, 2, 3):
        gewinner = [r > 0 for r, f in zip(r_effektiv, fibs) if f is not None and f[0] == g]
        im_pool = sum(
            1 for r, f in zip(r_effektiv, fibs)
            if r > 0 and f is not None and f[0] == g and f in pool_tupel
        )
        ersetzt = sum(ers100[pfad] for pfad in pfade_je_gruppe.get(g, ()))
        n_g = sum(1 for f in fibs if f is not None and f[0] == g)
        w_g = sum(gewinner)
        gruppen.append({
            "gruppe": g,
            "trades": n_g,
            "winners": w_g,
            "im_pool": im_pool,
            "ersetzt_100": ersetzt,
            "ausserhalb_pool": w_g - im_pool,   # Gewinner mit Fib-Kombination ausserhalb der Pools
            "pfad_aus": im_pool - ersetzt,      # im Pool, aber Pfad deaktiviert / Anteil-Aufteilung
        })

    return {
        "raster": raster,
        "gruppen": gruppen,
        "sonstige": sonstige,
        "pools": {"2_auf_1": pool_21, "3_auf_1": pool_31, "3_auf_2": pool_32},
        "gewinner_gesamt": sum(1 for r in r_effektiv if r > 0),
        "gewinner_ersetzbar_aktiv": aktiv,
    }


def robustheitstabelle(
    r_effektiv: Sequence[RMultiple],
    fibs: Sequence[FibValue],
    risk: RiskFraction,
    mode: RiskMode,
    einstellungen: ErsetzungsEinstellungen,
    schritt: int = 5,
) -> List[Dict[str, object]]:
    """Sweept Veraenderung% von `schritt` bis 100 (in `schritt`-Schritten).

    Jede Zeile: ersetzen -> markieren -> compute_core_kpis() (dieselbe
    Funktion wie das Dashboard). 0 % ist die separate basis_zeile().
    """
    zeilen: List[Dict[str, object]] = []
    for veraenderung in range(schritt, 101, schritt):
        ersetzungen = berechne_ersetzungen(r_effektiv, fibs, veraenderung, einstellungen)
        transformiert = markiere_ersetzte_trades(r_effektiv, fibs, ersetzungen)
        zeilen.append(_zeile(veraenderung, ersetzungen, transformiert, risk, mode))
    return zeilen
