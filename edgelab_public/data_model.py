from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import pandas as pd


@dataclass
class Trade:
    """Rich trade object that preserves all CSV fields."""

    r: float
    fib: Optional[Dict[str, int]] = None
    risk: Optional[str] = None
    date: Optional[str] = None
    fund_bias: Optional[str] = None
    anti_confidence: List[Optional[str]] = field(default_factory=list)

    def to_legacy_r(self) -> float:
        """Return the R-value in decimal form for the existing engine."""
        return self.r

    def to_legacy_fib(self) -> Optional[Dict[str, int]]:
        """Return the fib dict for the existing engine."""
        return self.fib


def _parse_return(value) -> float:
    """Parse a return value from CSV format to decimal."""
    if pd.isna(value):
        return 0.0

    text = str(value).strip()
    if text in ("", "-", "nan", "None"):
        return 0.0

    cleaned = (
        text.replace("%", "")
        .replace("�", "")
        .replace("\ufffd", "")
        .replace("\xa0", "")
        .replace(",", ".")
        .strip()
    )

    if cleaned == "" or cleaned == "-":
        return 0.0

    try:
        return float(cleaned) / 100.0
    except (TypeError, ValueError):
        return 0.0


def _parse_fib(value) -> Optional[Dict[str, int]]:
    """Parse a fib combination from CSV format to dict."""
    if pd.isna(value):
        return None

    text = str(value).strip()
    if text in ("", "-", "nan", "None"):
        return None

    text = text.replace(" ", "")
    if "." in text:
        text = text.replace(".", ",")
    if "," not in text:
        return None

    parts = text.split(",")
    if len(parts) < 2:
        return None

    try:
        return {
            "gesetzt": int(parts[0]),
            "geworden": int(parts[1])
        }
    except (TypeError, ValueError):
        return None


def _parse_risk(value) -> Optional[str]:
    """Parse risk value from CSV."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text in ("", "-", "nan", "None"):
        return None
    return text


def _parse_date(value) -> Optional[str]:
    """Parse date value from CSV."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text in ("", "-", "nan", "None"):
        return None
    return text


def _parse_fund_bias(value) -> Optional[str]:
    """Parse fund bias value from CSV."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text in ("", "-", "nan", "None"):
        return None
    return text


def _parse_anti_confidence(values: List[Any]) -> List[Optional[str]]:
    """Parse anti-confidence statistics from CSV."""
    result = []
    for v in values:
        if pd.isna(v):
            result.append(None)
        else:
            text = str(v).strip()
            result.append(text if text not in ("", "-", "nan", "None") else None)
    return result


def load_trades(filepath: str) -> List[Trade]:
    """
    Load trades from a CSV file.

    Supports both old format (columns A-B) and new format (columns A-H).
    Returns a list of Trade objects with all available fields populated.
    """
    try:
        df = pd.read_csv(
            filepath,
            header=None,
            encoding="utf-8"
        )
    except UnicodeDecodeError:
        df = pd.read_csv(
            filepath,
            header=None,
            encoding="cp1252"
        )

    trades = []

    for idx in range(len(df)):
        row = df.iloc[idx]

        r = _parse_return(row.iloc[0] if len(row) > 0 else None)
        fib = _parse_fib(row.iloc[1] if len(row) > 1 else None)
        risk = _parse_risk(row.iloc[2] if len(row) > 2 else None)
        date = _parse_date(row.iloc[3] if len(row) > 3 else None)
        fund_bias = _parse_fund_bias(row.iloc[4] if len(row) > 4 else None)

        anti_confidence = []
        for col_idx in range(5, 8):
            if col_idx < len(row):
                anti_confidence.append(_parse_anti_confidence([row.iloc[col_idx]])[0])
            else:
                anti_confidence.append(None)

        trades.append(Trade(
            r=r,
            fib=fib,
            risk=risk,
            date=date,
            fund_bias=fund_bias,
            anti_confidence=anti_confidence
        ))

    return trades


def trades_to_legacy_dataframe(trades: List[Trade]) -> "pd.DataFrame":
    """
    Convert Trade objects back to a legacy DataFrame format
    compatible with the existing engine functions.
    """
    rows = []
    for trade in trades:
        if trade.fib:
            fib_str = f"{trade.fib['gesetzt']},{trade.fib['geworden']}"
        else:
            fib_str = ""

        r_pct = f"{trade.r * 100:.2f}%"
        rows.append([r_pct, fib_str])

    return pd.DataFrame(rows, columns=[0, 1])


def trades_to_legacy_lists(trades: List[Trade]) -> tuple:
    """
    Convert Trade objects to the legacy (renditen, fibs) lists
    used by the existing engine.
    """
    renditen = [trade.r for trade in trades]

    fibs = []
    for trade in trades:
        if trade.fib:
            fibs.append(trade.fib)
        else:
            fibs.append(None)

    return renditen, fibs
