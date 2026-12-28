"""
Position correlation check.

Two long positions that move almost in lockstep don't actually
diversify risk -- if one trade's stop gets hit, the other is likely
about to as well. This compares the candidate symbol's recent
intraday returns against every currently open position and flags the
highest correlation found.
"""

from app.config.settings import LTF_INTERVAL, LTF_PERIOD


def max_correlation(symbol, provider, open_symbols):
    """
    Returns (max_corr, correlated_with) using recent 5m return series.
    max_corr is 0.0 if there isn't enough overlapping data to judge,
    or no open positions to compare against -- fail open, not closed,
    since correlation is a risk *reducer*, not the primary safety net.
    """

    if not open_symbols:
        return 0.0, None

    candidate_hist = provider.get_history(symbol, period=LTF_PERIOD, interval=LTF_INTERVAL)

    if candidate_hist.empty or len(candidate_hist) < 20:
        return 0.0, None

    candidate_returns = candidate_hist["Close"].pct_change().dropna()

    best_corr = 0.0
    best_symbol = None

    for open_symbol in open_symbols:

        if open_symbol == symbol:
            continue

        other_hist = provider.get_history(open_symbol, period=LTF_PERIOD, interval=LTF_INTERVAL)

        if other_hist.empty or len(other_hist) < 20:
            continue

        other_returns = other_hist["Close"].pct_change().dropna()

        n = min(len(candidate_returns), len(other_returns))

        if n < 15:
            continue

        corr = candidate_returns.tail(n).reset_index(drop=True).corr(
            other_returns.tail(n).reset_index(drop=True)
        )

        if corr is None or corr != corr:  # NaN check without importing math
            continue

        if abs(corr) > abs(best_corr):
            best_corr = corr
            best_symbol = open_symbol

    return best_corr, best_symbol
