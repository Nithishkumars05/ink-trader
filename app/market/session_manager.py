"""
Indian (NSE) market session management: trading calendar (weekends +
holidays), and session state (PRE_OPEN / OPEN / CLOSED).

The original scheduler only checked time-of-day, so it would have
treated Saturdays, Sundays, and NSE holidays as tradeable sessions.
This fixes that and gives the rest of the app an explicit session
state instead of a bare boolean.
"""

from datetime import date, datetime, time as dt_time


MARKET_OPEN = dt_time(9, 15)
MARKET_CLOSE = dt_time(15, 30)

PRE_OPEN = "PRE_OPEN"
OPEN = "OPEN"
CLOSED = "CLOSED"

# NSE trading holidays, 2026 (equity segment). Static list -- update
# yearly from the official NSE holiday calendar.
NSE_HOLIDAYS_2026 = {
    date(2026, 1, 26),   # Republic Day
    date(2026, 3, 4),    # Holi
    date(2026, 3, 21),   # Id-Ul-Fitr
    date(2026, 4, 3),    # Good Friday
    date(2026, 4, 14),   # Dr. Baba Saheb Ambedkar Jayanti
    date(2026, 5, 1),    # Maharashtra Day
    date(2026, 8, 15),   # Independence Day
    date(2026, 8, 26),   # Ganesh Chaturthi
    date(2026, 10, 2),   # Gandhi Jayanti
    date(2026, 10, 20),  # Diwali (Laxmi Pujan)
    date(2026, 11, 4),   # Guru Nanak Jayanti
    date(2026, 12, 25),  # Christmas
}


class SessionManager:

    def __init__(self, holidays=None):
        self.holidays = holidays if holidays is not None else NSE_HOLIDAYS_2026

    def is_trading_day(self, when: date = None) -> bool:
        when = when or datetime.now().date()

        if when.weekday() >= 5:  # Saturday=5, Sunday=6
            return False

        if when in self.holidays:
            return False

        return True

    def get_session_state(self, now: datetime = None) -> str:
        now = now or datetime.now()

        if not self.is_trading_day(now.date()):
            return CLOSED

        current_time = now.time()

        if current_time < MARKET_OPEN:
            return PRE_OPEN

        if current_time <= MARKET_CLOSE:
            return OPEN

        return CLOSED

    def is_market_open(self, now: datetime = None) -> bool:
        return self.get_session_state(now) == OPEN

    def can_enter_new_trades(self, now: datetime = None) -> bool:
        """New entries are only allowed while the market is actually
        open -- not pre-open, not after close."""

        return self.is_market_open(now)

    def should_manage_existing_positions(self, now: datetime = None) -> bool:
        """Existing positions should still be watched/exited right up to
        (and, in the live loop, exactly at) close, even though no new
        trades are opened after hours."""

        return self.get_session_state(now) in (OPEN, CLOSED)
