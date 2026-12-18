"""Monte-Carlo-Tab (Web).

Trades kommen aus dem Rechenkern (compute_dashboard_results - dieselbe
einzige Quelle wie das Dashboard, ohne KPI-Ersetzung), die Simulation
selbst ist wie im Desktop engine_v2.monte_carlo_kpi(). Formatierungen 1:1
wie app.py::update_monte_tables().
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

from flask import Blueprint, jsonify, render_template, request

import engine_v2 as engine
from rechenkern import compute_dashboard_results

from charts import monte_carlo_svg
from common import SHARED, read_float, save_upload

bp = Blueprint("montecarlo", __name__)

START_CAPITAL = 10000  # wie app_settings["start_capital"]
COLUMNS = ["Winrate", "3x Loss Streak", "Max Cons Loss", "Net DD", "Max DD Trades", "Risk of Ruin", "Max Cons Wins"]
PATH_TITLES = ["Best", "+10 Percentile", "Median", "-10 Percentile", "Worst"]

STATE = {"result": None, "sims": "100"}


def _fmt_path(d):
    return [
        f"{d.get('winrate', 0) * 100:.1f}%",
        f"{d.get('trades_bis_3_cons_losses', 0):.1f}",
        str(d.get("max_consecutive_losses", 0)),
        f"{d.get('net_drawdown', 0):.2f}%",
        str(d.get("max_trades_dd", 0)),
        f"{d.get('risk_of_ruin', 0) * 100:.2f}%",
        str(d.get("max_consecutive_wins", 0)),
    ]


def _build_view(mc, sims):
    paths = mc.get("paths", {})
    rows = []
    for title in PATH_TITLES:
        data = paths.get(title)
        rows.append((title, _fmt_path(data) if data else ["--"] * len(COLUMNS)))
    return {
        "sims": sims,
        "columns": COLUMNS,
        "rows": rows,
        "chart_svg": monte_carlo_svg(mc.get("equity_curves", {}), START_CAPITAL),
    }


@bp.get("/monte-carlo")
def view():
    return render_template(
        "montecarlo.html",
        csv_name=SHARED["csv_name"],
        shared={"mode": SHARED["mode"], "risk_percent": SHARED["risk_percent"]},
        sims=STATE["sims"],
        view=STATE["result"],
    )


@bp.post("/monte-carlo/berechnen")
def berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))
    SHARED["mode"] = form.get("mode", SHARED["mode"])
    SHARED["risk_percent"] = form.get("risk_percent", SHARED["risk_percent"])
    STATE["sims"] = form.get("sims", STATE["sims"])

    def respond(ok, err):
        return jsonify({
            "success": ok, "error": err,
            "results_html": render_template("_montecarlo_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    try:
        sims = int(str(form.get("sims", "100")).strip())
    except (TypeError, ValueError):
        sims = 100
    risk = read_float(form, "risk_percent", 1.0)

    try:
        res = compute_dashboard_results(
            SHARED["csv_path"], SHARED["mode"],
            risk_percent=risk,
            verlustniveau_percent=read_float(form, "verlustniveau", 10.0),
        )
        trades = res.get("trades", [])
        if not trades:
            STATE["result"] = None
            return respond(False, "Keine Trades verfügbar")
        mc = engine.monte_carlo_kpi(
            list(trades), simulations=sims, start_capital=START_CAPITAL, risk=risk, mode=SHARED["mode"],
        )
        STATE["result"] = _build_view(mc, sims)
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
