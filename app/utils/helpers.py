"""
Shared formatting helpers used across the dashboard, alerts, and
backtest reports so numbers look consistent everywhere instead of
each call site rolling its own f-string.
"""

from __future__ import annotations

import pandas as pd


def trim_incomplete_last_candle(df):
    """Drop the last row of an OHLCV DataFrame if it has zero/missing
    Volume -- almost always a still-forming candle (the exchange
    hasn't printed a trade into it yet) or a stale/delayed feed, not
    a genuine "nothing traded" reading. Using it live corrupts
    anything computed from Volume (most importantly RVOL, which
    divides by it) with a misleading zero.

    Shared by IndicatorEngine and PreFilter so both apply the exact
    same rule instead of two hand-rolled copies of it. Returns the
    DataFrame unchanged if there's nothing to trim (empty, too short,
    or the last candle already has real volume).
    """

    if df is None or df.empty or len(df) < 2:
        return df

    last_volume = df["Volume"].iloc[-1]

    if last_volume is None or pd.isna(last_volume) or last_volume <= 0:
        return df.iloc[:-1]

    return df


def format_currency(value, symbol: str = "\u20b9") -> str:
    """Format a rupee amount consistently: symbol, thousands
    separator, always 2 decimal places, minus sign in front of the
    currency symbol for negative values (e.g. -\u20b91,234.50, not
    \u20b9-1,234.50).

    Accepts None (renders as a dash) since several dashboard call
    sites deal with optional/unset values (e.g. no trailing stop yet).
    """

    if value is None:
        return "-"

    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)

    if value < 0:
        return f"-{symbol}{abs(value):,.2f}"

    return f"{symbol}{value:,.2f}"


def format_percent(value, decimals: int = 2) -> str:
    """Format a plain number (already a percentage, not a 0-1 ratio)
    consistently, e.g. format_percent(2) -> '2.00%'."""

    if value is None:
        return "-"

    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)

    return f"{value:.{decimals}f}%"


def format_quantity(value) -> str:
    """Format a share quantity with thousands separators, no decimals."""

    if value is None:
        return "-"

    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return str(value)
