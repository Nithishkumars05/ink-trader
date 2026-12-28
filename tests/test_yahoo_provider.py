"""
Regression tests for the invalid/delisted-symbol handling in
YahooProvider.get_history().

Before this fix, a consistently bad watchlist symbol (delisted,
mistyped, wrong exchange suffix) retried the full backoff sequence on
every single scan cycle, forever -- both when yfinance raises an
exception AND when it just returns an empty DataFrame with no
exception at all (its actual "possibly delisted" behavior), which
used to slip through uncounted.
"""

from unittest import mock

import pandas as pd
import pytest

from app.providers.yahoo_provider import YahooProvider


@pytest.fixture(autouse=True)
def _reset_provider_state():
    YahooProvider._cache.clear()
    YahooProvider._consecutive_failures.clear()
    YahooProvider._blocked_until.clear()
    yield
    YahooProvider._cache.clear()
    YahooProvider._consecutive_failures.clear()
    YahooProvider._blocked_until.clear()


def _fake_ticker_factory(raises=True):
    def factory(symbol):
        class T:
            def history(self, **kwargs):
                if raises:
                    raise Exception("possibly delisted; no timezone found")
                return pd.DataFrame()
        return T()
    return factory


def test_repeatedly_failing_symbol_stops_hitting_the_network():
    provider = YahooProvider()

    with mock.patch("yfinance.Ticker", side_effect=_fake_ticker_factory(raises=True)) as m, \
         mock.patch("time.sleep"):

        for _ in range(YahooProvider._FAILURE_THRESHOLD):
            provider._cache.clear()  # simulate a new scan cycle
            df = provider.get_history("FAKEBAD.NS", use_cache=False)
            assert df.empty

        calls_before = m.call_count
        assert "FAKEBAD.NS" in provider._blocked_until

        # One more "cycle" -- should not touch the network at all now.
        provider._cache.clear()
        df = provider.get_history("FAKEBAD.NS", use_cache=False)
        assert df.empty
        assert m.call_count == calls_before


def test_silent_empty_response_also_counts_as_a_failure():
    """yfinance's actual behavior for a delisted/invalid symbol is
    often an empty frame with NO exception raised -- this must still
    be tracked, or the blocklist would never trigger for the most
    common real-world case."""

    provider = YahooProvider()

    with mock.patch("yfinance.Ticker", side_effect=_fake_ticker_factory(raises=False)), \
         mock.patch("time.sleep"):

        for _ in range(YahooProvider._FAILURE_THRESHOLD):
            provider._cache.clear()
            provider.get_history("TATAMTRDVR.NS", use_cache=False)

        assert "TATAMTRDVR.NS" in provider._blocked_until


def test_success_resets_the_failure_counter():
    provider = YahooProvider()

    good_df = pd.DataFrame({
        "Open": [1, 2], "High": [1, 2], "Low": [1, 2],
        "Close": [1, 2], "Volume": [100, 200],
    })

    calls = {"n": 0}

    def flaky_ticker(symbol):
        calls["n"] += 1
        class T:
            def history(self, **kwargs):
                if calls["n"] <= 2:
                    raise Exception("transient error")
                return good_df
        return T()

    with mock.patch("yfinance.Ticker", side_effect=flaky_ticker), \
         mock.patch("time.sleep"):

        provider._cache.clear()
        df = provider.get_history("FLAKY.NS", use_cache=False)

    assert not df.empty
    assert provider._consecutive_failures.get("FLAKY.NS", 0) == 0
    assert "FLAKY.NS" not in provider._blocked_until
