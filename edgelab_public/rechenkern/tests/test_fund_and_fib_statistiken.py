import os
from datetime import datetime

import pytest

from rechenkern import (
    FUND_CATEGORIES,
    FUND_GROUPS,
    classify_fund_bias_raw,
    classify_fund_category,
    compute_fib_statistiken_results,
    compute_fund_statistiken_results,
    parse_fund_bias,
    years_span,
)

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "demo_trades.csv"
)


# --- fund_bias.py: 1:1-Uebernahme aus dem Altcode, Stichproben-Tests ---

def test_parse_fund_bias_beispiel_aus_altcode_docstring():
    assert parse_fund_bias("se ne bu + cot bu") == ("ne bu", "bu")
    assert parse_fund_bias("se ne + cot ne") == ("ne", "ne")
    assert parse_fund_bias("se bu + cot ne") == ("bu", "ne")


def test_parse_fund_bias_leer_oder_ohne_plus():
    assert parse_fund_bias("") == ("", "")
    assert parse_fund_bias("irgendwas ohne trenner") == ("", "")


def test_classify_fund_category_weiss_als_fallback():
    # Eine Kombination, die zu keiner der 11 Regeln passt.
    assert classify_fund_category("", "") == "Weiß"


def test_classify_fund_bias_raw_end_to_end():
    kategorie = classify_fund_bias_raw("se ne bu + cot bu")
    assert isinstance(kategorie, str)
    assert kategorie != ""


# --- Fib-Statistiken-Adapter (Format: exakt wie update_fib_side() erwartet) ---

def test_fib_statistiken_ohne_filter_exakt_wie_screenshot():
    result = compute_fib_statistiken_results(FIXTURE_PATH, risk_filter=None)
    assert result["winner"] == 98
    assert result["loser"] == 122
    assert result["be"] == 17
    assert result["fib_stats"]["gesetzt"]["FIB 1"]["anzahl"] == 54
    assert result["fib_stats"]["gesetzt"]["FIB 2"]["anzahl"] == 24
    assert result["fib_stats"]["gesetzt"]["FIB 3"]["anzahl"] == 25
    assert result["kombinationen"]["1,1"]["anzahl"] == 24
    assert result["kombinationen"]["3,3"]["anzahl"] == 20


def test_fib_statistiken_prozente_nutzen_gesamtsumme_als_nenner():
    # Bestaetigter Altcode-Fund: "quote"/"prozent" bei Haeufigkeiten/Gesetzt/
    # Gelaufen nutzen ALLE fib-gueltigen Trades als Nenner (103), nicht Wins (98).
    result = compute_fib_statistiken_results(FIXTURE_PATH)
    # 24 von 103 fib-gueltigen Trades -> 23.3 %
    assert round(result["kombinationen"]["1,1"]["quote"], 1) == 23.3
    assert round(result["fib_stats"]["gesetzt"]["FIB 1"]["prozent"], 1) == pytest.approx(
        54 / 103 * 100, abs=0.05
    )


def test_fib_statistiken_weiterlauf_nutzt_gruppenspezifischen_nenner():
    # Anders als oben: "weiterlauf" nutzt die Fib-1/Fib-2-Gruppengroesse
    # als Nenner (Teil 4, Nenner-Regel), NICHT die Gesamtsumme.
    result = compute_fib_statistiken_results(FIXTURE_PATH)
    assert result["weiterlauf"]["1_auf_2"]["anzahl"] == 6
    assert round(result["weiterlauf"]["1_auf_2"]["prozent"], 2) == round(6 / 54 * 100, 2)
    assert result["weiterlauf"]["2_auf_3"]["anzahl"] == 17
    assert round(result["weiterlauf"]["2_auf_3"]["prozent"], 2) == round(17 / 24 * 100, 2)


def test_fib_statistiken_gelaufen_summe_stimmt_mit_haeufigkeiten_summe_ueberein():
    # "Gelaufen" und "Haeufigkeiten" zaehlen beide ALLE Trades mit
    # gueltigem Fib-Wert - ihre Summen muessen exakt uebereinstimmen.
    # (Empirischer Fund: das ist NICHT dieselbe Menge wie "Wins" - siehe
    # fib_stats.py Moduldoc.)
    result = compute_fib_statistiken_results(FIXTURE_PATH)
    summe_gelaufen = sum(v["anzahl"] for v in result["fib_stats"]["gelaufen"].values())
    summe_haeufigkeiten = sum(v["anzahl"] for v in result["kombinationen"].values())
    assert summe_gelaufen == summe_haeufigkeiten


def test_fib_statistiken_liefert_required_keys_fuer_update_fib_side():
    result = compute_fib_statistiken_results(FIXTURE_PATH)
    for key in ("winner", "loser", "be", "kombinationen", "fib_stats", "weiterlauf", "trades", "fibs"):
        assert key in result


def test_fib_statistiken_fibs_format_ist_dict_oder_none():
    result = compute_fib_statistiken_results(FIXTURE_PATH)
    for eintrag in result["fibs"]:
        assert eintrag is None or {"r", "gesetzt", "geworden"}.issubset(eintrag.keys())


def test_fib_statistiken_risiko_filter_summiert_sich_zu_gesamt():
    voll = compute_fib_statistiken_results(FIXTURE_PATH, risk_filter=1.0)
    halb = compute_fib_statistiken_results(FIXTURE_PATH, risk_filter=0.5)
    gesamt = compute_fib_statistiken_results(FIXTURE_PATH, risk_filter=None)
    total_voll = voll["winner"] + voll["loser"] + voll["be"]
    total_halb = halb["winner"] + halb["loser"] + halb["be"]
    total_gesamt = gesamt["winner"] + gesamt["loser"] + gesamt["be"]
    assert total_voll + total_halb == total_gesamt
    assert voll["winner"] + halb["winner"] == gesamt["winner"]


def test_fib_statistiken_unbekannter_filter_liefert_leere_teilmenge():
    result = compute_fib_statistiken_results(FIXTURE_PATH, risk_filter=99.0)
    assert result["winner"] == 0
    assert result["loser"] == 0
    assert result["be"] == 0


# --- Fund-Statistiken-Adapter ---

def test_fund_statistiken_alle_zeile_stimmt_mit_fib_statistiken_ueberein():
    fund_result = compute_fund_statistiken_results(FIXTURE_PATH)
    fib_result = compute_fib_statistiken_results(FIXTURE_PATH)
    alle = fund_result["Alle"]
    assert alle["n_fib1"] == fib_result["fib_stats"]["gesetzt"]["FIB 1"]["anzahl"]
    assert alle["n_fib2"] == fib_result["fib_stats"]["gesetzt"]["FIB 2"]["anzahl"]
    assert alle["n1"] == fib_result["fib_stats"]["gelaufen"]["FIB 1"]["anzahl"]
    assert alle["n2"] == fib_result["fib_stats"]["gelaufen"]["FIB 2"]["anzahl"]
    assert alle["n3"] == fib_result["fib_stats"]["gelaufen"]["FIB 3"]["anzahl"]


def test_fund_statistiken_alle_11_kategorien_plus_alle_zeile_vorhanden():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    erwartete_kategorien = {
        "Hellgrün 1", "Dunkelgrün 1", "Hellgrün 2", "Dunkelgrün 2",
        "Rot", "Braun", "Gelb", "Orange", "Lila", "Blau", "Weiß", "Alle",
    }
    assert erwartete_kategorien.issubset(result.keys())


def test_fund_statistiken_kategorien_summieren_sich_zur_gesamtzahl():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    summe_n1 = sum(result[k]["n1"] for k in FUND_CATEGORIES)
    summe_n2 = sum(result[k]["n2"] for k in FUND_CATEGORIES)
    summe_n3 = sum(result[k]["n3"] for k in FUND_CATEGORIES)
    assert summe_n1 == result["Alle"]["n1"]
    assert summe_n2 == result["Alle"]["n2"]
    assert summe_n3 == result["Alle"]["n3"]


# --- Ø/Jahr (years_span) und WR/Trades je Kategorie ---

def test_years_span_bekanntes_beispiel():
    dates = [datetime(2024, 1, 1), datetime(2025, 1, 1)]
    # 366 Tage (2024 ist Schaltjahr) / 365.25 ~= 1.0021
    assert years_span(dates) == pytest.approx(366 / 365.25, abs=1e-6)


def test_years_span_ignoriert_none_werte():
    dates = [None, datetime(2024, 1, 1), None, datetime(2024, 7, 1)]
    assert years_span(dates) > 0


def test_years_span_zu_wenig_daten_ist_null():
    assert years_span([datetime(2024, 1, 1)]) == 0.0
    assert years_span([]) == 0.0


def test_fund_statistiken_alle_zeile_trades_summe_stimmt():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    summe_trades = sum(result[k]["trades"] for k in FUND_CATEGORIES)
    assert summe_trades == result["Alle"]["trades"] == 237


def test_fund_statistiken_wr_zwischen_0_und_100():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    for kategorie in FUND_CATEGORIES + ["Alle"]:
        assert 0.0 <= result[kategorie]["wr"] <= 100.0


def test_fund_statistiken_gruppen_summen_stimmen():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    for gruppen_name, mitglieder in FUND_GROUPS.items():
        erwartete_trades = sum(result[k]["trades"] for k in mitglieder)
        assert result[gruppen_name]["trades"] == erwartete_trades


def test_fund_statistiken_alle_drei_gruppen_vorhanden():
    result = compute_fund_statistiken_results(FIXTURE_PATH)
    for gruppen_name in ("Fund 0,5", "Orange + Lila", "Blau + Weiß"):
        assert gruppen_name in result
        assert "wr" in result[gruppen_name]
        assert "avg_trades_per_year" in result[gruppen_name]
