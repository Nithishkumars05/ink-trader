from app.indicators.engine import IndicatorEngine
from app.strategy.strategies.trend_following import TrendFollowingStrategy
from app.strategy.strategies.momentum import MomentumStrategy
from app.strategy.strategies.mean_reversion import MeanReversionStrategy
from app.strategy.strategy_manager import StrategyManager


def _row(uptrend_history):
    return IndicatorEngine().calculate(uptrend_history)


def test_trend_following_returns_expected_shape(uptrend_history):
    row = _row(uptrend_history)
    strategy = TrendFollowingStrategy()
    result = strategy.generate(row)

    assert result is not None
    for key in ("signal", "score", "confidence", "reasons", "risk_score"):
        assert key in result
    assert result["risk_score"] in ("LOW", "MEDIUM", "HIGH")


def test_momentum_returns_expected_shape(uptrend_history):
    row = _row(uptrend_history)
    strategy = MomentumStrategy()
    result = strategy.generate(row)

    assert result is not None
    assert result["signal"] in ("STRONG BUY", "BUY", "WATCH", "WAIT")


def test_mean_reversion_returns_expected_shape(uptrend_history):
    row = _row(uptrend_history)
    strategy = MeanReversionStrategy()
    result = strategy.generate(row)

    assert result is not None
    assert 0 <= result["score"] <= 100


def test_strategy_manager_picks_mean_reversion_when_neutral(uptrend_history):
    row = _row(uptrend_history)
    manager = StrategyManager()
    result = manager.generate(row, market_condition="NEUTRAL")

    assert result is not None
    assert result["strategy"] == "MEAN_REVERSION"


def test_strategy_manager_picks_momentum_on_high_rvol(uptrend_history):
    row = _row(uptrend_history).copy()
    row["RVOL"] = 3.0
    manager = StrategyManager()
    result = manager.generate(row, market_condition="BULLISH")

    assert result is not None
    assert result["strategy"] == "MOMENTUM"
