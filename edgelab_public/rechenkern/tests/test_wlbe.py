"""W/L/BE-Format (siehe Chat): Datei ohne R-Werte, Spalte 3 = W/L/BE.

Fixture demo_wlbe.csv = synthetische Demo-Datei im W/L/BE-Format
(376 Trades: W=113, L=227, BE=36). Erwartungswerte sind unabhaengig von der
Implementierung aus der Rohdatei gezaehlt.
"""
import csv
import os

from rechenkern import ist_wlbe_datei, load_trades_wlbe, compute_kpi_robustheit_results, compute_dashboard_results
from rechenkern.kpi_ersetzung import ErsetzungsEinstellungen

HIER = os.path.dirname(os.path.abspath(__file__))
WLBE = os.path.join(HIER, "fixtures", "demo_wlbe.csv")
RFIX = os.path.join(HIER, "fixtures", "demo_trades.csv")


def _es(**kw):
    basis = dict(kpi_21_enabled=True, kpi_31_enabled=True, kpi_32_enabled=True,
                 gewichtung_21=1, gewichtung_2x=1, gewichtung_31=1, gewichtung_32=1,
                 gewichtung_33=1, anteil_31=0.5)
    basis.update(kw)
    return ErsetzungsEinstellungen(**basis)


def _roh():
    with open(WLBE, newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.reader(f) if r]


def test_format_wird_erkannt_und_r_datei_nicht():
    assert ist_wlbe_datei(WLBE) is True
    assert ist_wlbe_datei(RFIX) is False


def test_zaehlung_stimmt_mit_rohdatei_ueberein():
    roh = _roh()
    r, fibs, risks, _fb, _d = load_trades_wlbe(WLBE)
    assert len(r) == len(roh) == 376
    assert sum(1 for x in r if x > 0) == sum(1 for z in roh if z[2] == "W") == 113
    assert sum(1 for x in r if x < 0) == sum(1 for z in roh if z[2] == "L") == 227
    assert sum(1 for x in r if x == 0) == sum(1 for z in roh if z[2] == "BE") == 36
    assert set(risks) == {1.0}


def test_winrate_ohne_be():
    k = compute_kpi_robustheit_results(WLBE, "Fest", 1.0, _es())
    b = k["basis"]
    assert (b["n"], b["winners"], b["losers"], b["be"]) == (376, 113, 227, 36)
    assert abs(b["winrate"] - 113 / (113 + 227)) < 1e-12   # BE zaehlt nicht mit
    assert k["ohne_r"] is True


def test_pools_und_100_prozent_in_der_demo_datei():
    # 2->1 = Gewinner (2,2)+(2,3) = 13+42; 3->x = Gewinner (3,3) = 26, 50 % Anteil -> 13/13
    k = compute_kpi_robustheit_results(WLBE, "Fest", 1.0, _es())
    assert k["pools"]["pools"] == {"2_auf_1": 55, "3_auf_1": 13, "3_auf_2": 13}
    z100 = k["kpi_tabelle"][-1]
    assert z100["veraenderung"] == 100
    assert (z100["2_auf_1"], z100["3_auf_1"], z100["3_auf_2"]) == (55, 13, 13)
    assert (z100["winners"], z100["losers"], z100["be"]) == (113 - 81, 227, 36 + 81)  # 32 / 227 / 117
    assert abs(z100["winrate"] - 32 / (32 + 227)) < 1e-12
    # 0 % = Basis, Gewinnerzahl sinkt monoton, Verlierer immer 227
    assert k["basis"]["winners"] == 113
    w = [z["winners"] for z in k["kpi_tabelle"]]
    assert all(a >= b for a, b in zip(w, w[1:]))
    assert all(z["losers"] == 227 for z in k["kpi_tabelle"])


def test_ersetzte_gewinner_stammen_nur_aus_den_pools():
    # Die 32 verbleibenden Gewinner bei 100 %: (1,1)+(1,2)+(1,3)+(2,1)-Gewinner+ohne Fib
    k = compute_kpi_robustheit_results(WLBE, "Fest", 1.0, _es())
    roh = _roh()
    uebrig = 0
    for z in roh:
        if z[2] != "W":
            continue
        fib = z[5].strip()
        if fib not in ("2,2", "2,3", "3,3"):
            uebrig += 1
    assert uebrig == 32 == k["kpi_tabelle"][-1]["winners"]


def test_andere_tabs_lehnen_wlbe_datei_mit_klarer_meldung_ab():
    try:
        compute_dashboard_results(WLBE, "Fest", risk_percent=1.0, verlustniveau_percent=10.0)
    except ValueError as e:
        assert "W/L/BE" in str(e)
        return
    raise AssertionError("W/L/BE-Datei haette im Dashboard abgelehnt werden muessen")
