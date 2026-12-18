"""
Jeder Test hier zitiert, aus welchem Abschnitt der Spezifikation das
Handbeispiel stammt. Das ist der Regressionsschutz: eine kuenftige
Aenderung, die eine dieser Formeln verfaelscht, faellt sofort auf.
"""
import math
import pytest

from rechenkern import (
    average_loss,
    average_win,
    best_trade,
    count_trades,
    expected_value,
    max_consecutive_losses,
    profit_factor,
    sharpe_ratio,
    trades_until_3_consecutive_losses,
    winrate,
    worst_trade,
    risk_percent_to_fraction,
)


def test_winrate_teil1_abschnitt8():
    # 85 Gewinner, 171 Verlierer, 5 BE -> Winrate ~= 33.2 %
    r_values = [1] * 85 + [-1] * 171 + [0] * 5
    assert winrate(r_values) == pytest.approx(85 / 256, abs=1e-6)
    assert round(winrate(r_values) * 100, 1) == 33.2


def test_winrate_keine_gewinner_keine_verlierer_ist_none():
    assert winrate([0, 0, 0]) is None


def test_average_win_teil3_abschnitt5():
    # Gewinner: 1R, 2R, 3R -> Oe Gewinn = 2R
    assert average_win([1, 2, 3, -5, 0]) == pytest.approx(2.0)


def test_average_loss_teil3_abschnitt6():
    # Verluste: -1R, -2R, -3R -> Oe Verlust = 2R (positiv angezeigt)
    assert average_loss([-1, -2, -3, 5, 0]) == pytest.approx(2.0)


def test_best_trade_teil3_abschnitt7():
    assert best_trade([1, 2, 5, 3]) == 5


def test_worst_trade_teil3_abschnitt8():
    assert worst_trade([-1, -3, -2]) == -3


def test_expected_value_teil3_abschnitt9():
    # +2R, -1R, +1R, 0R -> Summe 2R / 4 Trades = 0.5R
    assert expected_value([2, -1, 1, 0]) == pytest.approx(0.5)


def test_profit_factor_teil3_abschnitt11():
    # Gewinne 2+3+1=6R, Verluste -1-2=-3R -> PF = 2.0
    assert profit_factor([2, 3, 1, -1, -2]) == pytest.approx(2.0)


def test_profit_factor_ohne_verluste_ist_unendlich_teil3_abschnitt12():
    assert profit_factor([1, 2, 3]) == math.inf


def test_max_consecutive_losses_teil3_abschnitt16():
    # -1,-2,-1,+2,-1,0,-1 -> Serien 3,1,1 -> Max = 3
    r_values = [-1, -2, -1, 2, -1, 0, -1]
    assert max_consecutive_losses(r_values) == 3


def test_break_even_beendet_serie_teil3_abschnitt17():
    r_values = [-1, -1, 0, -1, -1, -1]
    # BE nach 2 Verlusten beendet die erste Serie -> laengste Serie ist 3
    assert max_consecutive_losses(r_values) == 3


def test_trades_bis_3_consecutive_losses_teil3_abschnitt18():
    # +1,-1,+2,-1,-1,-1 -> nach 6 Trades erstmals 3 Verluste in Folge
    r_values = [1, -1, 2, -1, -1, -1]
    assert trades_until_3_consecutive_losses(r_values) == 6


def test_trades_bis_3_consecutive_losses_none_wenn_nie_teil3_abschnitt19():
    r_values = [1, -1, -1, 1, -1, -1]
    assert trades_until_3_consecutive_losses(r_values) is None


def test_sharpe_return_beispiel_teil3_abschnitt13():
    risk = risk_percent_to_fraction(1.0)  # 1 %
    # +2R bei 1 % Risiko -> Return = +2 %
    from rechenkern import trade_returns
    assert trade_returns([2], risk) == pytest.approx([0.02])


def test_sharpe_none_bei_zu_wenig_trades():
    assert sharpe_ratio([1], risk_percent_to_fraction(1.0)) is None


def test_count_trades():
    assert count_trades([1, -1, 0, 2]) == 4
