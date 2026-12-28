"""
Backward-compatible re-export of risk/position limits.

Values are defined once in app/config/settings.py.
"""

from app.config.settings import (
    MAX_TRADES_PER_DAY,
    MAX_DAILY_LOSS,
    MAX_DAILY_LOSS_PERCENT,
    MAX_OPEN_POSITIONS,
    MAX_CORRELATION,
    COOLDOWN_MINUTES,
)
