from datetime import date, datetime

from app.market.session_manager import SessionManager


def test_weekend_is_not_a_trading_day():
    sm = SessionManager()
    saturday = date(2026, 8, 8)  # confirmed Saturday
    assert sm.is_trading_day(saturday) is False


def test_configured_holiday_is_not_a_trading_day():
    sm = SessionManager(holidays={date(2026, 8, 15)})
    assert sm.is_trading_day(date(2026, 8, 15)) is False


def test_weekday_non_holiday_is_a_trading_day():
    sm = SessionManager(holidays=set())
    monday = date(2026, 8, 3)
    assert sm.is_trading_day(monday) is True


def test_session_state_before_open_is_pre_open():
    sm = SessionManager(holidays=set())
    dt = datetime(2026, 8, 3, 8, 0)  # Monday, 8:00 AM
    assert sm.get_session_state(dt) == "PRE_OPEN"


def test_session_state_during_hours_is_open():
    sm = SessionManager(holidays=set())
    dt = datetime(2026, 8, 3, 12, 0)
    assert sm.get_session_state(dt) == "OPEN"


def test_session_state_after_close_is_closed():
    sm = SessionManager(holidays=set())
    dt = datetime(2026, 8, 3, 16, 0)
    assert sm.get_session_state(dt) == "CLOSED"


def test_can_enter_new_trades_false_after_close():
    sm = SessionManager(holidays=set())
    dt = datetime(2026, 8, 3, 16, 0)
    assert sm.can_enter_new_trades(dt) is False
    assert sm.should_manage_existing_positions(dt) is True
