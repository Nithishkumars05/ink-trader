"""
Cheap first-pass filter over the full watchlist so the (more
expensive) indicator + signal pipeline only runs on stocks that are
actually in a tradeable price/volume range.
"""

from app.config.settings import LTF_INTERVAL, LTF_PERIOD, PRICE_MIN, PRICE_MAX
from app.providers.yahoo_provider import YahooProvider
from app.utils.logger import app_logger
from app.utils.helpers import format_currency, trim_incomplete_last_candle


class PreFilter:

    def __init__(self):
        self.provider = YahooProvider()

    def filter(self, symbols):

        shortlisted = []

        print("\nFiltering stocks...\n")

        for symbol in symbols:

            try:
                df = self.provider.get_history(
                    symbol,
                    period=LTF_PERIOD,
                    interval=LTF_INTERVAL,
                )

                if df.empty:
                    app_logger.info(
                        f"No data for {symbol} -- possibly an invalid/"
                        "delisted symbol or wrong exchange suffix. "
                        "Consider removing it from the watchlist if "
                        "this persists."
                    )
                    continue

                if len(df) < 20:
                    app_logger.info(
                        f"Skipping {symbol}: only {len(df)} candles "
                        "available (need 20+) -- likely a recent "
                        "listing or a thin trading session."
                    )
                    continue

                close = df["Close"]
                volume = df["Volume"]

                # Same "still-forming last candle" rule as
                # IndicatorEngine.calculate() -- a last candle with
                # zero volume here would otherwise print a misleading
                # "RVOL 0.00" that looks like a real reading of no
                # relative volume. Shared helper so both places apply
                # the exact same rule instead of two copies of it.
                trimmed = trim_incomplete_last_candle(df)
                if len(trimmed) != len(df):
                    close = trimmed["Close"]
                    volume = trimmed["Volume"]

                price = float(close.iloc[-1])
                last_volume = float(volume.iloc[-1])
                avg_volume = float(volume.tail(20).mean())

                if avg_volume <= 0:
                    avg_volume = 1

                rvol = last_volume / avg_volume

                if last_volume <= 0:
                    app_logger.info(
                        f"{symbol}: no real volume in the last several "
                        "candles (thin trading or a stale feed) -- "
                        "RVOL reading is unreliable."
                    )

                price_min = max(PRICE_MIN, 50)

                if price_min <= price <= PRICE_MAX:

                    shortlisted.append(symbol)

                    print(
                        f"\u2713 {symbol:<20} "
                        f"Price {format_currency(price):<12} "
                        f"RVOL {rvol:.2f}"
                    )

            except Exception as exc:

                app_logger.warning(f"Skipping {symbol} in pre-filter: {exc}")
                print(f"Skipping {symbol}: {exc}")

        print("\n--------------------------------")
        print(f"Filtered {len(shortlisted)} stocks")
        print("--------------------------------\n")

        return shortlisted
