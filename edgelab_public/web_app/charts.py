"""Kleine SVG-Chart-Helfer (ohne externe Bibliotheken, laeuft offline).

Alle Werte werden im Python-Backend in Koordinaten umgerechnet - die
Rohwerte kommen aus dem Rechenkern, hier wird nur gezeichnet.
"""
from __future__ import annotations

import json

BLUE = "#2f6fed"
RED = "#e5484d"


def _nice_ticks(vmin, vmax, n=5):
    if vmax <= vmin:
        vmax = vmin + 1.0
    return [vmin + (vmax - vmin) * i / (n - 1) for i in range(n)]


def equity_drawdown_svg(equity, drawdown_pct, W=1200, H=380, link_trades=False):
    """Equity (blau, linke Achse, Return %) + Drawdown (rot, rechte Achse, %).

    equity: Liste in Prozent-Einheiten (100 = Start).
    drawdown_pct: Liste in Prozent (<= 0), gleiche Reihenfolge wie Trades.
    """
    if not equity:
        return ""
    ML, MR, MT, MB = 56, 56, 34, 34
    pw, ph = W - ML - MR, H - MT - MB
    n = max(len(equity), len(drawdown_pct) or 1)

    def x_px(i):
        return ML + (pw * i / (n - 1) if n > 1 else pw / 2)

    lmin, lmax = min(equity), max(equity)
    pad = (lmax - lmin) * 0.05 or 1.0
    lmin, lmax = lmin - pad, lmax + pad

    if drawdown_pct:
        rmin, rmax = min(drawdown_pct), 0.0
        if rmin >= rmax:
            rmin = -1.0
    else:
        rmin, rmax = -1.0, 0.0

    def yl(v):
        return MT + ph * (1 - (v - lmin) / (lmax - lmin))

    def yr(v):
        return MT + ph * (1 - (v - rmin) / (rmax - rmin))

    grid, lab_l, lab_r = [], [], []
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = MT + ph * (1 - frac)
        grid.append(f'<line x1="{ML}" y1="{y:.1f}" x2="{W - MR}" y2="{y:.1f}" stroke="#2a3040" stroke-width="1"/>')
        lab_l.append(f'<text x="{ML - 8}" y="{y + 3:.1f}" text-anchor="end" class="chart-axis">{lmin + frac * (lmax - lmin):.0f}</text>')
        lab_r.append(f'<text x="{W - MR + 8}" y="{y + 3:.1f}" text-anchor="start" class="chart-axis">{rmin + frac * (rmax - rmin):.1f}</text>')

    step = max(1, n // 10)
    lab_x = [
        f'<text x="{x_px(i):.1f}" y="{H - MB + 18}" text-anchor="middle" class="chart-axis">{i}</text>'
        for i in range(0, n, step)
    ]

    eq_pts = " ".join(f"{x_px(i):.1f},{yl(v):.1f}" for i, v in enumerate(equity))
    dd_pts = " ".join(f"{x_px(i):.1f},{yr(v):.1f}" for i, v in enumerate(drawdown_pct))
    area = ""
    if drawdown_pct:
        y0 = yr(0.0)
        area = (
            f'<polygon points="{x_px(0):.1f},{y0:.1f} {dd_pts} {x_px(len(drawdown_pct) - 1):.1f},{y0:.1f}" '
            f'fill="{RED}" opacity="0.15"/>'
        )

    # Klick auf die x-Position (= Trade-Nr.) springt in die Trade-Tabelle;
    # Hover zeigt ein Fadenkreuz mit den echten Werten (Equity%/DD%) an
    # dieser Stelle - dafuer braucht JS dieselben Werte + Achsen-Skalen,
    # mit denen auch die Kurven selbst gezeichnet wurden (eine Quelle).
    link_attrs = ""
    if link_trades:
        series_json = json.dumps({
            "equity": [round(v, 3) for v in equity],
            "dd": [round(v, 3) for v in drawdown_pct],
        }, separators=(",", ":"))
        link_attrs = (
            f' data-trades-link="1" data-trades="{max(n - 1, 0)}" data-n="{n}" '
            f'data-ml="{ML}" data-mr="{MR}" data-pw="{pw}" data-w="{W}" data-mt="{MT}" data-ph="{ph}" '
            f'data-lmin="{lmin}" data-lmax="{lmax}" data-rmin="{rmin}" data-rmax="{rmax}" '
            f"data-series='{series_json}'"
        )

    return f"""
<svg viewBox="0 0 {W} {H}" class="chart-svg{' chart-clickable' if link_trades else ''}" role="img" aria-label="Equity Curve"{link_attrs}>
  {''.join(grid)}
  {area}
  <polyline points="{dd_pts}" fill="none" stroke="{RED}" stroke-width="1.5" opacity="0.85"/>
  <polyline points="{eq_pts}" fill="none" stroke="{BLUE}" stroke-width="2.5"/>
  {''.join(lab_l)}{''.join(lab_r)}{''.join(lab_x)}
  <text x="{ML}" y="{MT - 14}" class="chart-legend" style="fill:{BLUE}">Equity (Return %)</text>
  <text x="{W - MR}" y="{MT - 14}" text-anchor="end" class="chart-legend" style="fill:{RED}">Drawdown %</text>
  <text x="{ML + pw / 2:.1f}" y="{H - 4}" text-anchor="middle" class="chart-axis">Trades</text>
</svg>
""".strip()


MC_STYLE = [
    # key, Beschriftung, Farbe
    ("best", "Best", "#7fb0ff"),
    ("p90", "+10 Percentile", "#2f6fed"),
    ("median", "Median", "#e8eaf0"),
    ("p10", "-10 Percentile", "#f08a8d"),
    ("worst", "Worst", "#e5484d"),
]


def monte_carlo_svg(curves, baseline, W=1200, H=420):
    """Monte-Carlo-Equity (5 Perzentil-Kurven) in Return % relativ zum Startkapital."""
    series = []
    for key, label, color in MC_STYLE:
        c = curves.get(key) or []
        if c:
            series.append((label, color, [((v - baseline) / baseline) * 100 for v in c]))
    if not series:
        return ""
    ML, MR, MT, MB = 56, 24, 40, 34
    pw, ph = W - ML - MR, H - MT - MB
    n = max(len(s[2]) for s in series)
    allv = [v for s in series for v in s[2]] + [0.0, -10.0]
    vmin, vmax = min(allv), max(allv)
    pad = (vmax - vmin) * 0.05 or 1.0
    vmin, vmax = vmin - pad, vmax + pad

    def x_px(i):
        return ML + (pw * i / (n - 1) if n > 1 else pw / 2)

    def y_px(v):
        return MT + ph * (1 - (v - vmin) / (vmax - vmin))

    grid, labs = [], []
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = MT + ph * (1 - frac)
        grid.append(f'<line x1="{ML}" y1="{y:.1f}" x2="{W - MR}" y2="{y:.1f}" stroke="#2a3040" stroke-width="1"/>')
        labs.append(f'<text x="{ML - 8}" y="{y + 3:.1f}" text-anchor="end" class="chart-axis">{vmin + frac * (vmax - vmin):+.0f}%</text>')
    step = max(1, n // 10)
    labx = [f'<text x="{x_px(i):.1f}" y="{H - MB + 18}" text-anchor="middle" class="chart-axis">{i}</text>' for i in range(0, n, step)]
    lines, legend = [], []
    for idx, (label, color, vals) in enumerate(series):
        pts = " ".join(f"{x_px(i):.1f},{y_px(v):.1f}" for i, v in enumerate(vals))
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.25"/>')
        lx = ML + idx * 150
        legend.append(f'<line x1="{lx}" y1="{MT - 20}" x2="{lx + 18}" y2="{MT - 20}" stroke="{color}" stroke-width="3"/>'
                      f'<text x="{lx + 24}" y="{MT - 16}" class="chart-legend">{label}</text>')
    return f"""
<svg viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="Monte Carlo Equity Curve">
  {''.join(grid)}{''.join(lines)}{''.join(labs)}{''.join(labx)}{''.join(legend)}
  <text x="{ML + pw / 2:.1f}" y="{H - 4}" text-anchor="middle" class="chart-axis">Trades</text>
</svg>
""".strip()
