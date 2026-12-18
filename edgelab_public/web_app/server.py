"""
EdgeLab Web - erster Schritt der Web-Migration (KPI-Robustheit-Tab).

Nutzt den bestehenden Rechenkern UNVERAENDERT - siehe HANDOFF-Doku,
Abschnitt 1: "Ein Wechsel auf Web wuerde ihn nicht betreffen, nur die
Anbindungsschicht muesste neu gebaut werden." Genau das passiert hier:
dieselbe compute_kpi_robustheit_results()/ErsetzungsEinstellungen-
Schnittstelle wie im Desktop-Tab (app.py::KpiRobustheitView), nur mit
einer Browser-Oberflaeche statt CustomTkinter.

Ablage: dieser Ordner ("web_app/") gehoert NEBEN den bestehenden Ordner
"rechenkern/", also z.B. "edgelab_public/web_app/server.py".

Start:
    pip install flask      # falls noch nicht vorhanden
    python web_app/server.py
Dann im Browser: http://127.0.0.1:5000
"""
from __future__ import annotations

import os
import sys
import tempfile

from flask import Flask, jsonify, redirect, render_template, request, url_for

# rechenkern liegt im Elternverzeichnis dieses Ordners.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common import SHARED, save_upload  # noqa: E402
from rechenkern.core_kpis import r_to_account_pct  # noqa: E402
from rechenkern import (  # noqa: E402
    ErsetzungsEinstellungen,
    GewinnRNormalisierung,
    compute_kpi_robustheit_results,
)

app = Flask(__name__)

DEFAULT_RISK = 1.0
DEFAULT_MODE = "Fest"
# Vorbelegung Ebene 1 (siehe Chat) - jederzeit im Formular überschreibbar,
# leeres Feld = "unveraendert" bleibt trotzdem moeglich (siehe unten).
DEFAULT_FIB1_R = "2.05"
DEFAULT_FIB2_R = "2.85"
DEFAULT_FIB3_R = "3.70"

# Einfacher, globaler Zustand - passend zu einem lokalen Ein-Personen-Tool
# (entspricht "current_filepath" in app.py, siehe Handoff-Doku Abschnitt 9).
STATE = {
    "csv_path": None,
    "csv_name": None,
    "settings_form": None,
    "result": None,
    "error": None,
}


def _default_settings_form():
    return {
        "kpi_21_enabled": False,
        "kpi_31_enabled": False,
        "kpi_32_enabled": False,
        "gewichtung_21": "1.0",
        "gewichtung_2x": "1.0",
        "gewichtung_31": "1.0",
        "gewichtung_32": "1.0",
        "gewichtung_33": "1.0",
        "anteil_31": "0.5",
        "mode": DEFAULT_MODE,
        "risk_percent": str(DEFAULT_RISK),
        "fib1_r": DEFAULT_FIB1_R,
        "fib2_r": DEFAULT_FIB2_R,
        "fib3_r": DEFAULT_FIB3_R,
    }


def _read_float(form, key, default):
    raw = form.get(key, "")
    try:
        return float(str(raw).replace(",", "."))
    except (TypeError, ValueError):
        return default


def _read_optional_float(form, key):
    """Leeres Feld = None (dieses Fib-Level unveraendert lassen, Ebene 1)."""
    raw = str(form.get(key, "")).strip()
    if not raw:
        return None
    try:
        return float(raw.replace(",", "."))
    except (TypeError, ValueError):
        return None


def _acct_pct(r_wert, risk):
    """Avg Win / Avg Loss: R-Wert -> Konto-% ueber die EINE Umrechnung
    (R * Risiko * 100, siehe rechenkern.core_kpis.r_to_account_pct)."""
    v = r_to_account_pct(r_wert, risk)
    return "-" if v is None else f"{v:.2f}%"


def _format_row(zeile, risk, label=None):
    # Alle Werte kommen aus compute_core_kpis() (gleiche Funktion wie das
    # Dashboard). Avg Win/Loss sind R-Werte -> nur hier, ueber _acct_pct,
    # in Prozent umgerechnet (frueher faelschlich R*100 = "189,90%").
    return {
        "veraenderung": label or f"{zeile['veraenderung']}%",
        "p2_auf_1": zeile["2_auf_1"],
        "p3_auf_1": zeile["3_auf_1"],
        "p3_auf_2": zeile["3_auf_2"],
        "winners": zeile["winners"],
        "losers": zeile["losers"],
        "be": zeile["be"],
        "winrate": f"{zeile['winrate']*100:.1f}%" if zeile["winrate"] is not None else "-",
        "ev": f"{zeile['ev']:.3f}R" if zeile["ev"] is not None else "-",
        "drawdown": f"{zeile['drawdown']*100:.2f}%",
        "avg_drawdown": f"{zeile['avg_drawdown']*100:.2f}%",
        "avg_dd_trades": f"{zeile['avg_dd_trades']:.1f}",
        "max_trades_dd": zeile["max_trades_dd"] if zeile["max_trades_dd"] is not None else "-",
        "avg_win": _acct_pct(zeile["avg_win_r"], risk),
        "avg_loss": _acct_pct(zeile["avg_loss_r"], risk),
        "sharpe": f"{zeile['sharpe']:.2f}" if zeile["sharpe"] is not None else "-",
    }


def _format_pools(pools):
    raster = [
        {
            "fib": f"{b['gesetzt']},{b['geworden']}",
            "pool": b["pool"],
            "n": b["n"], "w": b["winners"], "l": b["losers"], "be": b["be"],
        }
        for b in pools["raster"]
    ]
    return {
        "raster": raster,
        "gruppen": pools["gruppen"],
        "sonstige": pools["sonstige"],
        "pool_21": pools["pools"]["2_auf_1"],
        "pool_31": pools["pools"]["3_auf_1"],
        "pool_32": pools["pools"]["3_auf_2"],
        "gewinner_gesamt": pools["gewinner_gesamt"],
        "ersetzbar_aktiv": pools["gewinner_ersetzbar_aktiv"],
    }


def _format_ci_row(row):
    lo = row["ci_low"] * 100
    hi = row["ci_high"] * 100
    return {
        "kennzahl": row["kennzahl"],
        "n": row["n"],
        "ci": f"{lo:.1f}–{hi:.1f} %".replace(".", ","),
    }


def _build_chart_svg(kpi_tabelle, ohne_r=False):
    """Kombinierter Robustheits-Graph: EV (blau) + Sharpe (rot) auf der
    linken Achse, Anzahl Ersetzungen (2->1 + 3->1 + 3->2 summiert, graue
    Balken) auf der rechten Achse. Baut direkt auf denselben Rohwerten
    wie die Tabelle auf (kein zweites Berechnen derselben Kennzahl).
    """
    W, H = 640, 300
    ML, MR, MT, MB = 44, 50, 34, 30
    plot_w = W - ML - MR
    plot_h = H - MT - MB

    xs = [row["veraenderung"] for row in kpi_tabelle]
    if ohne_r:
        # W/L/BE-Datei ohne R-Werte: nur die Winrate W/(W+L) ist aussagekraeftig
        ev_vals = [(row["winrate"] or 0.0) * 100.0 for row in kpi_tabelle]
        sharpe_vals = []
    else:
        ev_vals = [row["ev"] for row in kpi_tabelle]
        sharpe_vals = [row["sharpe"] for row in kpi_tabelle]
    ersetzt_vals = [row["2_auf_1"] + row["3_auf_1"] + row["3_auf_2"] for row in kpi_tabelle]
    n = len(xs)
    if n == 0:
        return ""

    left_all = ev_vals + sharpe_vals
    left_min, left_max = min(left_all), max(left_all)
    if left_max <= left_min:
        left_max = left_min + 1.0
    right_min, right_max = 0.0, max(ersetzt_vals) if ersetzt_vals else 1
    if right_max <= right_min:
        right_max = 1.0

    def x_px(i):
        return ML + (plot_w * i / (n - 1) if n > 1 else plot_w / 2)

    def y_left(v):
        return MT + plot_h * (1 - (v - left_min) / (left_max - left_min))

    def y_right(v):
        return MT + plot_h * (1 - (v - right_min) / (right_max - right_min))

    bar_w = max(3.0, (plot_w / n) * 0.55)
    bars = []
    for i, v in enumerate(ersetzt_vals):
        cx = x_px(i)
        y0, y1 = y_right(right_min), y_right(v)
        top, height = min(y0, y1), abs(y1 - y0)
        bars.append(
            f'<rect x="{cx - bar_w / 2:.1f}" y="{top:.1f}" width="{bar_w:.1f}" '
            f'height="{max(height, 0.5):.1f}" fill="#5b6472" opacity="0.45"></rect>'
        )

    ev_pts = " ".join(f"{x_px(i):.1f},{y_left(v):.1f}" for i, v in enumerate(ev_vals))
    sharpe_pts = " ".join(f"{x_px(i):.1f},{y_left(v):.1f}" for i, v in enumerate(sharpe_vals))

    grid, left_labels, right_labels = [], [], []
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = MT + plot_h * (1 - frac)
        grid.append(f'<line x1="{ML:.1f}" y1="{y:.1f}" x2="{W - MR:.1f}" y2="{y:.1f}" '
                     f'stroke="#2a3040" stroke-width="1"></line>')
        lv = left_min + frac * (left_max - left_min)
        rv = right_min + frac * (right_max - right_min)
        left_labels.append(f'<text x="{ML - 6:.1f}" y="{y + 3:.1f}" text-anchor="end" '
                            f'class="chart-axis">{lv:.2f}</text>')
        right_labels.append(f'<text x="{W - MR + 6:.1f}" y="{y + 3:.1f}" text-anchor="start" '
                             f'class="chart-axis">{rv:.0f}</text>')

    x_labels = []
    for i, v in enumerate(xs):
        if i % 2 == 0:
            x_labels.append(f'<text x="{x_px(i):.1f}" y="{H - MB + 16:.1f}" text-anchor="middle" '
                             f'class="chart-axis">{v}%</text>')

    sharpe_line = "" if ohne_r else (
        f'<polyline points="{sharpe_pts}" fill="none" stroke="#e5484d" stroke-width="2"></polyline>'
    )
    if ohne_r:
        legend = (
            '    <circle cx="0" cy="-4" r="4" fill="#2f6fed"></circle>\n'
            '    <text x="8" y="0" class="chart-legend">Winrate W/(W+L) in %</text>\n'
            '    <rect x="150" y="-8" width="10" height="8" fill="#5b6472" opacity="0.45"></rect>\n'
            '    <text x="164" y="0" class="chart-legend">Anzahl Ersetzungen</text>'
        )
    else:
        legend = (
            '    <circle cx="0" cy="-4" r="4" fill="#2f6fed"></circle>\n'
            '    <text x="8" y="0" class="chart-legend">EV (R)</text>\n'
            '    <circle cx="70" cy="-4" r="4" fill="#e5484d"></circle>\n'
            '    <text x="78" y="0" class="chart-legend">Sharpe</text>\n'
            '    <rect x="138" y="-8" width="10" height="8" fill="#5b6472" opacity="0.45"></rect>\n'
            '    <text x="152" y="0" class="chart-legend">Anzahl Ersetzungen</text>'
        )
    svg = f"""
<svg viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="Robustheits-Graph">
  {''.join(grid)}
  {''.join(bars)}
  {sharpe_line}
  <polyline points="{ev_pts}" fill="none" stroke="#2f6fed" stroke-width="2.25"></polyline>
  {''.join(left_labels)}
  {''.join(right_labels)}
  {''.join(x_labels)}
  <g transform="translate({ML},14)">
{legend}
  </g>
</svg>
""".strip()
    return svg


@app.route("/")
def index():
    return redirect(url_for("dashboard.view"))


@app.get("/kpi")
def kpi_view():
    return render_template(
        "kpi.html",
        csv_name=SHARED["csv_name"],
        settings=STATE["settings_form"] or _default_settings_form(),
        result=STATE["result"],
        error=STATE["error"],
    )


@app.post("/kpi/berechnen")
def kpi_berechnen():
    form = request.form
    save_upload(request.files.get("csv_file"))

    settings_form = {
        "kpi_21_enabled": form.get("kpi_21_enabled") == "on",
        "kpi_31_enabled": form.get("kpi_31_enabled") == "on",
        "kpi_32_enabled": form.get("kpi_32_enabled") == "on",
        "gewichtung_21": form.get("gewichtung_21", "1.0"),
        "gewichtung_2x": form.get("gewichtung_2x", "1.0"),
        "gewichtung_31": form.get("gewichtung_31", "1.0"),
        "gewichtung_32": form.get("gewichtung_32", "1.0"),
        "gewichtung_33": form.get("gewichtung_33", "1.0"),
        "anteil_31": form.get("anteil_31", "0.5"),
        "mode": form.get("mode", DEFAULT_MODE),
        "risk_percent": form.get("risk_percent", str(DEFAULT_RISK)),
        "fib1_r": form.get("fib1_r", ""),
        "fib2_r": form.get("fib2_r", ""),
        "fib3_r": form.get("fib3_r", ""),
    }
    STATE["settings_form"] = settings_form

    def _respond(success, error):
        STATE["error"] = error
        return jsonify({
            "success": success,
            "error": error,
            "results_html": render_template(
                "_kpi_results.html", result=STATE["result"], csv_name=SHARED["csv_name"],
            ),
        })

    if not SHARED["csv_path"]:
        STATE["result"] = None
        return _respond(False, "Bitte zuerst eine CSV-Datei auswaehlen.")

    einstellungen = ErsetzungsEinstellungen(
        kpi_21_enabled=settings_form["kpi_21_enabled"],
        kpi_31_enabled=settings_form["kpi_31_enabled"],
        kpi_32_enabled=settings_form["kpi_32_enabled"],
        gewichtung_21=_read_float(form, "gewichtung_21", 1.0),
        gewichtung_2x=_read_float(form, "gewichtung_2x", 1.0),
        gewichtung_31=_read_float(form, "gewichtung_31", 1.0),
        gewichtung_32=_read_float(form, "gewichtung_32", 1.0),
        gewichtung_33=_read_float(form, "gewichtung_33", 1.0),
        anteil_31=_read_float(form, "anteil_31", 0.5),
    )
    risk_percent = _read_float(form, "risk_percent", DEFAULT_RISK)
    normalisierung = GewinnRNormalisierung(
        fib1_r=_read_optional_float(form, "fib1_r"),
        fib2_r=_read_optional_float(form, "fib2_r"),
        fib3_r=_read_optional_float(form, "fib3_r"),
    )

    try:
        ergebnis = compute_kpi_robustheit_results(
            SHARED["csv_path"], settings_form["mode"], risk_percent, einstellungen,
            schritt=5, normalisierung=normalisierung,
        )
    except Exception as exc:  # gleiche Fehlerbehandlung wie _on_berechnen() im Desktop-Tab
        STATE["result"] = None
        return _respond(False, f"Fehler: {exc}")

    # Bei W/L/BE-Dateien (ohne R-Werte) wird Ebene 1 ignoriert - dann auch kein Hinweis "nach Ebene 1".
    ebene1_aktiv = (not ergebnis["ohne_r"]) and any(
        v is not None for v in (normalisierung.fib1_r, normalisierung.fib2_r, normalisierung.fib3_r)
    )
    basis_label = "Basis (0 %, nach Ebene 1)" if ebene1_aktiv else "Basis (0 %)"
    STATE["result"] = {
        "fib1": ergebnis["fib1"],
        "fib2": ergebnis["fib2"],
        "fib3": ergebnis["fib3"],
        "insgesamt_gewinner": ergebnis["insgesamt_gewinner"],
        "n": ergebnis["basis"]["n"],
        "basis": _format_row(ergebnis["basis"], ergebnis["risk"], label=basis_label),
        "pools": _format_pools(ergebnis["pools"]),
        "zeilen": [_format_row(z, ergebnis["risk"]) for z in ergebnis["kpi_tabelle"]],
        "chart_svg": _build_chart_svg(ergebnis["kpi_tabelle"], ergebnis["ohne_r"]),
        "ohne_r": ergebnis["ohne_r"],
        "ci_zeilen": [_format_ci_row(r) for r in ergebnis["konfidenzintervalle"]],
    }
    return _respond(True, None)


# Navigation (Reihenfolge wie im Desktop-Menue). None = noch nicht portiert.
NAV = [
    ("dashboard", "Dashboard", "dashboard.view"),
    ("poisson", "Poisson", "poisson.view"),
    ("teilprofite", "Teilprofite", "teilprofite.view"),
    ("kpi", "KPI Robustheit", "kpi_view"),
    ("montecarlo", "Monte Carlo", "montecarlo.view"),
    ("fib_stats", "Fib Statistiken", "fib.view"),
    ("fund_stats", "Fund Statistiken", "fund.view"),
    ("definitions", "Definitionen", "definitions.view"),
]


@app.context_processor
def inject_nav():
    return {"nav_items": NAV}


import tab_dashboard  # noqa: E402
import tab_fib  # noqa: E402
import tab_fund  # noqa: E402
import tab_teilprofite  # noqa: E402
import tab_definitions  # noqa: E402
import tab_montecarlo  # noqa: E402
import tab_poisson  # noqa: E402

app.register_blueprint(tab_dashboard.bp)
app.register_blueprint(tab_fib.bp)
app.register_blueprint(tab_fund.bp)
app.register_blueprint(tab_teilprofite.bp)
app.register_blueprint(tab_definitions.bp)
app.register_blueprint(tab_montecarlo.bp)
app.register_blueprint(tab_poisson.bp)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
