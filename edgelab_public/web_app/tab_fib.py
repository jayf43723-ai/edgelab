"""Fib-Statistiken-Tab (Web). Rechenkern unveraendert:
compute_fib_statistiken_results() + compute_weiterlauf_ci_results().
Formatierungen 1:1 wie app.py::update_fib_side()/refresh_weiterlauf_ci().
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from rechenkern import compute_fib_statistiken_results, compute_weiterlauf_ci_results

from common import SHARED, save_upload

bp = Blueprint("fib", __name__)

STATE = {"result": None, "left": "ins", "right": "ins"}
CHOICES = ["1 %", "0,5 %", "ins"]


def _risk_filter(selection):
    # exakt wie get_risk_filter() in app.py
    if selection == "1 %":
        return 1.0
    if selection == "0,5 %":
        return 0.5
    return None


def _panel(res):
    kombi = [(k, d["anzahl"], f'{d["quote"]:.1f} %') for k, d in res["kombinationen"].items()]
    gesetzt = [(k, d["anzahl"], f'{d["prozent"]:.1f} %') for k, d in res["fib_stats"]["gesetzt"].items()]
    gelaufen = [(k, d["anzahl"], f'{d["prozent"]:.1f} %') for k, d in res["fib_stats"]["gelaufen"].items()]
    w = res["weiterlauf"]
    weiter = [
        ("1 -> 2", w["1_auf_2"]["anzahl"], f'{w["1_auf_2"]["prozent"]:.1f} %'),
        ("1 -> 3", w["1_auf_3"]["anzahl"], f'{w["1_auf_3"]["prozent"]:.1f} %'),
        ("2 -> 3", w["2_auf_3"]["anzahl"], f'{w["2_auf_3"]["prozent"]:.1f} %'),
    ]
    total = len(res["trades"])
    wins = res["winner"]
    return {
        "trades": total,
        "wins": wins,
        "winrate": f'{res["winrate"] * 100:.1f}%',
        "kombi": kombi,
        "gesetzt": gesetzt,
        "gelaufen": gelaufen,
        "weiter": weiter,
    }


def _ci_rows(csv_path):
    erg = compute_weiterlauf_ci_results(csv_path)
    rows = []
    for label, key in [("1 → 2", "1->2"), ("1 → 3", "1->3"), ("2 → 3", "2->3")]:
        r = erg[key]
        if r["n"] == 0:
            anteil, ci = "-", "-"
        else:
            anteil = f"{r['anteil'] * 100:.1f}%"
            ci = f"{r['ci_lower'] * 100:.1f}–{r['ci_upper'] * 100:.1f}%"
        rows.append((label, r["n"], anteil, ci))
    return rows


@bp.get("/fib-statistiken")
def view():
    return render_template(
        "fib_stats.html",
        csv_name=SHARED["csv_name"],
        choices=CHOICES,
        sel={"left": STATE["left"], "right": STATE["right"]},
        view=STATE["result"],
    )


@bp.post("/fib-statistiken/berechnen")
def berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))
    STATE["left"] = form.get("left", "ins")
    STATE["right"] = form.get("right", "ins")

    def respond(ok, err):
        return jsonify({
            "success": ok,
            "error": err,
            "results_html": render_template("_fib_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")
    try:
        left = compute_fib_statistiken_results(SHARED["csv_path"], risk_filter=_risk_filter(STATE["left"]))
        right = compute_fib_statistiken_results(SHARED["csv_path"], risk_filter=_risk_filter(STATE["right"]))
        STATE["result"] = {
            "left": _panel(left),
            "right": _panel(right),
            "ci": _ci_rows(SHARED["csv_path"]),
        }
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
