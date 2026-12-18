import os

import pytest

from rechenkern import compute_weiterlauf_ci_results, weiterlauf_mit_ci, wilson_score_interval

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "demo_trades.csv"
)


def test_wilson_ci_n_null_ist_none():
    assert wilson_score_interval(0, 0) is None


def test_wilson_ci_enthaelt_die_beobachtete_quote():
    # Das Intervall muss die tatsaechliche Quote immer einschliessen.
    lower, upper = wilson_score_interval(6, 54)
    assert lower <= 6 / 54 <= upper


def test_wilson_ci_bleibt_innerhalb_0_1():
    lower, upper = wilson_score_interval(54, 54)  # 100 % Quote, Extremfall
    assert 0.0 <= lower <= upper <= 1.0


def test_wilson_ci_wird_mit_mehr_daten_enger():
    # Gleiche Quote (50 %), aber groesseres n -> engeres Intervall.
    klein = wilson_score_interval(5, 10)
    gross = wilson_score_interval(50, 100)
    breite_klein = klein[1] - klein[0]
    breite_gross = gross[1] - gross[0]
    assert breite_gross < breite_klein


def test_wilson_ci_lehnt_ungueltige_erfolge_ab():
    with pytest.raises(ValueError):
        wilson_score_interval(10, 5)


def test_weiterlauf_mit_ci_exakte_quoten():
    fibs = [(1, 1)] * 24 + [(1, 2)] * 6 + [(1, 3)] * 24 + \
           [(2, 1)] * 3 + [(2, 2)] * 4 + [(2, 3)] * 17 + \
           [(3, 1)] * 3 + [(3, 2)] * 2 + [(3, 3)] * 20
    result = weiterlauf_mit_ci(fibs)
    assert result["1->2"]["n"] == 54
    assert result["1->2"]["anzahl"] == 6
    assert result["1->2"]["anteil"] == pytest.approx(6 / 54)
    assert result["1->3"]["n"] == 54
    assert result["1->3"]["anteil"] == pytest.approx(24 / 54)
    assert result["2->3"]["n"] == 24
    assert result["2->3"]["anteil"] == pytest.approx(17 / 24)


def test_weiterlauf_mit_ci_ci_grenzen_schliessen_beobachtete_quote_ein():
    fibs = [(1, 2)] * 6 + [(1, 1)] * 48 + [(2, 3)] * 17 + [(2, 2)] * 7
    result = weiterlauf_mit_ci(fibs)
    row = result["1->2"]
    assert row["ci_lower"] <= row["anteil"] <= row["ci_upper"]


def test_weiterlauf_mit_ci_kein_fib2_trade_gibt_none():
    fibs = [(1, 2)] * 5 + [(1, 1)] * 5  # keine Fib-2-Trades vorhanden
    result = weiterlauf_mit_ci(fibs)
    assert result["2->3"]["n"] == 0
    assert result["2->3"]["anteil"] is None
    assert result["2->3"]["ci_lower"] is None


def test_kpi_tab_adapter_gegen_demo_csv():
    result = compute_weiterlauf_ci_results(FIXTURE_PATH)
    assert result["1->2"]["n"] == 54
    assert result["1->3"]["n"] == 54
    assert result["2->3"]["n"] == 24
    assert result["1->2"]["anzahl"] == 6
    assert result["1->3"]["anzahl"] == 24
    assert result["2->3"]["anzahl"] == 17
