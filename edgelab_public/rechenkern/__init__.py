"""
Rechenkern - einzige autoritative Berechnungsschicht fuer die
Trading-Analytics-Anwendung.

Diese Bibliothek ersetzt (fuer die hier abgedeckten Kennzahlen) die
verstreuten Berechnungen in engine_v2.py / engold.py / kpi.py. Sobald
Dashboard, KPI-Tab und Teilprofite auf dieses Modul umgestellt sind,
duerfen die alten Funktionen fuer dieselben Kennzahlen nicht mehr
parallel aufgerufen werden.

Bewusst NOCH NICHT enthalten:
- Poisson-Approximation, Monte Carlo (eigene, unveraenderte Tabs)
"""
from .types import (
    DrawdownPhase,
    DrawdownResult,
    RiskFraction,
    RiskMode,
    RMultiple,
    Settings,
    fraction_to_percent,
    parse_mode_label,
    risk_percent_to_fraction,
)
from .effective_return import build_effective_r_values, effective_r
from .trade_kpis import (
    average_loss,
    average_win,
    best_trade,
    break_evens,
    count_trades,
    expected_value,
    losers,
    max_consecutive_losses,
    profit_factor,
    sharpe_ratio,
    trade_returns,
    trades_until_3_consecutive_losses,
    winners,
    winrate,
    worst_trade,
)
from .equity import build_equity_curve, compute_drawdown, ulcer_index
from .risk_of_ruin import risk_of_ruin
from .fib_stats import combination_counts, gesetzt_counts, geworden_counts, weiterlauf, weiterlauf_mit_ci
from .confidence_interval import wilson_score_interval
from .loader import ist_wlbe_datei, load_r_values_and_fibs, load_trades_raw, load_trades_wlbe
from .teilprofit import TeilprofitStufe, apply_teilprofit
from .dashboard_adapter import compute_dashboard_results, DEFAULT_ROR_SIMULATIONS
from .teilprofit_adapter import compute_teilprofit_results, compute_teilprofit_sweep
from .fund_bias import FUND_CATEGORIES, classify_fund_bias_raw, classify_fund_category, parse_fund_bias
from .fib_statistiken_adapter import compute_fib_statistiken_results
from .fund_statistiken_adapter import compute_fund_statistiken_results, FUND_GROUPS
from .date_utils import years_span
from .weiterlauf_ci_adapter import compute_weiterlauf_ci_results
from .kpi_ersetzung import ErsetzungsEinstellungen, GewinnRNormalisierung, berechne_ersetzungen, markiere_ersetzte_trades, pool_konfidenzintervalle, robustheitstabelle, wende_gewinn_r_normalisierung_an
from .kpi_robustheit_adapter import compute_kpi_robustheit_results

__all__ = [
    "DrawdownPhase",
    "DrawdownResult",
    "RiskFraction",
    "RiskMode",
    "RMultiple",
    "Settings",
    "fraction_to_percent",
    "risk_percent_to_fraction",
    "parse_mode_label",
    "build_effective_r_values",
    "effective_r",
    "average_loss",
    "average_win",
    "best_trade",
    "break_evens",
    "count_trades",
    "expected_value",
    "losers",
    "max_consecutive_losses",
    "profit_factor",
    "sharpe_ratio",
    "trade_returns",
    "trades_until_3_consecutive_losses",
    "winners",
    "winrate",
    "worst_trade",
    "build_equity_curve",
    "compute_drawdown",
    "ulcer_index",
    "risk_of_ruin",
    "combination_counts",
    "gesetzt_counts",
    "geworden_counts",
    "weiterlauf",
    "weiterlauf_mit_ci",
    "wilson_score_interval",
    "load_r_values_and_fibs",
    "load_trades_raw",
    "TeilprofitStufe",
    "apply_teilprofit",
    "compute_dashboard_results",
    "DEFAULT_ROR_SIMULATIONS",
    "compute_teilprofit_results",
    "compute_teilprofit_sweep",
    "ist_wlbe_datei",
    "load_trades_wlbe",
    "compute_weiterlauf_ci_results",
    "FUND_CATEGORIES",
    "classify_fund_bias_raw",
    "classify_fund_category",
    "parse_fund_bias",
    "compute_fib_statistiken_results",
    "compute_fund_statistiken_results",
    "FUND_GROUPS",
    "years_span",
    "ErsetzungsEinstellungen",
    "GewinnRNormalisierung",
    "wende_gewinn_r_normalisierung_an",
    "pool_konfidenzintervalle",
    "berechne_ersetzungen",
    "markiere_ersetzte_trades",
    "robustheitstabelle",
    "compute_kpi_robustheit_results",
]
