"""
Fund Statistics Module

Provides SE/COT classification and Fund group aggregation
for the Trading Simulator.
"""

from typing import Dict, List, Tuple, Any
from dataclasses import dataclass


@dataclass
class FundTrade:
    """A trade with SE/COT classification."""

    r: float
    se: str
    cot: str
    fund_category: str = ""


# ==========================================================
# SE/COT PARSING
# ==========================================================

def parse_fund_bias(fund_bias: str) -> Tuple[str, str]:
    """
    Parse a fund bias string into SE and COT components.

    Example inputs:
        "se ne bu + cot bu" -> ("ne bu", "bu")
        "se ne + cot ne" -> ("ne", "ne")
        "se bu + cot ne" -> ("bu", "ne")
    """
    if not fund_bias:
        return ("", "")

    text = str(fund_bias).strip().lower()

    if "+" not in text:
        return ("", "")

    parts = text.split("+", 1)
    se_part = parts[0].strip()
    cot_part = parts[1].strip()

    se = se_part.replace("se", "").strip()
    cot = cot_part.replace("cot", "").strip()

    return (se, cot)


# ==========================================================
# 11 COLOR CATEGORIES
# ==========================================================

def classify_fund_category(se: str, cot: str) -> str:
    """
    Classify SE/COT combination into one of 11 color categories.

    Categories:
        1. Hellgrün 1
        2. Dunkelgrün 1
        3. Hellgrün 2
        4. Dunkelgrün 2
        5. Rot
        6. Braun
        7. Gelb
        8. Orange
        9. Lila
        10. Blau
        11. Weiß
    """
    se = se.lower().strip()
    cot = cot.lower().strip()

    se_parts = set(se.split())
    cot_parts = set(cot.split())

    se_ne = "ne" in se_parts
    se_bu = "bu" in se_parts
    se_be = "be" in se_parts

    cot_ne = "ne" in cot_parts
    cot_bu = "bu" in cot_parts
    cot_be = "be" in cot_parts

    if se_ne and se_bu and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Hellgrün 1"
    if se_ne and se_be and not se_bu and cot_bu and not cot_ne and not cot_be:
        return "Hellgrün 1"

    if se_bu and not se_ne and not se_be and cot_ne and cot_be and not cot_bu:
        return "Dunkelgrün 1"
    if se_be and not se_ne and not se_bu and cot_ne and cot_bu and not cot_be:
        return "Dunkelgrün 1"

    if se_ne and se_bu and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Hellgrün 2"
    if se_ne and se_be and not se_bu and cot_ne and not cot_bu and not cot_be:
        return "Hellgrün 2"

    if se_ne and not se_bu and not se_be and cot_ne and cot_bu and not cot_be:
        return "Dunkelgrün 2"
    if se_ne and not se_bu and not se_be and cot_ne and cot_be and not cot_bu:
        return "Dunkelgrün 2"

    if se_bu and not se_ne and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Rot"
    if se_be and not se_ne and not se_bu and cot_bu and not cot_ne and not cot_be:
        return "Rot"

    if se_ne and se_be and not se_bu and cot_ne and cot_bu and not cot_be:
        return "Braun"
    if se_ne and se_bu and not se_be and cot_ne and cot_be and not cot_bu:
        return "Braun"

    if se_ne and not se_bu and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Gelb"

    if se_bu and not se_ne and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Orange"
    if se_be and not se_ne and not se_bu and cot_ne and not cot_bu and not cot_be:
        return "Orange"

    if se_ne and not se_bu and not se_be and cot_bu and not cot_ne and not cot_be:
        return "Lila"
    if se_ne and not se_bu and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Lila"

    if se_ne and se_be and not se_bu and cot_ne and cot_be and not cot_bu:
        return "Blau"
    if se_ne and se_bu and not se_be and cot_ne and cot_bu and not cot_be:
        return "Blau"

    return "Weiß"


# ==========================================================
# 11 CATEGORY CALCULATION
# ==========================================================

FUND_CATEGORIES = [
    "Hellgrün 1",
    "Dunkelgrün 1",
    "Hellgrün 2",
    "Dunkelgrün 2",
    "Rot",
    "Braun",
    "Gelb",
    "Orange",
    "Lila",
    "Blau",
    "Weiß",
]


def calculate_fund_statistics(
    trades: List[Any],
    years: float = 0.0
) -> Dict[str, Dict[str, any]]:
    """
    Calculate Fund Statistics from a list of classified trades.

    Returns a dict keyed by category name, each containing:
        - wr: winrate percentage
        - trades: number of trades
        - avg_trades_per_year: average trades per year (if years > 0)
    """
    stats: Dict[str, Dict[str, any]] = {}

    for category in FUND_CATEGORIES:
        stats[category] = {"wins": 0, "trades": 0}

    for trade in trades:
        category = trade.fund_category if hasattr(trade, 'fund_category') else ''
        if category not in stats:
            category = "Weiß"
        stats[category]["trades"] += 1
        if trade.r > 0:
            stats[category]["wins"] += 1

    results = {}
    for category, data in stats.items():
        wr = (data["wins"] / data["trades"] * 100) if data["trades"] > 0 else 0.0
        avg_per_year = (data["trades"] / years) if years > 0 else 0.0
        results[category] = {
            "wr": wr,
            "trades": data["trades"],
            "avg_trades_per_year": avg_per_year,
        }

    return results


def classify_trades(trades: List[Any]) -> List[Any]:
    """
    Classify all trades into their fund categories.
    Accepts Trade objects from data_model or dicts.
    Returns a new list of FundTrade objects.
    """
    result = []
    for trade in trades:
        if hasattr(trade, 'fund_bias'):
            fund_bias = trade.fund_bias
        elif isinstance(trade, dict):
            fund_bias = trade.get('fund_bias', '')
        else:
            fund_bias = ''
        
        se, cot = parse_fund_bias(fund_bias)
        category = classify_fund_category(se, cot)
        
        if hasattr(trade, 'r'):
            r = trade.r
        elif isinstance(trade, dict):
            r = trade.get('r', 0.0)
        else:
            r = 0.0
        
        result.append(FundTrade(r=r, se=se, cot=cot, fund_category=category))
    return result
