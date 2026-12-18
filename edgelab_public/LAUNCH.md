# Launch post — public + feedback ask

## GitHub "About" (short)

```
Backtest analytics for Fibonacci traders: dashboard, Fib & fund-bias statistics,
KPI robustness with 95% CIs, partial profits, Monte Carlo, Poisson. Python/Flask
+ desktop, 147 tests.
```

**Topics:** `trading` `backtesting` `fibonacci` `quantitative-trading`
`flask` `python` `statistics` `monte-carlo` `trading-journal` `trading-analytics`

---

## Reddit / forum post (English)

**Title:** I built a free tool for my Fibonacci backtests — would you actually use it?

**Body:**

I trade a Fibonacci strategy (entry 0.618, stop 1.1, targets at −0.27 / −0.62 / −1)
and kept judging it from screenshots. So I wrote a small local analytics app that
reads a trade CSV and answers the questions I actually had:

- Which Fib combination do I set, and which actually gets reached? (Fib statistics)
- Does a market bias improve the continuation to the next Fib level? (Fund-bias stats)
- Is my 44 % win rate real, or does it move inside the 95 % confidence interval?
  (KPI robustness: R-value replacement, pools, weighting, CIs)
- Does taking partial profit at Fib 1 make sense? (Partial profits)
- How deep can the drawdown get, and what is the risk of ruin? (Monte Carlo)
- Are my loss streaks normal? (Poisson: observed vs. expected)

It runs locally with Flask, no account, no cloud — just upload your CSV.
There is also an older desktop version on the same calculation core.
147 tests, demo files included (synthetic, not real trades).

**Screenshots:** (dashboard / fib / kpi — attached)

I am trying to figure out whether this is useful to anyone but me.

- Would you use it on your own trades? For which question first?
- What is missing to make it a daily tool — import formats, charts, filters, exports?
- Would you trust the numbers? Anything confusing?
- If you would not use it, I would genuinely like to know why.

It's free and open on GitHub: <link>

---

## Short version (X / Discord / chat)

Built a free, local analytics app for Fibonacci backtests: Fib set-vs-reached
stats, fund-bias, confidence intervals for your win rate, partial-profit check,
Monte Carlo drawdown, Poisson loss streaks. Upload your trade CSV, runs on
localhost, no account.

Before I put more time in: **would you use this?** What would you check first,
and what is missing? Honest "no" also helps.

Screenshots + repo: <link>
