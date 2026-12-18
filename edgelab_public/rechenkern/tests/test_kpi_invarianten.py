"""Test-Invarianten fuer die KPI-Ersetzung (siehe Chat).

Jede Invariante wird auf vielen zufaelligen, aber reproduzierbaren
(feste Seeds) Datensaetzen geprueft - nicht nur auf einem Beispiel:

  1. 0 %   = exakt unveraenderte Basis
  2. 100 % = alle aktivierten ersetzbaren Gewinner ersetzt (je Pool)
  3. Gewinnerzahl sinkt EXAKT um die Zahl der tatsaechlich ersetzten Gewinner
  4. Verluste (und BE) veraendern sich durch die Ersetzung nicht
  5. Kein Trade wird doppelt ersetzt
  + Tabellenzeile == compute_core_kpis() derselben Liste (gleiche Funktion
    wie das Dashboard), Avg-Win-Umrechnung R * Risiko * 100.

Reine assert-Tests (kein pytest-Feature noetig).
"""
import os
import random

from rechenkern.core_kpis import compute_core_kpis, r_to_account_pct
from rechenkern.kpi_ersetzung import (
    POOL_2_AUF_1,
    POOL_3_QUELLE,
    ErsetzungsEinstellungen,
    basis_zeile,
    berechne_ersetzungen,
    markiere_ersetzte_trades,
    pool_uebersicht,
    robustheitstabelle,
)
from rechenkern.types import RiskMode

FIB_MOEGLICH = [(g, w) for g in (1, 2, 3) for w in (1, 2, 3)] + [None]
RISK = 0.01
MODE = RiskMode.FEST


def _einstellungen(**kw):
    basis = dict(
        kpi_21_enabled=True, kpi_31_enabled=True, kpi_32_enabled=True,
        gewichtung_21=1.0, gewichtung_2x=1.0, gewichtung_31=1.0,
        gewichtung_32=1.0, gewichtung_33=1.0, anteil_31=0.5,
    )
    basis.update(kw)
    return ErsetzungsEinstellungen(**basis)


def _zufall(seed, n=None):
    rng = random.Random(seed)
    n = n or rng.randint(20, 120)
    r_liste, fibs = [], []
    for _ in range(n):
        art = rng.random()
        if art < 0.45:
            r = round(rng.uniform(0.3, 4.0), 2)      # Gewinner
        elif art < 0.85:
            r = -round(rng.uniform(0.3, 1.0), 2)     # Verlierer
        else:
            r = 0.0                                  # BE
        r_liste.append(r)
        fibs.append(rng.choice(FIB_MOEGLICH))        # auch Verlierer/BE mit Fib-Wert
    return r_liste, fibs


SEEDS = list(range(1, 41))
SETTINGS_VARIANTEN = [
    _einstellungen(),
    _einstellungen(kpi_21_enabled=False),
    _einstellungen(kpi_31_enabled=False),
    _einstellungen(kpi_32_enabled=False),
    _einstellungen(anteil_31=0.3),
    _einstellungen(anteil_31=1.0),
    _einstellungen(kpi_21_enabled=False, kpi_31_enabled=False, kpi_32_enabled=False),
    _einstellungen(gewichtung_21=7.0, gewichtung_2x=0.1, gewichtung_33=9.0),  # relatives Tempo, 100 % bleibt alles
]


def _pool_erwartet(r_liste, fibs, es):
    """Erwartete Pool-Groessen - unabhaengig von der Implementierung neu gezaehlt."""
    p21 = sum(1 for r, f in zip(r_liste, fibs) if r > 0 and f in POOL_2_AUF_1)
    c33 = sum(1 for r, f in zip(r_liste, fibs) if r > 0 and f in POOL_3_QUELLE)
    p31 = round(c33 * max(0.0, min(1.0, es.anteil_31)))
    p32 = c33 - p31
    return {
        "2_auf_1": p21 if es.kpi_21_enabled else 0,
        "3_auf_1": p31 if es.kpi_31_enabled else 0,
        "3_auf_2": p32 if es.kpi_32_enabled else 0,
    }


def test_invariante_0_prozent_ist_exakt_die_basis():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        for es in SETTINGS_VARIANTEN:
            ers = berechne_ersetzungen(r, fibs, 0, es)
            assert ers == {"2_auf_1": 0, "3_auf_1": 0, "3_auf_2": 0}
            assert markiere_ersetzte_trades(r, fibs, ers) == r  # exakt gleich, Reihenfolge inklusive


def test_invariante_100_prozent_ersetzt_alle_aktiven_pools_vollstaendig():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        for es in SETTINGS_VARIANTEN:
            ers = berechne_ersetzungen(r, fibs, 100, es)
            erwartet = _pool_erwartet(r, fibs, es)
            assert ers == erwartet, (seed, ers, erwartet)
            neu = markiere_ersetzte_trades(r, fibs, ers)
            # Jeder Gewinner eines AKTIVEN Pools ist jetzt 0.0 - vollstaendig.
            geaendert = sum(1 for a, b in zip(r, neu) if a != b)
            assert geaendert == sum(erwartet.values()), (seed, geaendert, erwartet)


def test_invariante_gewinnerzahl_sinkt_exakt_um_ersetzte_gewinner():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        es = _einstellungen()
        for veraenderung in range(0, 101, 5):
            ers = berechne_ersetzungen(r, fibs, veraenderung, es)
            neu = markiere_ersetzte_trades(r, fibs, ers)
            w_vorher = sum(1 for x in r if x > 0)
            w_nachher = sum(1 for x in neu if x > 0)
            assert w_vorher - w_nachher == sum(ers.values()), (seed, veraenderung)
            # BE steigt um genau dieselbe Zahl
            be_vorher = sum(1 for x in r if x == 0)
            be_nachher = sum(1 for x in neu if x == 0)
            assert be_nachher - be_vorher == sum(ers.values())


def test_invariante_verluste_und_be_bleiben_unveraendert():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        neu = markiere_ersetzte_trades(r, fibs, berechne_ersetzungen(r, fibs, 100, _einstellungen()))
        for a, b in zip(r, neu):
            if a <= 0:
                assert a == b  # Verlierer und BE: Wert exakt gleich
            else:
                assert b == 0.0 or b == a  # Gewinner: entweder ersetzt (0R) oder unveraendert


def test_invariante_kein_trade_doppelt_ersetzt_und_ersetzungen_je_pfad_disjunkt():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        es = _einstellungen()
        for veraenderung in (25, 50, 75, 100):
            ers = berechne_ersetzungen(r, fibs, veraenderung, es)
            neu = markiere_ersetzte_trades(r, fibs, ers)
            positionen = [i for i, (a, b) in enumerate(zip(r, neu)) if a != b]
            assert len(positionen) == len(set(positionen))
            # Anzahl geaenderter Positionen == Summe der Ersetzungen -> nichts doppelt gezaehlt
            assert len(positionen) == sum(ers.values())


def test_ersetzungen_wachsen_monoton_mit_veraenderung_und_pool_ist_obergrenze():
    for seed in SEEDS:
        r, fibs = _zufall(seed)
        for es in SETTINGS_VARIANTEN:   # inkl. extremer Gewichtungen
            grenze = _pool_erwartet(r, fibs, es)
            vorher = {"2_auf_1": 0, "3_auf_1": 0, "3_auf_2": 0}
            for veraenderung in range(0, 101, 5):
                ers = berechne_ersetzungen(r, fibs, veraenderung, es)
                for pfad in ers:
                    assert ers[pfad] >= vorher[pfad]
                    assert ers[pfad] <= grenze[pfad]   # CSV-Bestand = harte Obergrenze
                vorher = ers


def test_tabellenzeile_ist_compute_core_kpis_derselben_liste():
    for seed in SEEDS[:15]:
        r, fibs = _zufall(seed)
        es = _einstellungen()
        zeilen = robustheitstabelle(r, fibs, RISK, MODE, es, schritt=5)
        for z in zeilen:
            ers = berechne_ersetzungen(r, fibs, z["veraenderung"], es)
            neu = markiere_ersetzte_trades(r, fibs, ers)
            k = compute_core_kpis(neu, RISK, MODE)
            assert z["winrate"] == k["winrate"]
            assert z["ev"] == k["ev_r"]
            assert z["drawdown"] == k["max_dd"]
            assert z["avg_drawdown"] == k["avg_dd"]
            assert z["sharpe"] == k["sharpe"]
            assert z["avg_win_r"] == k["avg_win_r"]
            assert z["avg_loss_r"] == k["avg_loss_r"]
            assert (z["winners"], z["losers"], z["be"], z["n"]) == (k["winners"], k["losers"], k["be"], k["n"])


def test_basiszeile_ist_dashboard_basis():
    for seed in SEEDS[:15]:
        r, fibs = _zufall(seed)
        b = basis_zeile(r, RISK, MODE)
        k = compute_core_kpis(r, RISK, MODE)
        assert b["veraenderung"] == 0
        assert (b["2_auf_1"], b["3_auf_1"], b["3_auf_2"]) == (0, 0, 0)
        assert b["winrate"] == k["winrate"] and b["avg_win_r"] == k["avg_win_r"]
        assert b["winners"] == sum(1 for x in r if x > 0)


def test_winrate_ohne_be_und_w_l_be_zaehlung():
    r = [2.0, 1.0, -1.0, 0.0, 0.0, 3.0]  # W=3, L=1, BE=2 -> WR = 3/(3+1)
    k = compute_core_kpis(r, RISK, MODE)
    assert (k["n"], k["winners"], k["losers"], k["be"]) == (6, 3, 1, 2)
    assert k["winrate"] == 0.75


def test_avg_win_und_loss_anzeige_ist_r_mal_risiko_mal_100_ohne_doppelte_umrechnung():
    # 1,899 R bei 1 % Risiko -> 1,899 % (NICHT 189,9 %)
    assert abs(r_to_account_pct(1.899, 0.01) - 1.899) < 1e-12
    # 2 R bei 0,5 % Risiko -> 1 %
    assert abs(r_to_account_pct(2.0, 0.005) - 1.0) < 1e-12
    assert r_to_account_pct(None, 0.01) is None
    r = [2.0, 1.0, -0.5, -1.5]
    k = compute_core_kpis(r, 0.01, MODE)
    assert k["avg_win_r"] == 1.5 and k["avg_loss_r"] == 1.0
    assert abs(r_to_account_pct(k["avg_win_r"], 0.01) - 1.5) < 1e-12
    assert abs(r_to_account_pct(k["avg_loss_r"], 0.01) - 1.0) < 1e-12


def test_pool_uebersicht_stimmt_mit_zaehlung_ueberein():
    for seed in SEEDS[:20]:
        r, fibs = _zufall(seed)
        es = _einstellungen()
        pu = pool_uebersicht(r, fibs, es)
        ers = berechne_ersetzungen(r, fibs, 100, es)
        assert pu["pools"] == ers
        assert pu["gewinner_ersetzbar_aktiv"] == sum(ers.values())
        assert pu["gewinner_gesamt"] == sum(1 for x in r if x > 0)
        # Raster + sonstige decken alle Trades ab
        gesamt = sum(b["n"] for b in pu["raster"]) + pu["sonstige"]["n"]
        assert gesamt == len(r)


def test_ebene1_gewinn_r_muss_positiv_sein():
    from rechenkern.kpi_ersetzung import GewinnRNormalisierung
    for schlecht in (0.0, -1.0):
        try:
            GewinnRNormalisierung(fib1_r=schlecht)
        except ValueError:
            continue
        raise AssertionError("Gewinn-R <= 0 haette abgelehnt werden muessen")
    GewinnRNormalisierung(fib1_r=2.05, fib2_r=2.85, fib3_r=3.70)  # ok
    GewinnRNormalisierung()  # alles None = unveraendert, ok


def test_gruppenbilanz_geht_exakt_auf():
    for seed in SEEDS[:20]:
        r, fibs = _zufall(seed)
        for es in SETTINGS_VARIANTEN:
            pu = pool_uebersicht(r, fibs, es)
            ers = berechne_ersetzungen(r, fibs, 100, es)
            for g in pu["gruppen"]:
                # jeder Gewinner einer Gruppe ist entweder ersetzt, ausserhalb der Pools
                # oder wegen deaktiviertem Pfad/Anteil nicht ersetzt - nichts geht verloren
                assert g["ersetzt_100"] + g["ausserhalb_pool"] + g["pfad_aus"] == g["winners"]
                assert g["pfad_aus"] >= 0 and g["ausserhalb_pool"] >= 0
            assert sum(g["ersetzt_100"] for g in pu["gruppen"]) == sum(ers.values())
            assert pu["gruppen"][0]["ersetzt_100"] == 0  # gesetzt=1 hat keinen Pfad
