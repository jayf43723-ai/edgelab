import pytest

from rechenkern import gesetzt_counts, weiterlauf


def test_weiterlauf_1_zu_2_teil4_abschnitt6():
    # Fib 1 = 85 Trades, davon 15x Fib 1 -> 2 => 15/85 = 17.65 %
    fibs = [(1, 2)] * 15 + [(1, 1)] * (85 - 15)
    result = weiterlauf(fibs)
    assert result["1->2"] == pytest.approx(15 / 85, abs=1e-6)
    assert round(result["1->2"] * 100, 2) == 17.65


def test_weiterlauf_2_zu_3_teil4_abschnitt6():
    # Fib 2 = 52 Trades, davon 38x Fib 2 -> 3 => 38/52 = 73.08 %
    fibs = [(2, 3)] * 38 + [(2, 2)] * (52 - 38)
    result = weiterlauf(fibs)
    assert round(result["2->3"] * 100, 2) == 73.08


def test_nenner_regel_andere_gruppen_zaehlen_nicht_mit_teil4_abschnitt5():
    # Fib-3-Trades duerfen weder in den 1->2/1->3- noch in den 2->3-Nenner.
    fibs = [(1, 2), (1, 1), (3, 3), (3, 3), (3, 3)]
    result = weiterlauf(fibs)
    assert result["1->2"] == pytest.approx(1 / 2)  # Nenner = nur die 2 Fib-1-Trades
    assert result["2->3"] is None  # keine Fib-2-Trades vorhanden -> None, nicht 0


def test_gesetzt_counts():
    fibs = [(1, 1), (1, 2), (2, 3), None, (3, 3)]
    assert gesetzt_counts(fibs) == {1: 2, 2: 1, 3: 1}
