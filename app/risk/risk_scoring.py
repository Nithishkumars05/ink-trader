"""
Classifies a sized trade into LOW / MEDIUM / HIGH risk based on
volatility, position concentration, and reward quality. This is
separate from (and a cross-check on) each strategy's own quick
volatility-based risk_score.
"""


def assess(row, risk):
    """
    row  : indicator row (Series/dict-like) for the candidate bar
    risk : the dict returned by RiskEngine.calculate()

    Returns (level, reasons) where level is 'LOW' | 'MEDIUM' | 'HIGH'.
    """

    reasons = []
    points = 0  # higher = riskier

    close = row.get("Close", 0) or 0
    atr = row.get("ATR", 0) or 0
    rvol = row.get("RVOL", 1) or 1

    # Volatility relative to price
    atr_pct = (atr / close * 100) if close else 100

    if atr_pct > 1.5:
        points += 2
        reasons.append(f"High volatility ({atr_pct:.2f}% ATR/price)")
    elif atr_pct > 0.8:
        points += 1
        reasons.append(f"Moderate volatility ({atr_pct:.2f}% ATR/price)")

    # Extreme volume can mean a genuine breakout, or a pump/news spike
    # that's dangerous to chase.
    if rvol >= 4:
        points += 2
        reasons.append(f"Extreme relative volume ({rvol:.1f}x)")
    elif rvol >= 2.5:
        points += 1
        reasons.append(f"Elevated relative volume ({rvol:.1f}x)")

    # Capital concentration: how much of total capital this one trade
    # would tie up.
    capital = risk.get("capital", 0) or 0
    required = risk.get("required_capital", 0) or 0

    concentration = (required / capital * 100) if capital else 100

    if concentration > 80:
        points += 2
        reasons.append(f"Large capital concentration ({concentration:.0f}% of capital)")
    elif concentration > 50:
        points += 1
        reasons.append(f"Moderate capital concentration ({concentration:.0f}% of capital)")

    # Reward quality
    rr = risk.get("risk_reward", 0) or 0

    if rr < 1.5:
        points += 2
        reasons.append(f"Weak risk:reward ({rr:.2f})")
    elif rr < 2:
        points += 1
        reasons.append(f"Adequate risk:reward ({rr:.2f})")

    if points >= 4:
        level = "HIGH"
    elif points >= 2:
        level = "MEDIUM"
    else:
        level = "LOW"

    if not reasons:
        reasons.append("No elevated risk factors detected")

    return level, reasons
