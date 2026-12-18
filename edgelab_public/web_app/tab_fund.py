"""Fund-Statistiken-Tab (Web). Rechenkern unveraendert:
compute_fund_statistiken_results(). Formatierungen 1:1 wie app.py::run_analysis().
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from rechenkern import compute_fund_statistiken_results
from rechenkern.fund_bias import FUND_CATEGORIES

from common import SHARED, save_upload

bp = Blueprint("fund", __name__)

STATE = {"result": None}
GROUPS = ["Fund 0,5", "Orange + Lila", "Blau + Weiß"]


def _prozent(wert):
    return f"{wert * 100:.1f}%" if wert is not None else "-"


def _build_view(res):
    kategorien = list(FUND_CATEGORIES)
    leer = {"wr": 0.0, "trades": 0, "avg_trades_per_year": 0.0}

    def zeile(label, key, fmt):
        return (label, [fmt.format(res.get(k, leer)[key]) for k in kategorien])

    haupt = [
        zeile("WR", "wr", "{:.1f}%"),
        zeile("Trades", "trades", "{:.0f}"),
        zeile("Ø/Jahr", "avg_trades_per_year", "{:.1f}"),
    ]
    gruppen = []
    for name in GROUPS:
        g = res.get(name, leer)
        gruppen.append({
            "name": name,
            "zeilen": [
                ("WR", f"{g['wr']:.1f}%"),
                ("Trades", f"{g['trades']:.0f}"),
                ("Ø/Jahr", f"{g['avg_trades_per_year']:.1f}"),
            ],
        })

    def horizontal(spalten):
        zeilen = []
        for k in kategorien + ["Alle"]:
            werte = res[k]
            zellen = []
            for _label, key, kind in spalten:
                v = werte[key]
                zellen.append(str(v) if kind == "int" else _prozent(v))
            zeilen.append((k, zellen))
        return {"kopf": [s[0] for s in spalten], "zeilen": zeilen}

    weiterlauf = horizontal([
        ("N Fib 1", "n_fib1", "int"), ("Fib 1→2", "fib1_2", "pct"), ("Fib 1→3", "fib1_3", "pct"),
        ("N Fib 2", "n_fib2", "int"), ("Fib 2→3", "fib2_3", "pct"),
    ])
    verteilung = horizontal([("Fib 1", "n1", "int"), ("Fib 2", "n2", "int"), ("Fib 3", "n3", "int")])
    return {
        "kategorien": kategorien,
        "haupt": haupt,
        "gruppen": gruppen,
        "weiterlauf": weiterlauf,
        "verteilung": verteilung,
    }


@bp.get("/fund-statistiken")
def view():
    return render_template("fund_stats.html", csv_name=SHARED["csv_name"], view=STATE["result"])


@bp.post("/fund-statistiken/berechnen")
def berechnen():
    save_upload(request.files.get("csv_file"))

    def respond(ok, err):
        return jsonify({
            "success": ok,
            "error": err,
            "results_html": render_template("_fund_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")
    try:
        STATE["result"] = _build_view(compute_fund_statistiken_results(SHARED["csv_path"]))
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
