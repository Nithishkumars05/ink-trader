"""
Yahoo Finance market data provider.

Adds on top of the raw yfinance calls:
- an in-memory TTL cache shared by every caller (scanner, pre-filter,
  portfolio monitor, market context) so the same symbol/interval is
  not downloaded twice within one scan cycle
- retries with backoff on transient network/API failures
- basic validation of returned data before handing it back
"""

from __future__ import annotations

import time
from typing import Optional

import pandas as pd
import yfinance as yf

from app.config.settings import (
    DATA_FETCH_RETRIES,
    DATA_FETCH_RETRY_DELAY,
    HISTORY_CACHE_TTL,
)
from app.providers.base_provider import BaseProvider
from app.utils.logger import app_logger


class YahooProvider(BaseProvider):

    # Shared across all instances on purpose: scanner, pre-filter and
    # portfolio monitor each create their own YahooProvider() but should
    # still benefit from the same cache within a scan cycle.
    _cache: dict[tuple, tuple[float, pd.DataFrame]] = {}

    # Tracks symbols that fail repeatedly -- separate from the short
    # per-request _cache TTL, which is too short-lived to stop a
    # consistently invalid/delisted symbol from retrying its full
    # backoff sequence on every single scan cycle (the TTL is tuned
    # for "don't refetch within one cycle", not "this symbol is bad").
    _consecutive_failures: dict[str, int] = {}
    _blocked_until: dict[str, float] = {}

    # After this many consecutive failures, stop hitting the network
    # for a while instead of retrying every cycle.
    _FAILURE_THRESHOLD = 3
    # Re-check after this long, in case it was a transient Yahoo
    # outage rather than a genuinely invalid/delisted symbol.
    _BLOCK_COOLDOWN_SECONDS = 30 * 60

    # Simple hit/miss counters for the scan-completed structured log
    # line (app.core.application.scan()). Reset via reset_cache_stats().
    _cache_hits = 0
    _cache_misses = 0

    @classmethod
    def reset_cache_stats(cls):
        cls._cache_hits = 0
        cls._cache_misses = 0

    @classmethod
    def cache_stats(cls):
        return {"hits": cls._cache_hits, "misses": cls._cache_misses}

    def get_quote(self, symbol: str) -> Optional[dict]:
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info

            return {
                "symbol": symbol,
                "price": info.get("lastPrice"),
                "day_high": info.get("dayHigh"),
                "day_low": info.get("dayLow"),
                "volume": info.get("lastVolume"),
            }
        except Exception as exc:
            app_logger.warning(f"get_quote failed for {symbol}: {exc}")
            return None

    def get_history(
        self,
        symbol: str,
        period: str = "5d",
        interval: str = "5m",
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        Fetch OHLCV history for a symbol.

        Returns an empty DataFrame (never raises) when data cannot be
        retrieved, so callers can uniformly check `.empty`.
        """

        cache_key = (symbol, period, interval)

        if use_cache:
            cached = self._cache.get(cache_key)
            if cached is not None:
                fetched_at, df = cached
                if (time.time() - fetched_at) <= HISTORY_CACHE_TTL:
                    YahooProvider._cache_hits += 1
                    return df

        YahooProvider._cache_misses += 1

        blocked_until = self._blocked_until.get(symbol)
        if blocked_until is not None:
            if time.time() < blocked_until:
                # Known-bad symbol (delisted/invalid/wrong exchange
                # suffix) within its cooldown -- fail fast without
                # touching the network at all, instead of retrying
                # the full backoff sequence again this cycle.
                return pd.DataFrame()
            # Cooldown expired: give it one more real chance in case
            # it was a transient outage rather than truly invalid.
            del self._blocked_until[symbol]

        last_error = None
        df = pd.DataFrame()

        for attempt in range(DATA_FETCH_RETRIES + 1):
            try:
                ticker = yf.Ticker(symbol)

                df = ticker.history(
                    period=period,
                    interval=interval,
                    auto_adjust=False,
                )

                df = self._validate(df)

                if not df.empty:
                    break

                # yfinance doesn't always raise for an invalid/delisted
                # symbol -- it can just log "possibly delisted" and
                # return an empty frame with no exception at all, so
                # an empty result has to be treated as a failure too,
                # not just a caught exception, or it would return
                # after a single silent attempt and never trip the
                # blocklist below.
                last_error = "empty response (symbol may be invalid/delisted)"

            except Exception as exc:
                last_error = exc
                df = pd.DataFrame()

            if attempt < DATA_FETCH_RETRIES:
                time.sleep(DATA_FETCH_RETRY_DELAY)

        if df.empty:

            app_logger.warning(
                f"get_history failed for {symbol} "
                f"({period}/{interval}) after retries: {last_error}"
            )

            failures = self._consecutive_failures.get(symbol, 0) + 1
            self._consecutive_failures[symbol] = failures

            if failures >= self._FAILURE_THRESHOLD:
                self._blocked_until[symbol] = time.time() + self._BLOCK_COOLDOWN_SECONDS
                app_logger.warning(
                    f"{symbol} has failed {failures} scans in a row -- "
                    "treating it as invalid/delisted and skipping it "
                    f"for the next {self._BLOCK_COOLDOWN_SECONDS // 60} "
                    "minutes instead of retrying every cycle. If this "
                    "persists, consider removing it from the watchlist."
                )
        else:
            self._consecutive_failures.pop(symbol, None)

        # Cache the (possibly empty) result too, not just successes.
        # Without this, a consistently bad symbol retries the full
        # backoff sequence on every single call within the cycle --
        # e.g. once from PreFilter and again from MarketScanner a few
        # seconds later -- instead of failing fast from cache like a
        # good symbol would succeed fast from cache.
        self._cache[cache_key] = (time.time(), df)

        return df

    @staticmethod
    def _validate(df: pd.DataFrame) -> pd.DataFrame:
        """Drop rows with missing/invalid OHLC data (e.g. missing candles)."""

        if df is None or df.empty:
            return pd.DataFrame()

        required = ["Open", "High", "Low", "Close", "Volume"]

        missing_columns = [c for c in required if c not in df.columns]
        if missing_columns:
            return pd.DataFrame()

        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        df = df[df["Volume"] >= 0]

        return df
