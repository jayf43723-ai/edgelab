"""
Tests fuer den Dashboard-Adapter. Vollstaendig ohne GUI/customtkinter
testbar - das ist genau der Punkt des Adapter-Musters.

WICHTIG: diese Tests pruefen, dass der Adapter das richtige Dict-Format
liefert und die richtigen Werte berechnet. Sie pruefen NICHT, dass
app.py::update_summary() das Dict korrekt anzeigt - das kann in dieser
Sandbox nicht getestet werden (kein tkinter/customtkinter verfuegbar).
Siehe INTEGRATION.md fuer den noetigen manuellen Test auf einem echten
Rechner.
"""
import os

import pytest

from rechenkern import RiskMode, compute_dashboard_results

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), "fixtures", "demo_trades.csv"
)


def test_liefert_alle_von_update_summary_erwarteten_schluessel():
    result = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    erwartete_schluessel = {
        "trades", "winner", "loser", "avg_win", "avg_loss", "best_trade",
        "drawdown", "avg_drawdown", "avg_dd_trades", "max_trades_dd",
        "max_consecutive_losses", "risk_of_ruin", "trades_bis_3_cons_losses",
        "sharpe", "ulcer_index",
    }
    assert erwartete_schluessel.issubset(result.keys())


def test_trades_gewinner_verlierer_stimmen():
    result = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    assert len(result["trades"]) == 237
    assert result["winner"] == 98
    assert result["loser"] == 122


def test_avg_loss_stimmt_mit_gleichgewichteter_position():
    # Jede Position wird mit 1 % Trade-Risiko gerechnet (0,5er-Werte aus der
    # CSV werden ignoriert) -> Ø Verlust = 0,78 % statt 0,67 % bei 0,5-Skalierung.
    result = compute_dashboard_results(FIXTURE_PATH, "Dynamisch", 1.0, 10.0, ror_simulations=50)
    assert round(result["avg_loss"] * 100, 2) == 0.78


def test_fest_und_dynamisch_liefern_unterschiedliche_drawdown_werte():
    fest = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    dynamisch = compute_dashboard_results(FIXTURE_PATH, "Dynamisch", 1.0, 10.0, ror_simulations=50)
    # Beide Modi muessen tatsaechlich unterschiedlich rechnen (Teil 2/3: kein Modus
    # darf intern erzwungen werden) - bei diesem Datensatz mit Drawdown pruefbar.
    assert fest["drawdown"] != dynamisch["drawdown"]


def test_ungueltiger_modus_wirft_fehler_statt_stillen_fallback():
    with pytest.raises(ValueError):
        compute_dashboard_results(FIXTURE_PATH, "Weder Fest noch Dynamisch", 1.0, 10.0)


def test_risk_of_ruin_liegt_im_gueltigen_bereich():
    result = compute_dashboard_results(FIXTURE_PATH, "Dynamisch", 1.0, 10.0, ror_simulations=200)
    assert 0.0 <= result["risk_of_ruin"] <= 1.0


def test_hoeheres_risiko_aendert_risk_of_ruin():
    niedrig = compute_dashboard_results(FIXTURE_PATH, "Dynamisch", 0.5, 10.0, ror_simulations=500)
    hoch = compute_dashboard_results(FIXTURE_PATH, "Dynamisch", 5.0, 10.0, ror_simulations=500)
    assert hoch["risk_of_ruin"] >= niedrig["risk_of_ruin"]


def test_trades_bis_3_cons_losses_ist_int_oder_none():
    result = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    assert result["trades_bis_3_cons_losses"] is None or isinstance(result["trades_bis_3_cons_losses"], int)


def test_trades_liste_ist_risiko_skaliert_nicht_roh_r():
    # update_table() zeigt "trade*100" an - Werte muessen also bereits
    # *risk sein (Dezimalanteil), nicht das rohe R-Multiple.
    result = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    bester_wert = max(result["trades"])
    # Bestes R in der Beispiel-CSV ist 4.07R -> bei 1% Risiko 0.0407, nicht 4.07.
    assert bester_wert < 1.0
    assert len(result["trades"]) == len(result["fibs"]) == 237


def test_fibs_format_im_dashboard_ist_dict_oder_none():
    result = compute_dashboard_results(FIXTURE_PATH, "Fest", 1.0, 10.0, ror_simulations=50)
    for eintrag in result["fibs"]:
        assert eintrag is None or {"gesetzt", "geworden"}.issubset(eintrag.keys())
