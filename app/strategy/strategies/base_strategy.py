"""
Common interface every strategy implements.

A strategy consumes one row of indicator data (as produced by
IndicatorEngine.calculate / calculate_series) and returns:

    {
        "signal": "STRONG BUY" | "BUY" | "WATCH" | "WAIT",
        "score": int (0-100),         # kept for backward compatibility
                                       # with the existing pipeline
        "confidence": int (0-100),    # same value as score, explicit name
        "reasons": [str, ...],
        "risk_score": "LOW" | "MEDIUM" | "HIGH",
    }

or None if the row doesn't even pass the strategy's basic sanity
filter (e.g. price out of range).
"""

from abc import ABC, abstractmethod


class BaseStrategy(ABC):

    name = "base"

    @abstractmethod
    def generate(self, row):
        raise NotImplementedError

    @staticmethod
    def _risk_score(row):
        """Volatility-based risk classification, independent of (and a
        cross-check against) the Advanced Risk Engine's own scoring."""

        close = row.get("Close", 0)
        atr = row.get("ATR", 0)

        if not close or close <= 0:
            return "HIGH"

        atr_pct = (atr / close) * 100

        if atr_pct <= 0.5:
            return "LOW"

        if atr_pct <= 1.2:
            return "MEDIUM"

        return "HIGH"

    @staticmethod
    def _decide(score):
        if score >= 90:
            return "STRONG BUY"
        if score >= 75:
            return "BUY"
        if score >= 60:
            return "WATCH"
        return "WAIT"
