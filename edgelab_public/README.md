# EdgeLab

**Your backtest, properly lit up.** Trading analytics for independent backtests:
it reads trade CSV files and turns them into answers — win rates you can trust,
Fib behaviour, partial-profit scenarios, Monte Carlo drawdowns and loss-streak
statistics.

> **Looking for feedback.** I built this for my own Fibonacci backtests and I am
> trying to find out whether it is actually useful to other traders, or just a
> nice toy for me. If you look at the screenshots below: **would you use this?**
> What would you check first, what is missing, what is confusing? Open an issue
> or reply — honest "I would not use this because …" is just as valuable.
> See [Feedback wanted](#feedback-wanted) at the bottom.

It contains a **web app (Flask, preview migration)** and the original
**desktop app (CustomTkinter)** on the same calculation core.

![Dashboard](docs/dashboard.png)

## Tabs of the web app

| Tab | Content |
|---|---|
| Dashboard | Trades, winners/losers, avg win/loss, best trade, drawdown metrics, max consecutive losses, risk of ruin, Sharpe, Ulcer Index, equity curve |
| Fib statistics | Frequencies of the Fib combinations (set, reached), set/reached, continuation rates, risk filter |
| Fund statistics | Fund-bias categories combined with Fib continuation, WR and trades/year |
| KPI robustness | Replacement of win-R values (KPI 2.1/3.1/3.2), pools, weighting, 95 % confidence intervals; also for W/L/BE files without R values |
| Partial profits | Fixed Fib1/Fib2/Fib3 R levels with percentages and frequency, incl. sweep |
| Monte Carlo | Parametric simulation (win rate, streaks, drawdown, risk of ruin) |
| Poisson | Loss/win series, consecutive losses/wins (observed vs. expected) |
| Definitions | Formulas and methodology of the metrics |

![Fib statistics](docs/fib.png)
![KPI robustness](docs/kpi.png)

## Quick start (web app)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python web_app\server.py
```

Then open <http://127.0.0.1:5000> and load one of the demo files:

- `rechenkern/tests/fixtures/demo_trades.csv` – R format (for Dashboard, Fib, Fund, partial profits, Monte Carlo, Poisson, KPI)
- `rechenkern/tests/fixtures/demo_wlbe.csv` – W/L/BE format (KPI robustness only)

**Note:** both demo files are synthetically generated, not real trades.

Desktop variant (optional): `python app.py` (requires `customtkinter`, GUI not tested in this environment).

## Tests

```powershell
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest rechenkern/tests -q
```

147 tests, all green (as of 2026-12-18). The tests intentionally run from the
project root, because otherwise `rechenkern/types.py` shadows the standard
module `types`.

## CSV formats

**R format** (columns 0–4, further columns are ignored):

| Column | Meaning | Example |
|---|---|---|
| 0 | R multiple (raw, already an R value, do not divide by 100) | `2.28%` |
| 1 | Fib `set,reached` | `2,3` |
| 2 | Trade-specific risk (empty = 1.0) | `1` or `0,5` |
| 3 | Date `DD.MM.YY` or `DD.MM.YYYY` | `03.01.25` |
| 4 | Fund-bias raw text | `se ne bu + cot bu` |

**W/L/BE format** (without R values): `Pair, Direction, W|L|BE, Date, Price, Fib`.
Only evaluated by the KPI robustness tab.

## Structure

```
app.py, engine_v2.py, kpi.py, data_model.py, fund_stats.py   desktop app & legacy engines
rechenkern/          calculation core (loader, KPIs, equity, drawdown, Fib, partial profits, risk of ruin, KPI replacement)
rechenkern/tests/    pytest tests (147) incl. synthetic demo fixtures
web_app/             Flask app (blueprints, templates, SVG charts)
docs/                screenshots
```

## Feedback wanted

This is a solo project, published as-is. I am not sure yet whether the Fib
statistics are something other people actually need — so tell me:

1. **Would you use this on your own trades?** If yes, for which question first?
2. What is missing that would make it a daily tool (import formats, chart, filters, exports)?
3. Anything confusing in the UI or the numbers?
4. If you would not use it: what would you use instead?

Please open an issue or comment with your honest take. Bugs and wrong numbers
are especially welcome.

## Disclaimer

This project is an analysis tool for historical backtest data. It is not
investment advice and not a trading platform. All demo data is synthetic.

## License

MIT — see [LICENSE](LICENSE).
