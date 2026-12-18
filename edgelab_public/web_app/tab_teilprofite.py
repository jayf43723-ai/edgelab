"""Teilprofite-Tab (Web). Rechenkern unveraendert: compute_teilprofit_results().
Formatierungen 1:1 wie app.py::run_teilprofite() (inkl. der dort bereits
vorhandenen Einheiten-Konvention: avg_win kommt schon als Prozentzahl).
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from rechenkern import compute_teilprofit_results, compute_teilprofit_sweep
from rechenkern.core_kpis import r_to_account_pct

from charts import equity_drawdown_svg
from common import SHARED, read_float, read_optional_float, save_upload

bp = Blueprint("teilprofite", __name__)

# Standardwerte wie im Desktop-Tab (Prozent 0 = Teilprofit zunaechst aus)
DEFAULTS = {
    "fib1_pct": "0", "fib1_level": "1.8", "fib1_freq": "1x",
    "fib2_pct": "0", "fib2_level": "2.5", "fib2_freq": "1x",
    "fib3_level": "3.3",
}
STATE = {"result": None, "settings": dict(DEFAULTS), "sweep": None}
FREQ = {"1x": 1, "2x": 2, "3x": 3}


def _gesamtrendite(k):
    """Gesamtrendite in % des Startkapitals = letzter Equity-Wert - Startwert
    (equity_curve ist bereits in Prozent mit Start 100, Modus Fest/Dynamisch
    ist darin schon beruecksichtigt)."""
    eq = k.get("equity_curve", [])
    if not eq:
        return "-"
    return f"{eq[-1] - eq[0]:+.2f}%"


def _build_view(k):
    pf = k.get("profit_factor", 0)
    row1 = [
        ("Winrate", f"{k.get('winrate', 0) * 100:.1f}%", ""),
        ("Trades", str(k.get("trades", 0)), ""),
        ("Gewinner", str(k.get("wins", 0)), ""),
        ("Verlierer", str(k.get("losses", 0)), ""),
        ("BE", str(k.get("be", 0)), ""),
        ("Ø Gewinn", f"{r_to_account_pct(k.get('avg_win_r', 0), k.get('risk', 0)):.2f}%", ""),
    ]
    row2 = [
        ("EV", f"{k.get('ev', 0) * 100:.2f}%", ""),
        ("Max DD", f"{k.get('drawdown', 0) * 100:.2f}%", "neg"),
        ("Insgesamt Rendite", _gesamtrendite(k), ""),
        ("Risk of Ruin", f"{k.get('risk_of_ruin', 0) * 100:.2f}%", "neg"),
        ("Profit Factor", "inf" if pf == float("inf") else f"{pf:.2f}", ""),
        ("Sharpe", f"{k.get('sharpe', 0):.2f}", ""),
    ]
    dd = [d * 100 for d in k.get("drawdown_curve", [])]
    return {"rows": [row1, row2], "chart_svg": equity_drawdown_svg(k.get("equity_curve", []), dd)}


@bp.post("/teilprofite/sweep")
def sweep():
    """Parameter Sweep (wie app.py::run_teilprofite_sweep): testet alle
    Fib1%/Fib2%-Kombinationen in 10%-Schritten, uebernimmt die beste
    Kombination (hoechste EV) in die FELDER ein und rechnet damit neu.
    Gespeichert wird sie dadurch NICHT (siehe /teilprofite/speichern) -
    sonst wuerde jede Seitenaktualisierung auf den Sweep-Wert zurueckspringen.
    Haeufigkeit bleibt dabei auf 1x (wie im Altcode), R-Level wie eingestellt.
    """
    form = request.form
    vorschlag = {}

    def respond(ok, err, sweep_status=None):
        # "settings" ist nur der VORSCHLAG fuer die Felder - gespeichert wird
        # erst ueber "Einstellungen speichern" bzw. "Teilprofite berechnen".
        return jsonify({
            "success": ok, "error": err, "sweep_status": sweep_status,
            "settings": vorschlag,
            "results_html": render_template("_teilprofite_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    try:
        erg = compute_teilprofit_sweep(
            SHARED["csv_path"], SHARED["mode"],
            risk_percent=read_float(form, "risk_percent", 1.0),
            fib1_r_level=read_float(form, "fib1_level", 1.8),
            fib2_r_level=read_float(form, "fib2_level", 2.5),
            schritt=10,
            fib3_r_level=read_optional_float(form, "fib3_level"),
        )
        best = erg["best"]
        vorschlag.update({
            "fib1_pct": str(best["fib1"]), "fib2_pct": str(best["fib2"]),
            "fib1_freq": "1x", "fib2_freq": "1x",
        })

        k = compute_teilprofit_results(
            SHARED["csv_path"], SHARED["mode"],
            risk_percent=read_float(form, "risk_percent", 1.0),
            verlustniveau_percent=read_float(form, "verlustniveau", 10.0),
            fib1_r_level=read_float(form, "fib1_level", 1.8),
            fib1_percent=best["fib1"], fib1_haeufigkeit=1,
            fib2_r_level=read_float(form, "fib2_level", 2.5),
            fib2_percent=best["fib2"], fib2_haeufigkeit=1,
            fib3_r_level=read_optional_float(form, "fib3_level"),
        )
        STATE["result"] = _build_view(k)
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")

    status = (f"Sweep fertig. Beste EV: {best['ev'] * 100:.3f}% bei Fib1={best['fib1']}%, "
              f"Fib2={best['fib2']}% - in die Felder eingetragen, mit \"Einstellungen speichern\" übernehmen")
    return respond(True, None, status)


@bp.post("/teilprofite/speichern")
def speichern():
    """Speichert die aktuellen Feldwerte (ohne zu rechnen), damit sie nach einem
    Seiten-/Tab-Wechsel wieder da sind und nicht auf alte Werte zurueckspringen."""
    form = request.form
    for key in DEFAULTS:
        if key in form:
            STATE["settings"][key] = form.get(key)
    for key in ("mode", "risk_percent", "verlustniveau"):
        if key in form:
            SHARED[key] = form.get(key)
    return jsonify({"success": True, "status": "Gespeichert"})


@bp.get("/teilprofite")
def view():
    return render_template(
        "teilprofite.html",
        csv_name=SHARED["csv_name"],
        shared={"mode": SHARED["mode"], "risk_percent": SHARED["risk_percent"], "verlustniveau": SHARED["verlustniveau"]},
        s=STATE["settings"],
        view=STATE["result"],
    )


@bp.post("/teilprofite/berechnen")
def berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))
    SHARED["mode"] = form.get("mode", SHARED["mode"])
    SHARED["risk_percent"] = form.get("risk_percent", SHARED["risk_percent"])
    SHARED["verlustniveau"] = form.get("verlustniveau", SHARED["verlustniveau"])
    for key in DEFAULTS:
        STATE["settings"][key] = form.get(key, STATE["settings"][key])

    def respond(ok, err):
        return jsonify({
            "success": ok, "error": err,
            "results_html": render_template("_teilprofite_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    fib1_pct = read_float(form, "fib1_pct", 50.0)
    fib2_pct = read_float(form, "fib2_pct", 50.0)
    if fib1_pct + fib2_pct > 100.01:
        STATE["result"] = None
        return respond(False, "Fehler: Fib1% + Fib2% darf 100% nicht überschreiten")

    try:
        k = compute_teilprofit_results(
            SHARED["csv_path"],
            SHARED["mode"],
            risk_percent=read_float(form, "risk_percent", 1.0),
            verlustniveau_percent=read_float(form, "verlustniveau", 10.0),
            fib1_r_level=read_float(form, "fib1_level", 1.8),
            fib1_percent=fib1_pct,
            fib1_haeufigkeit=FREQ.get(form.get("fib1_freq", "1x"), 1),
            fib2_r_level=read_float(form, "fib2_level", 2.5),
            fib2_percent=fib2_pct,
            fib2_haeufigkeit=FREQ.get(form.get("fib2_freq", "1x"), 1),
            fib3_r_level=read_optional_float(form, "fib3_level"),
        )
        STATE["result"] = _build_view(k)
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
