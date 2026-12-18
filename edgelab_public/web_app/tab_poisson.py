"""Poisson-Tab (Web). Wie im Desktop: engine_v2.poisson_analysis() auf den
Trade-Objekten aus data_model.load_trades() (rohe CSV-Renditen + Datum).
Formatierungen 1:1 wie app.py::run_poisson().
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # kein Fenster noetig - engine_v2 importiert pyplot

from flask import Blueprint, jsonify, render_template, request

import engine_v2 as engine
from data_model import load_trades

from rechenkern.loader import ist_wlbe_datei

from common import SHARED, read_float, save_upload

bp = Blueprint("poisson", __name__)

STATE = {
    "result": None,
    "threshold": "5",
    "consecutive": "3",
    "tf": {"p": "Weekly", "b": "Weekly", "e": "Weekly"},
}
TIMEFRAMES = ["Weekly", "Monthly", "Yearly"]

BLOCKS = [
    ("p", "Wahrscheinlichkeit"),
    ("b", "Beobachtungen"),
    ("e", "Erwartete"),
]


def _build_view(results):
    p, b, e = results["p"], results["b"], results["e"]
    return {
        "p": [
            ("Loss-Serie", f"{p.get('p_loss_series', 0):.1f}%"),
            ("Win-Serie", f"{p.get('p_win_series', 0):.1f}%"),
            ("Consecutive Losses", f"{int(p.get('p_consecutive_losses', 0))} trades"),
            ("Consecutive Wins", f"{int(p.get('p_consecutive_wins', 0))} trades"),
        ],
        "b": [
            ("Beobachtungen Loss-Serie", f"{b.get('beobachtungen_loss_series', 0):.2f}"),
            ("Beobachtungen Win-Serie", f"{b.get('beobachtungen_win_series', 0):.2f}"),
            ("Beobachtungen Consecutive Losses", f"{b.get('beobachtungen_consecutive_losses', 0):.2f}"),
            ("Beobachtungen Consecutive Wins", f"{b.get('beobachtungen_consecutive_wins', 0):.2f}"),
        ],
        "e": [
            ("Erwartete Loss-Serien", f"{e.get('erwartete_loss_series', 0):.2f}"),
            ("Erwartete Win-Serien", f"{e.get('erwartete_win_series', 0):.2f}"),
            ("Erwartete Consecutive Losses", f"{e.get('erwartete_consecutive_losses', 0):.2f}"),
            ("Erwartete Consecutive Wins", f"{e.get('erwartete_consecutive_wins', 0):.2f}"),
        ],
    }


@bp.get("/poisson")
def view():
    return render_template(
        "poisson.html",
        csv_name=SHARED["csv_name"],
        s=STATE,
        timeframes=TIMEFRAMES,
        blocks=BLOCKS,
        view=STATE["result"],
    )


@bp.post("/poisson/berechnen")
def berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))
    STATE["threshold"] = form.get("threshold", STATE["threshold"])
    STATE["consecutive"] = form.get("consecutive", STATE["consecutive"])
    for key, _ in BLOCKS:
        STATE["tf"][key] = form.get(f"tf_{key}", STATE["tf"][key])

    def respond(ok, err):
        return jsonify({
            "success": ok, "error": err,
            "results_html": render_template("_poisson_results.html", view=STATE["result"], blocks=BLOCKS),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    if ist_wlbe_datei(SHARED["csv_path"]):
        STATE["result"] = None
        return respond(False, "Diese Datei ist im W/L/BE-Format ohne R-Werte - Poisson braucht R-Werte "
                              "(nur der KPI-Robustheit-Tab wertet W/L/BE-Dateien aus).")

    threshold = read_float(form, "threshold", 5.0)
    try:
        min_consecutive = int(str(form.get("consecutive", "3")).strip())
    except (TypeError, ValueError):
        min_consecutive = 3

    try:
        trades = load_trades(SHARED["csv_path"])
        if not trades:
            STATE["result"] = None
            return respond(False, "Keine Trades verfügbar")
        results = {
            key: engine.poisson_analysis(
                trades,
                threshold_pct=threshold,
                min_consecutive=min_consecutive,
                timeframe=STATE["tf"][key].lower(),
            )
            for key, _ in BLOCKS
        }
        STATE["result"] = _build_view(results)
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
