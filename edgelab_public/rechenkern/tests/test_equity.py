import pytest

from rechenkern import (
    RiskMode,
    build_equity_curve,
    compute_drawdown,
    risk_percent_to_fraction,
    ulcer_index,
)


def test_dynamische_equity_teil2_abschnitt2():
    # Start 100 %, Risiko 1 %, +2R -> 102 %, danach +2R -> 104.04 %
    risk = risk_percent_to_fraction(1.0)
    equity = build_equity_curve([2, 2], risk, RiskMode.DYNAMISCH)
    assert equity[0] == pytest.approx(1.0)
    assert equity[1] == pytest.approx(1.02)
    assert equity[2] == pytest.approx(1.0404)


def test_feste_equity_teil2_abschnitt3():
    # Start 100 %, Risiko 1 %: +2R -> 102 %, +2R -> 104 %, -1R -> 103 %
    risk = risk_percent_to_fraction(1.0)
    equity = build_equity_curve([2, 2, -1], risk, RiskMode.FEST)
    assert equity == pytest.approx([1.0, 1.02, 1.04, 1.03])


def test_max_drawdown_teil2_abschnitt7():
    # Equity 100 -> 110 -> 106 -> 103 -> 107 : Max DD = (110-103)/110 ~= 6.36 %
    equity = [1.00, 1.10, 1.06, 1.03, 1.07]
    result = compute_drawdown(equity)
    assert result.max_dd == pytest.approx(0.0636, abs=1e-4)


def test_drawdown_phase_grenzen_teil2_abschnitt8():
    # 100 -> 110 -> 107 -> 104 -> 108 -> 112 : eine Phase, Tiefpunkt 104,
    # endet (neues Hoch) bei 112.
    equity = [1.00, 1.10, 1.07, 1.04, 1.08, 1.12]
    result = compute_drawdown(equity)
    assert len(result.phases) == 1
    phase = result.phases[0]
    assert phase.trough == pytest.approx(1.04)
    assert phase.end_index == 5  # Index des neuen Allzeithochs (112)


def test_keine_drawdowns_teil2_abschnitt10():
    equity = [1.00, 1.01, 1.02, 1.05]
    result = compute_drawdown(equity)
    assert result.max_dd == 0.0
    assert result.avg_dd == 0.0
    assert result.phases == []


def test_avg_dd_und_trades_in_dd_mitteln_pro_phase_teil2_abschnitt9_12_13():
    """Synthetische Kurve mit drei klar getrennten Phasen. Prueft, dass
    Avg DD und Avg/Max Trades in DD ueber die PHASEN gemittelt werden
    (ein Tiefpunkt/eine Laenge pro Phase), nicht ueber jeden einzelnen
    Underwater-Punkt - siehe Teil 2, Abschnitte 9 und 12.
    """
    equity = [
        1.00,
        # Phase 1: 4 Trades unter Wasser, Tiefpunkt bei 0.95 (5 % DD)
        0.98, 0.96, 0.95, 0.97,
        1.01,  # neues Hoch -> Phase 1 endet
        # Phase 2: 10 Trades unter Wasser, Tiefpunkt bei 0.93 (~7.92 % DD)
        1.00, 0.99, 0.98, 0.97, 0.96, 0.95, 0.94, 0.93, 0.95, 0.97,
        1.02,  # neues Hoch -> Phase 2 endet
        # Phase 3: 6 Trades unter Wasser, Tiefpunkt bei 0.99 (~2.94 % DD)
        1.00, 0.995, 0.99, 0.995, 1.00, 1.005,
        1.03,  # neues Hoch -> Phase 3 endet
    ]
    result = compute_drawdown(equity)
    assert len(result.phases) == 3
    lengths = [p.trades_in_phase for p in result.phases]
    assert lengths == [4, 10, 6]
    assert result.avg_trades_in_dd == pytest.approx(20 / 3)
    assert result.max_trades_in_dd == 10


def test_ulcer_index_ist_positiv_und_null_ohne_drawdown():
    assert ulcer_index([0.0, 0.0, 0.0]) == 0.0
    assert ulcer_index([0.0, -0.05, -0.03, 0.0]) > 0.0
