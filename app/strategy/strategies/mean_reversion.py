from app.strategy.filters import TradeFilter
from app.strategy.strategies.base_strategy import BaseStrategy


class MeanReversionStrategy(BaseStrategy):
    """
    Contrarian setup for range-bound / neutral conditions: buy a
    stock that has dipped below VWAP and gotten oversold on RSI, but
    is still holding above its EMA21 (not in a structural downtrend)
    on stable (not panic) volume.
    """

    name = "MEAN_REVERSION"

    def __init__(self):
        self.filter = TradeFilter()

    def generate(self, row):

        if not self.filter.validate(row):
            return None

        score = 0
        reasons = []

        rsi = row.get("RSI", 50)
        close = row.get("Close", 0)
        vwap = row.get("VWAP", close)
        ema21 = row.get("EMA21", close)
        rvol = row.get("RVOL", 1)
        macd = row.get("MACD", 0)
        macd_signal = row.get("MACD_SIGNAL", 0)

        if rsi <= 35:
            score += 30
            reasons.append("Oversold RSI")
        elif rsi <= 42:
            score += 15
            reasons.append("Mildly oversold RSI")

        if vwap and close < vwap and (vwap - close) / vwap > 0.003:
            score += 25
            reasons.append("Price below VWAP - reversion opportunity")

        if ema21 and close > ema21 * 0.98:
            score += 20
            reasons.append("Holding above EMA21 support")

        if 1.0 <= rvol <= 2.0:
            score += 15
            reasons.append("Stable volume, no panic selling")

        if macd > macd_signal - 0.05:
            score += 10
            reasons.append("MACD stabilizing")

        signal = self._decide(score)

        return {
            "signal": signal,
            "score": score,
            "confidence": score,
            "reasons": reasons,
            "risk_score": self._risk_score(row),
            "strategy": self.name,
        }
