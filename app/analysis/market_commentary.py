"""
Rule-based market commentary.

This is NOT a price predictor and NOT part of the trading decision
pipeline -- it never influences signals, sizing, or approval. It only
turns numbers the system already computed (index trend, condition,
stock volatility/volume) into a one-line plain-English summary for
the console dashboard, so a human glancing at the output gets context
faster than reading raw indicator values.
"""


def generate_commentary(market_context, row=None):

    condition = market_context.get("condition", "NEUTRAL")

    nifty_trend = market_context.get("nifty", {}).get("trend", "NEUTRAL") if market_context.get("nifty") else "NEUTRAL"

    parts = []

    if condition == "BULLISH":
        parts.append("Market is bullish")
    elif condition == "BEARISH":
        parts.append("Market is bearish -- long entries are working against the tide")
    else:
        parts.append("Market has no clear index-level trend")

    if row is not None:

        close = row.get("Close", 0) or 0
        atr = row.get("ATR", 0) or 0
        rvol = row.get("RVOL", 1) or 1

        atr_pct = (atr / close * 100) if close else 0

        if atr_pct > 1.5:
            parts.append("but volatility is elevated -- avoid low-quality entries")
        elif atr_pct < 0.3:
            parts.append("with unusually low volatility -- moves may lack follow-through")

        if rvol >= 3:
            parts.append("volume is unusually heavy, which can mean either a genuine move or a news-driven spike")
        elif rvol < 0.7:
            parts.append("participation is thin right now")

    if not parts:
        parts.append(f"Index trend: {nifty_trend}")

    return ". ".join(parts) + "."
