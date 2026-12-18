"""
Regressionstest gegen die synthetische Demo-CSV (demo_trades.csv).

Die Werte sind das Ergebnis der festgelegten Formeln auf der
synthetischen Demo-Datei und dienen als Regressionsanker fuer kuenftige
Aenderungen an genau diesem Code.

Seit Abschnitt D1 wird immer zuerst R_effektiv gebildet (R_roh * Trade-
Risiko-Anteil aus CSV-Spalte 2), bevor irgendeine KPI-Funktion aufgerufen
wird. Trades/Gewinner/Verlierer/BE/Winrate aendern sich dadurch nicht
(nur das Vorzeichen zaehlt), Ø Gewinn/Ø Verlust/Bester Trade/EV/PF etc.
schon.
"""
import os

import pytest

from rechenkern import (
    average_loss,
    build_effective_r_values,
    combination_counts,
    count_trades,
    fraction_to_percent,
    gesetzt_counts,
    load_trades_raw,
    losers,
    profit_factor,
    risk_percent_to_fraction,
    winners,
    winrate,
)

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "demo_trades.csv"
)


@pytest.fixture(scope="module")
def real_data():
    r_roh, fibs, trade_risks, _fund_bias_raw, _dates = load_trades_raw(FIXTURE_PATH)
    r_effektiv = build_effective_r_values(r_roh, trade_risks)
    return {"r_effektiv": r_effektiv, "fibs": fibs}


def test_trade_anzahl(real_data):
    assert count_trades(real_data["r_effektiv"]) == 237


def test_gewinner_verlierer_be_unveraendert_durch_r_effektiv(real_data):
    # Klassifikation haengt nur vom Vorzeichen ab - R_effektiv aendert
    # daran nichts, weil der Trade-Risiko-Anteil immer positiv ist.
    r = real_data["r_effektiv"]
    assert len(winners(r)) == 98
    assert len(losers(r)) == 122
    assert count_trades(r) - len(winners(r)) - len(losers(r)) == 17


def test_winrate_unveraendert_durch_r_effektiv(real_data):
    assert round(winrate(real_data["r_effektiv"]) * 100, 1) == 44.5


def test_avg_verlust_mit_r_effektiv(real_data):
    # Mit R_effektiv (statt R_roh) ergibt sich fuer die Demo-Datei ein
    # anderer Wert als eine reine Roh-R-Rechnung - siehe Docstring oben.
    risk = risk_percent_to_fraction(1.0)
    avg_loss_pct = fraction_to_percent(average_loss(real_data["r_effektiv"]) * risk)
    assert round(avg_loss_pct, 2) == 0.67


def test_profit_factor_mit_r_effektiv(real_data):
    assert round(profit_factor(real_data["r_effektiv"]), 2) == 2.07


def test_fib_gesetzt_counts_exakt_wie_screenshot(real_data):
    # Diese Uebereinstimmung ist unabhaengig von R_effektiv (reine
    # Zaehlung), deshalb weiterhin ein starker Regressionsanker.
    assert gesetzt_counts(real_data["fibs"]) == {1: 54, 2: 24, 3: 25}


def test_fib_haeufigkeiten_exakt_wie_screenshot(real_data):
    assert combination_counts(real_data["fibs"]) == {
        (1, 1): 24, (1, 2): 6, (1, 3): 24,
        (2, 1): 3, (2, 2): 4, (2, 3): 17,
        (3, 1): 3, (3, 2): 2, (3, 3): 20,
    }
