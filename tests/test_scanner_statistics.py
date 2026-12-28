"""
Regression test: a stock whose BUY/STRONG BUY signal gets vetoed by
the 15-minute HTF trend confirmation (flipped to "WAIT") used to still
get a full risk calculation and an APPROVED/REJECTED trade_status,
because that gate only checked signal["score"] (untouched by the WAIT
override) and not the signal type itself. That made the scanner's
Approved/Rejected counters inconsistent with Signals Found -- e.g. it
was possible to see "Signals Found: 0" and "Approved: 3" in the same
scan summary, since a WAIT signal is never counted as a signal found
but could still be counted as an approved trade.

A WAIT signal can never become a real trade either way --
FinalDecisionEngine forces "NO TRADE" for it regardless of
trade_status -- so computing risk for it was also just wasted work.
"""

from unittest import mock

import pandas as pd

from app.scanner.scanner import MarketScanner


def _fake_history(n=40):
    idx = pd.date_range("2026-08-01 09:15", periods=n, freq="5min")
    return pd.DataFrame({
        "Open": [100] * n, "High": [101] * n, "Low": [99] * n,
        "Close": [100] * n, "Volume": [10000] * n,
    }, index=idx)


def test_htf_vetoed_signal_is_not_evaluated_for_risk():
    scanner = MarketScanner(capital=10000)

    high_score_buy_signal = {
        "signal": "BUY",
        "score": 85,
        "confidence": 85,
        "reasons": [],
        "risk_score": "LOW",
    }

    with mock.patch.object(scanner.provider, "get_history", return_value=_fake_history()), \
         mock.patch.object(scanner.indicators, "calculate", return_value=pd.Series({"Close": 100})), \
         mock.patch.object(scanner.market_context, "get_context", return_value={"condition": "BULLISH"}), \
         mock.patch.object(scanner.strategy_manager, "generate", return_value=dict(high_score_buy_signal)), \
         mock.patch("app.scanner.scanner.get_htf_trend", return_value="BEARISH"), \
         mock.patch("app.scanner.scanner.confirms_long_entry", return_value=False), \
         mock.patch.object(scanner.risk_engine, "calculate") as mock_risk:

        result = scanner.scan_stock("FAKE.NS")

    assert result is not None
    # The HTF veto should have flipped the signal to WAIT...
    assert result["signal"]["signal"] == "WAIT"
    # ...and because of that, risk should never have been computed at
    # all (the whole point: don't do the work for a signal that can
    # never trade), and trade_status must reflect that consistently.
    mock_risk.assert_not_called()
    assert result["risk"] is None
    assert result["trade_status"] == "NOT EVALUATED"
    # A WAIT signal must never be approved into a real decision either.
    assert result["final"]["decision"] == "NO TRADE"
