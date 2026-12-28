from app.strategy.signal_engine import SignalEngine
from app.strategy.strategies.base_strategy import BaseStrategy


class TrendFollowingStrategy(BaseStrategy):
    """
    EMA / VWAP / MACD trend-following setup. This wraps the original
    SignalEngine (TradeFilter + ScoreEngine + DecisionEngine) rather
    than reimplementing it, so the pipeline's original, already-tested
    behaviour is preserved as one selectable strategy instead of being
    thrown away.
    """

    name = "TREND_FOLLOWING"

    def __init__(self):
        self.signal_engine = SignalEngine()

    def generate(self, row):

        result = self.signal_engine.generate(row)

        if result is None:
            return None

        result["confidence"] = result["score"]
        result["risk_score"] = self._risk_score(row)
        result["strategy"] = self.name

        return result
