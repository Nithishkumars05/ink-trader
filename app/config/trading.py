"""
Backward-compatible re-export of trading/risk constants.

Kept as a separate module because app/risk/risk_engine.py imports
RISK_PERCENT from here. The values themselves are defined once in
app/config/settings.py to avoid drift between config files.
"""

from app.config.settings import (
    STARTING_CAPITAL as TRADING_CAPITAL,
    RISK_PERCENT,
)
