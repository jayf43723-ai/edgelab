import os

import pytest

from rechenkern import compute_teilprofit_results

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "demo_trades.csv"
)


def _basis(**overrides):
    params = dict(
        csv_path=FIXTURE_PATH,
        mode_label="Fest",
        risk_percent=1.0,
        verlustniveau_percent=10.0,
        fib1_r_level=1.5,
        fib1_percent=50,
        fib1_haeufigkeit=1,
        fib2_r_level=2.6,
        fib2_percent=0,
        fib2_haeufigkeit=1,
        fib3_r_level=4.0,
        ror_simulations=50,
    )
    params.update(overrides)
    return compute_teilprofit_results(**params)


def test_liefert_alle_von_run_teilprofite_erwarteten_schluessel():
    result = _basis()
    erwartet = {
        "trades", "wins", "losses", "be", "winrate", "ev", "avg_win",
        "drawdown", "avg_drawdown", "risk_of_ruin", "profit_factor",
        "sharpe", "equity_curve", "drawdown_curve",
    }
    assert erwartet.issubset(result.keys())


def test_be_werden_bei_fib1_zu_gewinnen():
    # Fib1 > 0: die 7 Fib-BE + der eine Fib-Verlierer werden zu Wins.
    result = _basis(fib1_percent=50, fib2_percent=0)
    assert result["trades"] == 237
    assert result["wins"] == 106
    assert result["losses"] == 121
    assert result["be"] == 10


def test_winrate_bleibt_wie_csv():
    # Die Winrate ist wie in der CSV (nur die Gewinn-Werte sind kuenstlich).
    result = _basis(fib1_percent=0, fib2_percent=0)
    assert round(result["winrate"] * 100, 1) == 44.5


def test_profit_factor_unendlich_wird_als_inf_durchgereicht():
    # Rein konstruiertes Beispiel ohne Verlierer, um math.inf-Handling zu pruefen.
    import math
    from rechenkern import profit_factor
    assert profit_factor([1.0, 2.0]) == math.inf  # Kontrolle der Kernfunktion


def test_equity_curve_ist_in_prozent_einheiten_startet_bei_100():
    result = _basis()
    assert result["equity_curve"][0] == pytest.approx(100.0)


def test_avg_win_ist_bereits_fertige_prozentzahl_nicht_dezimalanteil():
    # Bei realen Gewinner-Trades mit deutlich positivem R muss avg_win
    # eine Zahl deutlich groesser als 1 sein (z.B. ~1-3), nicht ~0.01-0.03
    # wie beim Dashboard-Adapter - das ist die dokumentierte Einheiten-
    # Inkonsistenz zwischen den beiden Alt-Renderern.
    result = _basis(fib1_percent=0, fib2_percent=0)
    assert result["avg_win"] > 0.5


def test_unterschiedliche_fib_einstellungen_aendern_das_ergebnis():
    ohne = _basis(fib1_percent=0, fib2_percent=0)
    mit = _basis(fib1_percent=50, fib2_percent=0)
    assert ohne["ev"] != mit["ev"]
