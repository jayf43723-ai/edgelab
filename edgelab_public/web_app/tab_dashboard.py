"""Dashboard-Tab (Web). Rechenkern unveraendert: compute_dashboard_results().

Formatierungen 1:1 wie app.py::update_summary()/update_table().
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from rechenkern import compute_dashboard_results
from rechenkern.core_kpis import r_to_account_pct

from charts import equity_drawdown_svg
from common import SHARED, read_float, save_upload

bp = Blueprint("dashboard", __name__)

STATE = {"result": None}

# Exakte mathematische Definitionen, 1:1 aus dem Rechenkern (trade_kpis.py /
# equity.py / risk_of_ruin.py) - siehe Chat: "genaue mathematische Def."
DEFINITIONS = [
    ("Trades", "Anzahl aller Trades in der CSV (jeder R-Wert zaehlt)."),
    ("Gewinner", "Anzahl Trades mit R_effektiv > 0."),
    ("Verlierer", "Anzahl Trades mit R_effektiv < 0."),
    ("Ø Gewinn", "(Σ Gewinner-R) ÷ Anzahl Gewinner, × Risiko%."),
    ("Ø Verlust", "|(Σ Verlierer-R) ÷ Anzahl Verlierer|, × Risiko%. Wird immer positiv angezeigt."),
    ("Bester Trade", "max(R_effektiv) über alle Trades, × Risiko%."),
    ("Max DD", "Höchste Tiefe (1 − Tiefpunkt ÷ Hoch) einer Drawdown-Phase. Eine Phase läuft vom letzten "
               "Allzeithoch bis zum nächsten neuen Allzeithoch."),
    ("Avg DD", "Durchschnitt der Tiefen über alle Drawdown-Phasen - NICHT über jeden einzelnen Punkt der "
               "Kurve, nur über die Tiefpunkte der Phasen."),
    ("Avg Trades in DD", "Durchschnittliche Länge (Anzahl Trades) aller Drawdown-Phasen."),
    ("Max Trades in DD", "Länge (Anzahl Trades) der längsten Drawdown-Phase."),
    ("Max Consecutive Losses", "Längste Folge aufeinanderfolgender Trades mit R < 0. Ein Gewinner ODER "
                                "Break-Even beendet die Folge."),
    ("Trades bis 3 Cons Losses", "Trade-Nummer, bei der zum ersten Mal 3 Verlierer in Folge vollständig "
                                  "sind (der 3. Verlust zählt mit). „-“ wenn das nie vorkommt."),
    ("Risk of Ruin", "Monte-Carlo-Schätzung (1000 Simulationen, KEIN fester Zufalls-Seed): Anteil der "
                      "simulierten Kontoverläufe (mit der Trade-Verteilung aus dieser CSV), die das "
                      "eingestellte Verlustniveau erreichen. Schwankt dadurch leicht zwischen zwei "
                      "Berechnungen mit identischen Einstellungen."),
    ("Sharpe Ratio", "Mittelwert der Trade-Returns (R × Risiko%) ÷ deren Stichproben-Standardabweichung "
                      "(n−1). Keine Annualisierung, kein risikofreier Zins abgezogen."),
    ("Ulcer Index", "Wurzel aus dem Mittelwert der QUADRIERTEN Drawdown-Werte über JEDEN Punkt der "
                     "Equity-Kurve (nicht nur die Phasen-Tiefpunkte wie bei Avg DD) - bestraft lange/tiefe "
                     "Drawdowns stärker als Avg DD."),
]


def _pct(x):
    return f"{x * 100:.2f}%"


def _acct(r_wert, risk):
    """Avg Win/Loss: R-Wert -> Konto-% ueber die EINE Umrechnung (R*Risiko*100)."""
    v = r_to_account_pct(r_wert, risk)
    return "-" if v is None else f"{v:.2f}%"


def _build_view(res):
    ror = res.get("risk_of_ruin", 0) or 0
    t3 = res.get("trades_bis_3_cons_losses")
    trades = res.get("trades", [])
    fibs = res.get("fibs", [])

    # (Label, Wert, Ton) - Dashboard zeigt bewusst keine roten Zahlen (Ton immer leer)
    row1 = [
        ("Trades", str(len(trades)), ""),
        ("Gewinner", str(res.get("winner", 0)), ""),
        ("Verlierer", str(res.get("loser", 0)), ""),
        ("Ø Gewinn", _acct(res.get("avg_win_r"), res.get("risk")), ""),
        ("Ø Verlust", _acct(res.get("avg_loss_r"), res.get("risk")), ""),
        ("Bester Trade", _pct(res.get("best_trade", 0)), ""),
    ]
    row2 = [
        ("Max DD", _pct(res.get("drawdown", 0)), ""),
        ("Avg DD", _pct(res.get("avg_drawdown", 0)), ""),
        ("Avg Trades in DD", f"{res.get('avg_dd_trades', 0):.2f}", ""),
        ("Max Trades in DD", str(res.get("max_trades_dd", 0)), ""),
        ("Max Consecutive Losses", str(res.get("max_consecutive_losses", 0)), ""),
        ("Risk of Ruin", f"{ror * 100:.2f}%", ""),
    ]
    row3 = [
        ("Trades bis 3 Cons Losses", f"{t3:.0f}" if t3 is not None else "-", ""),
        ("Sharpe Ratio", f"{res.get('sharpe', 0):.2f}", ""),
        ("Ulcer Index", f"{res.get('ulcer_index', 0):.2f}", ""),
    ]

    table = []
    for i, trade in enumerate(trades, start=1):
        fib_text = "-"
        if i - 1 < len(fibs) and fibs[i - 1] is not None:
            fib_text = f"{fibs[i - 1]['gesetzt']},{fibs[i - 1]['geworden']}"
        table.append({"nr": i, "trade": f"{trade * 100:.2f} %", "neg": trade < 0, "fib": fib_text})

    dd_pct = [d * 100 for d in res.get("drawdown_curve", [])]
    return {
        "rows": [row1, row2, row3],
        "chart_svg": equity_drawdown_svg(res.get("equity", []), dd_pct, link_trades=True),
        "table": table,
        "definitions": DEFINITIONS,
    }


def _form_values():
    return {
        "mode": SHARED["mode"],
        "risk_percent": SHARED["risk_percent"],
        "verlustniveau": SHARED["verlustniveau"],
    }


@bp.get("/dashboard")
def view():
    return render_template(
        "dashboard.html",
        csv_name=SHARED["csv_name"],
        settings=_form_values(),
        view=STATE["result"],
    )


@bp.post("/dashboard/berechnen")
def berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))
    SHARED["mode"] = form.get("mode", SHARED["mode"])
    SHARED["risk_percent"] = form.get("risk_percent", SHARED["risk_percent"])
    SHARED["verlustniveau"] = form.get("verlustniveau", SHARED["verlustniveau"])

    def respond(ok, err):
        return jsonify({
            "success": ok,
            "error": err,
            "results_html": render_template("_dashboard_results.html", view=STATE["result"]),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    try:
        res = compute_dashboard_results(
            SHARED["csv_path"],
            SHARED["mode"],
            risk_percent=read_float(form, "risk_percent", 1.0),
            verlustniveau_percent=read_float(form, "verlustniveau", 10.0),
        )
        STATE["result"] = _build_view(res)
    except Exception as exc:
        STATE["result"] = None
        return respond(False, f"Fehler: {exc}")
    return respond(True, None)
