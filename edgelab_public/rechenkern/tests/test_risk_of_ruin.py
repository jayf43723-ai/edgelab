import random

from rechenkern import RiskMode, risk_of_ruin, risk_percent_to_fraction


def test_ror_ist_null_wenn_nur_gewinne_moeglich():
    # winrate=1.0 -> es gibt nie einen Verlust-Zug -> Equity kann nie fallen
    ror = risk_of_ruin(
        winrate=1.0,
        avg_win=2.0,
        avg_loss=1.0,
        risk=risk_percent_to_fraction(1.0),
        mode=RiskMode.DYNAMISCH,
        verlustniveau=risk_percent_to_fraction(10.0),
        num_trades=50,
        simulations=200,
        rng=random.Random(1),
    )
    assert ror == 0.0


def test_ror_reagiert_auf_globales_risiko_teil2_abschnitt19():
    # Gleiche Trade-Statistik, hoeheres globales Risiko -> RoR darf nicht gleich bleiben.
    kwargs = dict(
        winrate=0.4,
        avg_win=2.0,
        avg_loss=1.0,
        mode=RiskMode.DYNAMISCH,
        verlustniveau=risk_percent_to_fraction(10.0),
        num_trades=100,
        simulations=500,
    )
    ror_niedrig = risk_of_ruin(risk=risk_percent_to_fraction(0.5), rng=random.Random(7), **kwargs)
    ror_hoch = risk_of_ruin(risk=risk_percent_to_fraction(5.0), rng=random.Random(7), **kwargs)
    assert ror_hoch > ror_niedrig


def test_ror_lehnt_mehr_als_1000_simulationen_ab():
    try:
        risk_of_ruin(
            winrate=0.5, avg_win=2.0, avg_loss=1.0,
            risk=risk_percent_to_fraction(1.0), mode=RiskMode.FEST,
            verlustniveau=risk_percent_to_fraction(10.0),
            num_trades=10, simulations=1001,
        )
        assert False, "haette ValueError werfen muessen"
    except ValueError:
        pass


def test_ror_lehnt_ungueltige_winrate_ab():
    try:
        risk_of_ruin(
            winrate=1.5, avg_win=2.0, avg_loss=1.0,
            risk=risk_percent_to_fraction(1.0), mode=RiskMode.FEST,
            verlustniveau=risk_percent_to_fraction(10.0),
            num_trades=10, simulations=10,
        )
        assert False, "haette ValueError werfen muessen"
    except ValueError:
        pass


def test_ror_erlaubt_genau_1000_simulationen():
    ror = risk_of_ruin(
        winrate=0.5, avg_win=1.0, avg_loss=1.0,
        risk=risk_percent_to_fraction(1.0), mode=RiskMode.DYNAMISCH,
        verlustniveau=risk_percent_to_fraction(50.0),
        num_trades=20, simulations=1000, rng=random.Random(3),
    )
    assert 0.0 <= ror <= 1.0
