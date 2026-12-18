"""Definitionen-Tab (Web): Texte aus app.py (definitions_page) uebernommen.

3 davon wurden korrigiert (siehe Chat) - sie beschrieben eine andere
Formel/Methode als der tatsaechliche Rechenkern-Code verwendet (die
Berechnungen selbst waren/sind korrekt, nur die ERKLAERTEXTE waren
veraltet): Sharpe Ratio (kein risikofreier Zins wird abgezogen),
Expectancy (direkter Mittelwert aller R-Werte, nicht aus Winrate/
Ø Gewinn/Ø Verlust zusammengesetzt), Risk of Ruin (Monte-Carlo-
Simulation, keine geschlossene Formel).
"""
from __future__ import annotations

from flask import Blueprint, render_template

bp = Blueprint("definitions", __name__)

ITEMS = [('Profit Factor',
  'Misst das Verhältnis aller Gewinne zu allen Verlusten.\n'
  '(Bruttogewinn / Bruttoverlust)\n'
  '\n'
  'Int.:\n'
  '> 2,0    Sehr profitabel\n'
  '1,0–2,0  Profitabel\n'
  '< 1,0    Unprofitabel'),
 ('Sharpe Ratio',
  'Misst die Rendite im Verhältnis zu ihrer Schwankung.\n'
  '(Ø Trade-Return ÷ Stichproben-Standardabweichung der Trade-Returns)\n'
  '\n'
  'Trade-Return = R-Wert × Risiko pro Trade. KEIN risikofreier Zins wird\n'
  'abgezogen, keine Annualisierung.\n'
  '\n'
  'Int.:\n'
  '> 2,0    Sehr gut\n'
  '1,0–2,0  Gut\n'
  '0–1,0    Schwach\n'
  '< 0      Negativ'),
 ('Expectancy',
  'Zeigt den durchschnittlich erwarteten Gewinn oder Verlust pro Trade.\n'
  '    (Σ aller R-Werte ÷ Anzahl Trades)\n'
  '\n'
  'Direkter Mittelwert, NICHT aus Winrate/Ø Gewinn/Ø Verlust zusammen-\n'
  'gesetzt - alle Trades zählen mit, auch Break-Even.\n'
  '\n'
  'Int.:\n'
  '> 0      Profitabel\n'
  '= 0      Break-even\n'
  '< 0      Unprofitabel'),
 ('Risk of Ruin',
  'Gibt an, wie oft eine simulierte Kontokurve mit den Eigenschaften dieser\n'
  'Trades (Winrate, Ø Gewinn, Ø Verlust, Risiko pro Trade) ein definiertes\n'
  'Verlustniveau erreicht.\n'
  '\n'
  'Methode: Monte-Carlo-Simulation (1000 zufällige Trade-Reihenfolgen, KEIN\n'
  'fester Zufalls-Seed, keine geschlossene Formel) - das Ergebnis schwankt\n'
  'dadurch leicht zwischen zwei Berechnungen mit identischen Einstellungen.\n'
  '\n'
  'Hinweis:\n'
  'Das Verlustniveau ist frei wählbar (z. B. 10 % bei einer Prop Firm oder 100 % beim '
  'Totalverlust).\n'
  '\n'
  'Int.:\n'
  '< 1 %    Sehr gering\n'
  '1–5 %    Akzeptabel\n'
  '> 5 %    Erhöhtes Risiko'),
 ('Equity (Festes Risiko)',
  'Die Positionsgröße bleibt bei jedem Trade gleich.\n'
  '    (Festes Risiko pro Trade)\n'
  '\n'
  '    Lineares Wachstum'),
 ('Equity (Dynamisches Risiko)',
  'Die Positionsgröße passt sich nach jedem Trade dem aktuellen Kontostand an.\n'
  '    (Risiko in % des aktuellen Kapitals)\n'
  '\n'
  '    Exponentielles Wachstum'),
 ('Max DD (KPI-TAB)',
  'Zeigt den größten prozentualen Rückgang des Kapitals\n'
  'vom bisherigen Höchststand bis zum tiefsten Punkt.\n'
  '\n'
  'Der Wert zeigt damit die stärkste Drawdown-Phase innerhalb\n'
  'der ausgewerteten Trades.\n'
  '\n'
  'Berechnung:\n'
  'Der aktuelle Kontostand wird fortlaufend mit dem bisherigen\n'
  'Höchststand verglichen. Der größte daraus entstehende\n'
  'prozentuale Rückgang ist der Max DD.\n'
  '\n'
  'Interpretation:\n'
  'Je niedriger der Wert, desto geringer war der maximale\n'
  'Kapitalrückgang.'),
 ('Avg DD (KPI-TAB)',
  'Zeigt den durchschnittlichen maximalen Drawdown\n'
  'über alle erkannten Drawdown-Phasen.\n'
  '\n'
  'Für jede Drawdown-Phase wird der tiefste Punkt ermittelt.\n'
  'Anschließend werden die maximalen Drawdowns aller Phasen\n'
  'gemittelt.\n'
  '\n'
  'Für jede einzelne Drawdown-Phase wird nur der jeweils\n'
  'tiefste Punkt dieser Phase genommen. Anschließend werden\n'
  'diese maximalen Drawdowns aller Phasen miteinander\n'
  'gemittelt.\n'
  '\n'
  'Interpretation:\n'
  'Ein niedriger Avg DD bedeutet, dass die Drawdown-Phasen\n'
  'im Durchschnitt weniger stark ausfallen.')]


POISSON_ITEMS = [
    ("Poisson-Tab: Überblick", """Zählt, wie oft Verlust- bzw. Gewinnserien in einem Zeitraum (Woche, Monat, Jahr) auftreten.

Datenbasis: rohe CSV-Renditen r = Spalte 1 ÷ 100 (z. B. −0,50 % → r = −0,005) und das Datum (Spalte 4). Das trade-eigene Risiko und das Risiko-Feld gehen NICHT ein. Trades ohne lesbares Datum werden übersprungen.

Die drei Blöcke (Wahrscheinlichkeit, Beobachtungen, Erwartete) haben je einen eigenen Zeitraum. Jeder Block zeigt vier Kennzahlen: Loss-Serie, Win-Serie, Consecutive Losses, Consecutive Wins."""),
    ("Poisson: Parameter und Zeitraum", """Loss/Win Series Threshold S (%): Mindestgröße einer Serie (Standard 5).
Consecutive Threshold m (Trades): Mindestlänge einer Folge (Standard 3).

Zeitraum je Block:
  Weekly:  Jahr + Kalenderwoche (%Y-W%W, Woche beginnt Montag, Tage vor dem ersten Montag des Jahres = Woche 00)
  Monthly: Jahr + Monat
  Yearly:  Jahr

n_Z = Anzahl der Zeiträume, in denen mindestens ein Trade mit lesbarem Datum liegt.
Innerhalb eines Zeitraums gilt die Reihenfolge der CSV-Zeilen."""),
    ("Poisson: Loss-Serie / Win-Serie", """Serie = maximale Folge unmittelbar aufeinanderfolgender Trades innerhalb EINES Zeitraums:
  Verlustserie: alle r < 0
  Gewinnserie:  alle r > 0
Ein Trade mit r = 0 (BE) oder mit dem anderen Vorzeichen beendet die Serie; an Zeitraumgrenzen wird getrennt.

Eine Serie zählt als Ereignis, wenn die Summe ihrer Renditen die Schwelle erreicht:
  Verlustserie: Σr ≤ −S / 100
  Gewinnserie:  Σr ≥ +S / 100
Jede Serie wird höchstens einmal gezählt. Anzahl = Summe über alle Zeiträume."""),
    ("Poisson: Consecutive Losses / Wins", """Wie Serie (maximale Folge von r < 0 bzw. r > 0 innerhalb eines Zeitraums), aber das Kriterium ist die LÄNGE, nicht die Summe:
  Die Folge zählt als Ereignis, wenn ihre Länge ≥ m Trades ist.

Jede Folge wird höchstens einmal gezählt (eine Folge der Länge 7 zählt bei m = 3 einmal, nicht fünfmal). Die Höhe der Renditen spielt keine Rolle."""),
    ("Poisson: Block „Wahrscheinlichkeit“", """Zeigt nur die eingestellten Parameter - KEINE berechnete Wahrscheinlichkeit:
  Loss-Serie / Win-Serie:              der Threshold S in %
  Consecutive Losses / Wins:           die Mindestlänge m in Trades

Der Zeitraum dieses Blocks wird nicht verwendet."""),
    ("Poisson: Block „Beobachtungen“", """Durchschnittliche Anzahl Ereignisse pro Zeitraum (im Zeitraum dieses Blocks):

  Beobachtungen = Anzahl Ereignisse ÷ n_Z

gilt gleichermaßen für Loss-Serie, Win-Serie, Consecutive Losses und Consecutive Wins."""),
    ("Poisson: Block „Erwartete“", """  Erwartete = Σ über Zeiträume ( Rate × N_Z ) ÷ n_Z

  Rate = Anzahl Ereignisse insgesamt ÷ Anzahl aller Trades   (Ereignisse je Trade)
  N_Z  = Anzahl Trades im jeweiligen Zeitraum

Kritischer Hinweis: Weil Σ N_Z = alle Trades ist, folgt Erwartete = Anzahl Ereignisse ÷ n_Z. Bei gleichem Zeitraum ist das mathematisch EXAKT derselbe Wert wie „Beobachtungen“. Unterschiede zwischen den Blöcken entstehen nur, weil jeder Block einen eigenen Zeitraum hat.

Das Tab rechnet keine Poisson-Verteilung (kein P(X = k) = e^(−λ) · λ^k ÷ k!)."""),
]
ITEMS = ITEMS + POISSON_ITEMS


@bp.get("/definitionen")
def view():
    return render_template("definitions.html", items=ITEMS)
