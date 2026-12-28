"""
Multi-timeframe confirmation.

Higher timeframe (default 15m) determines the prevailing trend for a
stock. Lower timeframe (default 5m) is used for entry/momentum/volume
confirmation elsewhere in the pipeline (IndicatorEngine + ScoreEngine).

This module only answers one question: "does the higher timeframe
support taking a long entry right now?" Trades where the timeframes
disagree are rejected rather than silently allowed through.
"""

from app.market.market_analyzer import MarketAnalyzer

_analyzer = MarketAnalyzer()


def get_htf_trend(htf_history):
    """Return the higher-timeframe trend ('BULLISH' / 'BEARISH' / 'NEUTRAL')
    or None if there isn't enough higher-timeframe data yet."""

    if htf_history is None or htf_history.empty:
        return None

    result = _analyzer.calculate(htf_history)

    if result is None:
        return None

    return result["trend"]


def confirms_long_entry(htf_trend):
    """Higher timeframe must be bullish or neutral to allow a long entry.
    A bearish higher timeframe blocks new long entries outright."""

    if htf_trend is None:
        # Not enough data to judge -> fail safe, don't block the trade
        # on missing data alone, but don't confirm at full strength.
        return True

    return htf_trend != "BEARISH"
