import math

from app.strategy.filters import TradeFilter
from app.strategy.strategies.base_strategy import BaseStrategy


class MomentumStrategy(BaseStrategy):
    """
    Momentum / breakout setup: strong RSI push, a volume surge, and
    price breaking above its recent 20-bar high, confirmed by MACD.
    Suited to trending or high-RVOL conditions where a stock is
    starting to run rather than gently drifting.
    """

    name = "MOMENTUM"

    def __init__(self):
        self.filter = TradeFilter()

    def generate(self, row):

        if not self.filter.validate(row):
            return None

        score = 0
        reasons = []

        rsi = row.get("RSI", 0)
        rvol = row.get("RVOL", 0)
        close = row.get("Close", 0)
        high_20 = row.get("HIGH_20", None)
        macd = row.get("MACD", 0)
        macd_signal = row.get("MACD_SIGNAL", 0)

        if 60 <= rsi <= 85:
            score += 25
            reasons.append("Strong momentum RSI")

        if rvol >= 2:
            score += 25
            reasons.append("Volume surge")
        elif rvol >= 1.5:
            score += 10
            reasons.append("Above-average volume")

        if high_20 is not None and not (isinstance(high_20, float) and math.isnan(high_20)):
            if close > high_20:
                score += 30
                reasons.append("Breakout above 20-bar high")

        if macd > macd_signal:
            score += 20
            reasons.append("MACD confirms momentum")

        signal = self._decide(score)

        return {
            "signal": signal,
            "score": score,
            "confidence": score,
            "reasons": reasons,
            "risk_score": self._risk_score(row),
            "strategy": self.name,
        }
