from app.strategy.strategies.trend_following import TrendFollowingStrategy
from app.strategy.strategies.momentum import MomentumStrategy
from app.strategy.strategies.mean_reversion import MeanReversionStrategy


class StrategyManager:
    """
    Market Condition
          |
          v
    Select Suitable Strategy

    - BULLISH / BEARISH index condition with a strong volume push on
      the stock  -> Momentum (ride the move)
    - BULLISH / BEARISH index condition otherwise -> Trend Following
    - NEUTRAL index condition (no clear index trend)  -> Mean Reversion
    """

    def __init__(self):
        self.trend_following = TrendFollowingStrategy()
        self.momentum = MomentumStrategy()
        self.mean_reversion = MeanReversionStrategy()

    def select_strategy(self, market_condition, row):

        rvol = row.get("RVOL", 1) if row is not None else 1

        if market_condition == "NEUTRAL":
            return self.mean_reversion

        if rvol >= 2:
            return self.momentum

        return self.trend_following

    def generate(self, row, market_condition="NEUTRAL"):

        strategy = self.select_strategy(market_condition, row)

        result = strategy.generate(row)

        if result is not None:
            result["strategy_selected_for"] = market_condition

        return result
