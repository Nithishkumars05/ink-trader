import pandas as pd
import ta

from app.utils.logger import app_logger
from app.utils.helpers import trim_incomplete_last_candle


class IndicatorEngine:

    def calculate_series(self, df: pd.DataFrame):
        """
        Compute all indicators across the full DataFrame at once and
        return the augmented DataFrame (one row per bar).

        Every indicator used here (EMA/RSI/MACD/ATR/rolling VWAP) is
        backward-looking only, so a value at row i never depends on
        rows after i. That makes it safe to reuse this same method for
        both live scanning (read the last row) and backtesting (walk
        every row in order) without introducing look-ahead bias.
        """

        if len(df) < 30:
            return None

        df = df.copy()

        # EMA
        df["EMA9"] = ta.trend.ema_indicator(
            close=df["Close"],
            window=9,
        )

        df["EMA21"] = ta.trend.ema_indicator(
            close=df["Close"],
            window=21,
        )

        # RSI
        df["RSI"] = ta.momentum.rsi(
            close=df["Close"],
            window=14,
        )

        # MACD
        macd = ta.trend.MACD(df["Close"])

        df["MACD"] = macd.macd()
        df["MACD_SIGNAL"] = macd.macd_signal()

        # ATR
        atr = ta.volatility.AverageTrueRange(
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
        )

        df["ATR"] = atr.average_true_range()

        # VWAP
        df["VWAP"] = ta.volume.VolumeWeightedAveragePrice(
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            volume=df["Volume"],
        ).volume_weighted_average_price()

        # Relative Volume
        df["AVG_VOL"] = df["Volume"].rolling(20).mean()
        df["RVOL"] = df["Volume"] / df["AVG_VOL"]

        # Rolling high (previous 20 bars, excludes current bar) for
        # breakout-style strategies.
        df["HIGH_20"] = df["High"].rolling(20).max().shift(1)

        return df

    def calculate(self, df: pd.DataFrame):

        # A still-forming (or stale/delayed) last candle has zero
        # volume and would otherwise corrupt every indicator computed
        # from Volume -- most importantly RVOL (Volume / AVG_VOL = 0),
        # which is exactly the "RVOL 0.00 for every stock" symptom
        # this guards against. Trim it before running any indicator
        # math at all, not just before picking which row to return,
        # so rolling windows (e.g. the 20-candle volume average) don't
        # get skewed by including a zero-volume row either.
        trimmed = trim_incomplete_last_candle(df)

        if len(trimmed) != len(df):
            app_logger.info(
                "Last candle has zero/missing volume (likely still "
                "forming, or a stale/delayed feed) -- using the "
                "previous completed candle instead."
            )

        full = self.calculate_series(trimmed)

        if full is None:
            return None

        return full.iloc[-1]