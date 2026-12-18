"""
Handvalidierung von R_effektiv (Spezifikation Abschnitt D1).

Wichtig (siehe Chat): dass Code und Tests zueinander passen, beweist
noch nicht, dass die DEFINITION selbst richtig ist. Deshalb sind die
vier zentralen Faelle hier bewusst gegen das bereits fruehere,
unabhaengig festgelegte Basisbeispiel aus Teil 1 zurueckgerechnet
("Risiko = 1 %, Trade = +2R -> Ergebnis auf das Konto = +2 %";
"-1R und 1 % Risiko -> -1 %"), nicht nur gegen sich selbst konsistent.
"""
import pytest

from rechenkern import (
    RiskMode,
    build_effective_r_values,
    build_equity_curve,
    effective_r,
    risk_percent_to_fraction,
)


def _kontoveraenderung_prozent(r_roh: float, trade_risiko_anteil: float, globales_risiko_prozent: float) -> float:
    """Baut exakt die im Chat festgelegte Zwei-Schritt-Pipeline nach:
    Schritt 1 (effective_r) -> Schritt 2 (Equity-Schritt via build_equity_curve).
    """
    r_eff = effective_r(r_roh, trade_risiko_anteil)
    risk = risk_percent_to_fraction(globales_risiko_prozent)
    equity = build_equity_curve([r_eff], risk, RiskMode.DYNAMISCH)
    return (equity[1] - equity[0]) * 100  # Prozentpunkte


def test_fall_a_normales_risiko_reproduziert_teil1_basisbeispiel():
    # Teil 1: "Risiko = 1 %, Trade = +2R -> Ergebnis auf das Konto = +2 %"
    assert _kontoveraenderung_prozent(r_roh=2, trade_risiko_anteil=1.0, globales_risiko_prozent=1.0) == pytest.approx(2.0)


def test_fall_b_halbes_risiko_gewinn_ist_genau_die_haelfte_von_fall_a():
    # Gleicher Trade (2R), aber nur halbe Positionsgroesse -> halber Konto-Effekt.
    assert _kontoveraenderung_prozent(r_roh=2, trade_risiko_anteil=0.5, globales_risiko_prozent=1.0) == pytest.approx(1.0)


def test_fall_c_halbes_risiko_verlust_ist_genau_die_haelfte_des_teil1_stopp_beispiels():
    # Teil 1: "-1R und 1 % Risiko -> -1 %". Bei halber Positionsgroesse: -0.5 %.
    assert _kontoveraenderung_prozent(r_roh=-1, trade_risiko_anteil=0.5, globales_risiko_prozent=1.0) == pytest.approx(-0.5)


def test_fall_d_doppeltes_risiko_normaler_gewinn_wirkt_wie_ein_2r_trade():
    # 1R-Ergebnis bei doppelter Positionsgroesse == normales 2R-Ergebnis (Fall A).
    assert _kontoveraenderung_prozent(r_roh=1, trade_risiko_anteil=2.0, globales_risiko_prozent=1.0) == pytest.approx(2.0)


def test_rueckwaertskompatibilitaet_wenn_alle_risiken_1_sind():
    # Ist jeder Trade-Risiko-Anteil 1.0, muss sich R_effektiv wie R_roh verhalten -
    # die Erweiterung darf die urspruengliche einfache Formel nicht veraendern.
    r_roh = [2, -1, 0, 3, -2]
    r_eff = build_effective_r_values(r_roh, [1.0] * len(r_roh))
    assert r_eff == pytest.approx(r_roh)


def test_effective_r_fehlendes_risiko_wirft_fehler():
    with pytest.raises(ValueError):
        effective_r(2.0, None)


def test_effective_r_negatives_risiko_wirft_fehler():
    with pytest.raises(ValueError):
        effective_r(2.0, -0.5)


def test_build_effective_r_values_ist_index_parallel():
    result = build_effective_r_values([2.0, -1.0, 0.0], [0.5, 1.0, 1.0])
    assert result == pytest.approx([1.0, -1.0, 0.0])


def test_build_effective_r_values_laengen_muessen_passen():
    with pytest.raises(ValueError):
        build_effective_r_values([1.0, 2.0], [1.0])
