import pytest

from rechenkern.kpi_ersetzung import (
    ErsetzungsEinstellungen,
    berechne_ersetzungen,
    markiere_ersetzte_trades,
    robustheitstabelle,
)
from rechenkern import RiskMode, risk_percent_to_fraction


def _einstellungen(**overrides):
    basis = dict(
        kpi_21_enabled=True, kpi_31_enabled=True, kpi_32_enabled=True,
        gewichtung_21=1.0, gewichtung_2x=1.0,
        gewichtung_31=1.0, gewichtung_32=1.0, gewichtung_33=1.0,
        anteil_31=0.5,
    )
    basis.update(overrides)
    return ErsetzungsEinstellungen(**basis)


def test_31_32_aufteilung_chat_beispiel():
    # Chat-Beispiel: 24x (3,3), 50% Anteil -> 12 fuer 3->1, 12 fuer 3->2.
    fibs = [(3, 3)] * 24
    r_effektiv = [1.0] * 24
    result = berechne_ersetzungen(r_effektiv, fibs, veraenderung_prozent=100, einstellungen=_einstellungen())
    assert result["3_auf_1"] == 12
    assert result["3_auf_2"] == 12


def test_gleiche_gewichtung_aendert_nichts_egal_wie_hoch():
    # Gewichtung = RELATIVES Tempo zwischen aktiven Pfaden. Ein einziger aktiver
    # Pfad (oder lauter gleiche Gewichtungen) laeuft immer linear: 50 % -> 50 % des Pools.
    fibs = [(2, 2)] * 10
    r_effektiv = [1.0] * 10
    eins = berechne_ersetzungen(r_effektiv, fibs, 50, _einstellungen(gewichtung_21=1.0))
    zwei = berechne_ersetzungen(r_effektiv, fibs, 50, _einstellungen(gewichtung_21=2.0))
    assert eins["2_auf_1"] == zwei["2_auf_1"] == 5


def test_gewichtung_ist_relatives_tempo_zwischen_aktiven_pfaden():
    # 2->1-Pool: 10 Gewinner (2,2); 3->1-Pool: alle 20 (3,3)-Gewinner (anteil_31=1.0).
    fibs = [(2, 2)] * 10 + [(3, 3)] * 20
    r_effektiv = [1.0] * 30
    es = _einstellungen(kpi_32_enabled=False, anteil_31=1.0, gewichtung_21=2.0)
    r25 = berechne_ersetzungen(r_effektiv, fibs, 25, es)
    assert (r25["2_auf_1"], r25["3_auf_1"], r25["3_auf_2"]) == (5, 5, 0)   # 2->1: 0,25*2=50 %, 3->1: 25 %
    r50 = berechne_ersetzungen(r_effektiv, fibs, 50, es)
    assert (r50["2_auf_1"], r50["3_auf_1"]) == (10, 10)                    # 2->1 schon bei Pool-Obergrenze
    r100 = berechne_ersetzungen(r_effektiv, fibs, 100, es)
    assert (r100["2_auf_1"], r100["3_auf_1"]) == (10, 20)                  # beide Pools komplett, nie mehr


def test_gewichtung_vergroessert_nie_den_pool_und_100_prozent_ersetzt_alles():
    fibs = [(2, 2)] * 7 + [(3, 3)] * 9
    r_effektiv = [1.0] * 16
    for w21, w31 in ((1e6, 1e-6), (1e-6, 1e6), (3.0, 0.5)):
        es = _einstellungen(gewichtung_21=w21, gewichtung_31=w31)
        for x in range(0, 101, 5):
            ers = berechne_ersetzungen(r_effektiv, fibs, x, es)
            assert 0 <= ers["2_auf_1"] <= 7 and 0 <= ers["3_auf_1"] + ers["3_auf_2"] <= 9
        assert berechne_ersetzungen(r_effektiv, fibs, 0, es) == {"2_auf_1": 0, "3_auf_1": 0, "3_auf_2": 0}
        r100 = berechne_ersetzungen(r_effektiv, fibs, 100, es)
        assert (r100["2_auf_1"], r100["3_auf_1"] + r100["3_auf_2"]) == (7, 9)


def test_ungueltige_gewichtung_wird_abgelehnt_aber_nur_bei_aktivem_pfad():
    fibs = [(2, 2)] * 4
    r_effektiv = [1.0] * 4
    for schlecht in (0.0, -1.0, float("nan")):
        try:
            berechne_ersetzungen(r_effektiv, fibs, 50, _einstellungen(gewichtung_21=schlecht))
        except ValueError:
            continue
        raise AssertionError("Gewichtung <= 0 haette abgelehnt werden muessen")
    # deaktivierter Pfad: ungueltiger Wert egal
    berechne_ersetzungen(r_effektiv, fibs, 50, _einstellungen(kpi_21_enabled=False, gewichtung_21=0.0))


def test_pool_groesse_ist_immer_die_harte_obergrenze():
    # Auch bei Veraenderung=100% und hoher Gewichtung darf nie mehr ersetzt
    # werden, als tatsaechlich Gewinner mit diesem Fib-Wert vorhanden sind.
    fibs = [(2, 2)] * 6
    r_effektiv = [1.0] * 6
    result = berechne_ersetzungen(r_effektiv, fibs, 100, _einstellungen(gewichtung_21=50.0))
    assert result["2_auf_1"] == 6


def test_deaktivierter_schalter_ersetzt_nichts():
    fibs = [(2, 2)] * 10 + [(3, 3)] * 10
    r_effektiv = [1.0] * 20
    result = berechne_ersetzungen(
        r_effektiv, fibs, 100, _einstellungen(kpi_21_enabled=False, kpi_31_enabled=False, kpi_32_enabled=False)
    )
    assert result == {"2_auf_1": 0, "3_auf_1": 0, "3_auf_2": 0}


def test_2_auf_1_pool_ist_summe_aus_2_2_und_2_3():
    fibs = [(2, 2)] * 3 + [(2, 3)] * 4 + [(2, 1)] * 5
    r_effektiv = [1.0] * 12
    result = berechne_ersetzungen(r_effektiv, fibs, 100, _einstellungen())
    assert result["2_auf_1"] == 7  # 3 + 4; die (2,1)-Trades zaehlen nicht mit


def test_verlierer_zaehlen_nicht_in_die_pool_groesse():
    # Regressionstest fuer den Bug (siehe Chat): ein Verlierer mit Fib-Wert
    # kann nie markiert werden (markiere_ersetzte_trades ueberspringt r<=0),
    # darf also auch die Pool-Groesse/Gewichtung nicht beeinflussen.
    fibs = [(2, 2), (2, 2), (2, 3)]
    r_effektiv = [-1.0, 1.0, 1.0]  # einer der beiden (2,2)-Trades ist Verlierer
    result = berechne_ersetzungen(r_effektiv, fibs, 100, _einstellungen())
    assert result["2_auf_1"] == 2  # nur die 2 Gewinner, nicht 3


def test_2_3_trades_gehoeren_zum_2_auf_1_pool_und_2_1_nicht():
    # Entscheidung des Nutzers (siehe Chat): 2->1 ersetzt alle Gewinner, die bis
    # Fib 2 oder weiter gelaufen sind = (2,2) und (2,3). (2,1) lief nur bis Fib 1.
    fibs = [(2, 1), (2, 3), (2, 2), (2, 1)]
    r_effektiv = [1.0, 1.0, 1.0, 1.0]
    ersetzungen = {"2_auf_1": 2, "3_auf_1": 0, "3_auf_2": 0}
    result = markiere_ersetzte_trades(r_effektiv, fibs, ersetzungen)
    assert result == [1.0, 0.0, 0.0, 1.0]  # (2,3) und (2,2) ersetzt, beide (2,1) unveraendert


def test_markierung_ersetzt_nie_verlierer_oder_be():
    fibs = [(2, 2), (2, 2)]
    r_effektiv = [-1.0, 0.0]  # Verlierer und BE, kein Gewinner
    ersetzungen = {"2_auf_1": 5, "3_auf_1": 0, "3_auf_2": 0}
    result = markiere_ersetzte_trades(r_effektiv, fibs, ersetzungen)
    assert result == [-1.0, 0.0]


def test_kein_trade_wird_doppelt_ersetzt_zwischen_31_und_32():
    fibs = [(3, 3)] * 3
    r_effektiv = [2.0, 2.0, 2.0]
    ersetzungen = {"2_auf_1": 0, "3_auf_1": 2, "3_auf_2": 2}  # zusammen mehr als vorhanden
    result = markiere_ersetzte_trades(r_effektiv, fibs, ersetzungen)
    # Nur 3 Trades vorhanden - alle werden ersetzt, aber keiner doppelt
    # (kann man hier nicht direkt sehen, aber die Funktion darf nicht crashen
    # und darf nicht mehr als 3 Nullen erzeugen).
    assert result.count(0.0) == 3


def test_robustheitstabelle_hat_20_zeilen_bei_schritt_5():
    fibs = [(1, 2)] * 10 + [(2, 2)] * 5 + [(3, 3)] * 10 + [(1, 1)] * 20
    r_effektiv = [2.0] * 25 + [-1.0] * 20
    tabelle = robustheitstabelle(
        r_effektiv, fibs, risk_percent_to_fraction(1.0), RiskMode.DYNAMISCH, _einstellungen(), schritt=5
    )
    assert len(tabelle) == 20
    assert tabelle[0]["veraenderung"] == 5
    assert tabelle[-1]["veraenderung"] == 100


def test_robustheitstabelle_bei_100_prozent_ersetzt_alle_eligiblen_pools():
    fibs = [(2, 2)] * 4 + [(3, 3)] * 6 + [(1, 1)] * 10
    r_effektiv = [2.0] * 20
    tabelle = robustheitstabelle(
        r_effektiv, fibs, risk_percent_to_fraction(1.0), RiskMode.DYNAMISCH, _einstellungen(), schritt=100
    )
    letzte_zeile = tabelle[-1]
    assert letzte_zeile["2_auf_1"] == 4
    assert letzte_zeile["3_auf_1"] + letzte_zeile["3_auf_2"] == 6
