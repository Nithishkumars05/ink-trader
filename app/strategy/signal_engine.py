from app.strategy.filters import TradeFilter
from app.strategy.scoring import ScoreEngine
from app.strategy.rules import DecisionEngine


class SignalEngine:

    def __init__(self):

        self.filter = TradeFilter()
        self.score = ScoreEngine()
        self.decision = DecisionEngine()

    def generate(self, row):

        if not self.filter.validate(row):
            return None

        score, reasons = self.score.calculate(row)

        signal = self.decision.decide(score)

        return {
            "signal": signal,
            "score": score,
            "reasons": reasons,
        }