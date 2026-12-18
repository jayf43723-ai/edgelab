# rechenkern

Autoritativer Berechnungskern für Trades, Equity, Drawdown, Fib-Statistiken,
Teilprofite, Risk of Ruin und KPI-Robustheit.

## Tests

Vom Projekt-Root aus ausführen (nicht aus `rechenkern/`, weil `types.py` dort
das Standardmodul `types` überschattet):

```
python -m pytest rechenkern/tests -q
```

147 Tests, alle bestanden. Die Fixtures `tests/fixtures/demo_trades.csv` und
`tests/fixtures/demo_wlbe.csv` sind synthetische Demo-Dateien.

## Struktur

- `types.py` – RMultiple/RiskFraction, Settings, DrawdownResult
- `loader.py` – CSV-Einleseschicht (R-Wert, Fib-Wert, trade-eigenes Risiko, Datum, Fund-Bias; erkennt W/L/BE-Format)
- `effective_return.py` – kombiniert Roh-R mit dem trade-eigenen Risiko
- `trade_kpis.py` – Trades, Gewinner/Verlierer/BE, Winrate, Ø Gewinn/Verlust, EV, Profit Factor, Sharpe, Streaks
- `equity.py` – Equity-Kurve (Fest/Dynamisch), Drawdown-Phasen, Max/Avg DD, Ulcer Index
- `risk_of_ruin.py` – parametrisches Monte-Carlo-Modell für Risk of Ruin
- `fib_stats.py` – Fib-Häufigkeiten, Gesetzt-Zählung, Weiterlauf (1→2, 1→3, 2→3)
- `confidence_interval.py` – Wilson-Score-Konfidenzintervall
- `teilprofit.py` / `teilprofit_adapter.py` – Teilprofit-Transformation und Adapter
- `fund_bias.py` / `fund_statistiken_adapter.py` – Fund-Bias-Kategorien und Fund-Statistiken
- `fib_statistiken_adapter.py` – Fib-Statistiken inkl. Risiko-Filter
- `dashboard_adapter.py`, `kpi_ersetzung.py`, `kpi_robustheit_adapter.py`, `weiterlauf_ci_adapter.py` – Adapter für Dashboard und KPI-Tab
- `core_kpis.py` – gemeinsame Kern-Kennzahlen für Dashboard und KPI-Tab
- `tests/` – pytest-Suite inkl. synthetischer Demo-Fixtures

## Einlesen

CSV-Zeilen enthalten einen rohen R-Wert und ein trade-eigenes Risiko
(`1` = normales Risiko, `0,5` = halbes Risiko). Vor jeder KPI-Funktion erst den
effektiven R-Wert bilden:

```python
from rechenkern import load_trades_raw, build_effective_r_values

r_roh, fibs, trade_risiken, fund_bias, dates = load_trades_raw("meine_trades.csv")
r_effektiv = build_effective_r_values(r_roh, trade_risiken)
```
