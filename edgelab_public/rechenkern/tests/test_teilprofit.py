import pytest

from rechenkern.teilprofit import TeilprofitStufe, apply_teilprofit


FIB1 = TeilprofitStufe(r_level=1.5, prozent=50, haeufigkeit=1)
FIB2 = TeilprofitStufe(r_level=2.5, prozent=30, haeufigkeit=1)
KEINE = TeilprofitStufe(r_level=0.0, prozent=0, haeufigkeit=1)


def test_level_1_exit_bei_fib1():
    # Nur Fib1 erreicht (1,1): 100 % bei Fib1, Rest ebenfalls Fib1.
    result = apply_teilprofit([0.8], [(1, 1)], [1.0], FIB1, FIB2)
    assert result[0] == pytest.approx(1.5)


def test_2_1_gewinner_bekommt_keinen_fib2_anteil():
    # 2,1: Fib2 war nur gesetzt, erreicht wurde nur Fib1 -> Fib2 = 100 %
    # greift nicht; der Gewinner bleibt bei Fib1 (1,5R).
    fib1_aus = TeilprofitStufe(r_level=1.5, prozent=0, haeufigkeit=1)
    result = apply_teilprofit(
        [1.0], [(2, 1)], [1.0], fib1_aus, TeilprofitStufe(2.5, 100, 1)
    )
    assert result[0] == pytest.approx(1.5)


def test_3_1_be_wird_nur_bei_fib1_zum_gewinn():
    # 3,1: Fib3 gesetzt, aber nur Fib1 erreicht -> Fib2 = 100 % rettet
    # den BE nicht; erst Fib1 > 0 macht daraus einen Gewinn.
    ohne = apply_teilprofit([0.0], [(3, 1)], [1.0], KEINE, KEINE)
    fib2_100 = apply_teilprofit(
        [0.0], [(3, 1)], [1.0], KEINE, TeilprofitStufe(2.5, 100, 1)
    )
    fib1_100 = apply_teilprofit(
        [0.0], [(3, 1)], [1.0], TeilprofitStufe(1.5, 100, 1), KEINE
    )
    assert ohne[0] == pytest.approx(0.0)
    assert fib2_100[0] == pytest.approx(0.0)
    assert fib1_100[0] == pytest.approx(1.5)


def test_2_3_gewinner_wird_bei_fib2_100_gekuerzt():
    # 2,3 hat Fib3 erreicht -> Fib2 = 100 % schliesst bei 2,5R.
    result = apply_teilprofit(
        [2.0], [(2, 3)], [1.0], KEINE, TeilprofitStufe(2.5, 100, 1)
    )
    assert result[0] == pytest.approx(2.5)


def test_fib_verlierer_rest_ist_minus_1():
    # Der offene Rest eines Fib-Verlierers zaehlt -1R, nicht das echte R.
    # 50 % Fib1 bei 1,5R = 0,75; Rest 50 % * -1R = -0,5 -> 0,25.
    result = apply_teilprofit([-0.5], [(1, 3)], [1.0], FIB1, KEINE)
    assert result[0] == pytest.approx(0.25)


def test_level_2_haelfte_fib1_rest_fib2():
    # g=2: 50 % Fib1 + 30 % Fib2 + 20 % Rest auf Fib2 = 2,0R.
    result = apply_teilprofit([1.0], [(1, 2)], [1.0], FIB1, FIB2)
    assert result[0] == pytest.approx((50 * 1.5 + 50 * 2.5) / 100)


def test_level_3_alle_drei_stufen():
    result = apply_teilprofit([4.0], [(1, 3)], [1.0], FIB1, FIB2, fib3_r_level=4.0)
    assert result[0] == pytest.approx((50 * 1.5 + 30 * 2.5 + 20 * 4.0) / 100)


def test_fib1_0_und_50_gleiche_anzahl_fib3_nur_weniger_kapital():
    # Zwei g=3-Trades: bei 0 % geht 100 % auf Fib3, bei 50 % nur 50 %.
    fibs = [(1, 3), (1, 3)]
    r = [2.0, 2.0]
    ohne = apply_teilprofit(r, fibs, [1.0, 1.0], KEINE, KEINE, fib3_r_level=4.0)
    halb = apply_teilprofit(r, fibs, [1.0, 1.0], FIB1, KEINE, fib3_r_level=4.0)
    assert ohne == pytest.approx([4.0, 4.0])
    assert halb == pytest.approx([(50 * 1.5 + 50 * 4.0) / 100] * 2)


def test_fib1_100_keine_fib2_fib3_gewinner():
    result = apply_teilprofit(
        [4.0], [(1, 3)], [1.0], TeilprofitStufe(1.6, 100, 1), KEINE, fib3_r_level=4.0
    )
    assert result[0] == pytest.approx(1.6)


def test_be_bleibt_nur_bei_0_prozent_be():
    fibs = [(2, 1), (3, 1), (3, 2)]
    fib2_aus = TeilprofitStufe(r_level=2.5, prozent=0, haeufigkeit=1)
    ohne = apply_teilprofit([0.0, 0.0, 0.0], fibs, [1.0, 1.0, 1.0], KEINE, KEINE)
    halb = apply_teilprofit([0.0, 0.0, 0.0], fibs, [1.0, 1.0, 1.0], FIB1, fib2_aus)
    assert ohne == pytest.approx([0.0, 0.0, 0.0])
    # 50 % Fib1, Fib2 aus: 2,1/3,1/3,2 -> nur der Fib1-Anteil (0.75) zaehlt,
    # der Rest ist bei BE 0.
    assert halb[0] == pytest.approx(0.75)
    assert halb[1] == pytest.approx(0.75)
    assert halb[2] == pytest.approx(0.75)


def test_be_3_2_wird_bei_fib2_prozent_zum_gewinn():
    # Bei 0 % bleibt 3,2 BE; bei Fib2 > 0 wird daraus ein Gewinn.
    ohne = apply_teilprofit([0.0], [(3, 2)], [1.0], KEINE, KEINE)
    mit = apply_teilprofit([0.0], [(3, 2)], [1.0], KEINE, TeilprofitStufe(2.6, 100, 1))
    assert ohne[0] == pytest.approx(0.0)
    assert mit[0] == pytest.approx(2.6)


def test_verlierer_mit_fib_wird_erst_durch_teilprofit_zum_gewinn():
    # Bei 0 % bleibt der Verlust -1; mit Teilprofits wird er zum Gewinn.
    ohne = apply_teilprofit([-1.0], [(1, 3)], [1.0], KEINE, KEINE)
    mit = apply_teilprofit([-1.0], [(1, 3)], [1.0], FIB1, FIB2)
    assert ohne[0] == pytest.approx(-1.0)
    assert mit[0] == pytest.approx((50 * 1.5 + 30 * 2.5 + 20 * (-1.0)) / 100)


def test_verlust_ohne_fib_wird_minus_1():
    res = apply_teilprofit([-0.5, -1.0], [None, None], [0.5, 1.0], FIB1, FIB2)
    assert res == pytest.approx([-1.0, -1.0])


def test_be_ohne_fib_bleibt_0():
    res = apply_teilprofit([0.0], [None], [1.0], FIB1, FIB2)
    assert res == pytest.approx([0.0])


def test_gewinner_ohne_fib_bleibt_real():
    res = apply_teilprofit([2.0], [None], [1.0], FIB1, FIB2)
    assert res == pytest.approx([2.0])


def test_haeufigkeit_ueberspringt_fib1_anteil():
    fib1_jede_zweite = TeilprofitStufe(r_level=1.5, prozent=50, haeufigkeit=2)
    fib2_aus = TeilprofitStufe(r_level=2.5, prozent=0, haeufigkeit=1)
    res = apply_teilprofit(
        [2.0, 2.0], [(1, 2), (1, 2)], [1.0, 1.0], fib1_jede_zweite, fib2_aus
    )
    assert res[0] == pytest.approx(2.5)  # Fib1 uebersprungen -> Rest auf Fib2
    assert res[1] == pytest.approx(2.0)  # 50*1.5 + 50*2.5


def test_summe_ueber_100_prozent_wirft_fehler():
    zu_viel = TeilprofitStufe(r_level=1.5, prozent=80, haeufigkeit=1)
    with pytest.raises(ValueError):
        apply_teilprofit([1.0], [(1, 3)], [1.0], zu_viel, FIB2)


def test_laengen_muessen_uebereinstimmen():
    with pytest.raises(ValueError):
        apply_teilprofit([1.0, 2.0], [(1, 2)], [1.0, 1.0], FIB1, FIB2)
