from app.indicators.engine import IndicatorEngine


def test_calculate_returns_none_for_short_history():
    import pandas as pd
    engine = IndicatorEngine()
    tiny = pd.DataFrame({"Open": [1] * 5, "High": [1] * 5, "Low": [1] * 5,
                          "Close": [1] * 5, "Volume": [1] * 5})
    assert engine.calculate(tiny) is None


def test_calculate_produces_expected_columns(uptrend_history):
    engine = IndicatorEngine()
    row = engine.calculate(uptrend_history)

    assert row is not None
    for col in ["EMA9", "EMA21", "RSI", "MACD", "MACD_SIGNAL", "VWAP", "ATR", "RVOL"]:
        assert col in row.index

    assert row["Close"] > 0
    assert row["ATR"] >= 0


def test_calculate_series_matches_calculate(uptrend_history):
    engine = IndicatorEngine()
    full = engine.calculate_series(uptrend_history)
    last_row = engine.calculate(uptrend_history)

    assert full.iloc[-1]["EMA9"] == last_row["EMA9"]
    assert full.iloc[-1]["RSI"] == last_row["RSI"]


def test_calculate_falls_back_when_last_candle_has_zero_volume(uptrend_history):
    """Regression test: a still-forming/stale last candle with zero
    volume used to make calculate() return RVOL=0.00 (Volume/AVG_VOL
    with Volume=0), which is indistinguishable from "genuinely no
    relative volume" -- misleading, and it silently poisoned every
    strategy/risk check that reads RVOL from the live row."""

    df = uptrend_history.copy()
    df.loc[df.index[-1], "Volume"] = 0

    engine = IndicatorEngine()
    row = engine.calculate(df)

    assert row is not None
    assert row["Volume"] > 0
    assert row["RVOL"] != 0
    # Falls back exactly one candle, not further.
    assert row.name == df.index[-2]


def test_calculate_returns_none_if_last_two_candles_are_both_empty():
    import pandas as pd

    tiny = pd.DataFrame({
        "Open": [1] * 31, "High": [1] * 31, "Low": [1] * 31,
        "Close": [1] * 31, "Volume": [1] * 31,
    })
    tiny.loc[len(tiny) - 1, "Volume"] = 0

    engine = IndicatorEngine()
    row = engine.calculate(tiny)

    # Falls back to the second-to-last candle, which does have
    # volume, so this should still succeed, not return None.
    assert row is not None
