"""
Regression tests for two bugs found and fixed in this pass:

1. Trade net_profit/gross_profit/charges used to stay frozen at the
   entry-time *projected* values (based on the planned target) and
   were never recalculated from the actual exit price. That silently
   corrupted the trade journal and broke the daily-loss-limit check.

2. Portfolio.symbol had a UNIQUE constraint, so re-trading any symbol
   a second time after its first position closed crashed the whole
   app with an IntegrityError -- a serious bug for an intraday system
   where the same symbol is expected to be opened and closed
   repeatedly across sessions.
"""

from app.database.database import Base, engine, SessionLocal

import app.models.trade      # noqa: F401
import app.models.portfolio  # noqa: F401

from app.models.trade import Trade
from app.models.portfolio import Portfolio
from app.services.trade_service import TradeService
from app.services.portfolio_service import PortfolioService
from app.services.exit_service import ExitService


def _fresh_db():
    Base.metadata.create_all(bind=engine)
    return SessionLocal()


def _cleanup(db, symbol):
    db.query(Trade).filter_by(symbol=symbol).delete()
    db.query(Portfolio).filter_by(symbol=symbol).delete()
    db.commit()


def test_sell_recomputes_net_profit_from_actual_exit_price():
    db = _fresh_db()
    symbol = "PYTESTLIFECYCLE.NS"
    _cleanup(db, symbol)

    trade_service = TradeService(db)

    signal = {"signal": "BUY", "score": 80}
    # Entry-time projection (based on the *planned* target) is
    # deliberately very different from what actually happens below,
    # so a stale/frozen value is easy to catch.
    risk = {
        "entry": 100.0, "stop_loss": 98.0, "target": 110.0, "quantity": 10,
        "gross_profit": 100.0, "charges": 5.0, "net_profit": 95.0,
    }

    trade_service.buy(symbol, signal, risk)

    # Exits far short of the planned target, at a real loss.
    closed = trade_service.sell(symbol, 97.0)

    assert closed is not None
    # Gross P&L must reflect the ACTUAL exit (97.0), not the
    # projected target (110.0): (97 - 100) * 10 = -30.
    assert closed.gross_profit == -30.0
    # Charges must be recomputed for the real trade, not left at the
    # entry-time estimate of 5.0.
    assert closed.charges != 5.0
    assert closed.charges > 0
    # Net profit must be negative (a real loss), not the frozen
    # positive entry-time projection of 95.0.
    assert closed.net_profit < 0
    assert closed.net_profit == round(closed.gross_profit - closed.charges, 2)
    assert closed.status == "CLOSED"

    _cleanup(db, symbol)
    db.close()


def test_exit_service_closes_with_accurate_net_pnl():
    db = _fresh_db()
    symbol = "PYTESTEXITSVC.NS"
    _cleanup(db, symbol)

    trade_service = TradeService(db)
    portfolio_service = PortfolioService(db)
    exit_service = ExitService(db)

    signal = {"signal": "BUY", "score": 80}
    risk = {
        "entry": 50.0, "stop_loss": 48.0, "target": 60.0, "quantity": 20,
        "gross_profit": 200.0, "charges": 8.0, "net_profit": 192.0,
    }

    trade_service.buy(symbol, signal, risk)
    portfolio_service.add_position(symbol, risk)

    # Price falls straight through the stop loss.
    exit_signal = exit_service.check_exit(symbol, 47.0, atr=1.0)

    assert exit_signal is not None
    assert exit_signal["action"] == "SELL"
    assert exit_signal["reason"] == "STOP LOSS HIT"
    # Real loss: (47 - 50) * 20 = -60 gross, minus charges -> more
    # negative than the entry-time projection of +192.0.
    assert exit_signal["loss"] < 0

    trade = trade_service.repository.get_trade_history()
    trade = [t for t in trade if t.symbol == symbol][0]
    assert trade.status == "CLOSED"
    assert trade.net_profit == exit_signal["loss"]

    position = portfolio_service.repository.get_position(symbol)
    assert position is None or position.status == "CLOSED"

    _cleanup(db, symbol)
    db.close()


def test_symbol_can_be_reopened_after_closing_without_crashing():
    """Regression test for the Portfolio.symbol UNIQUE constraint bug:
    a symbol used to be tradeable exactly once, ever."""

    db = _fresh_db()
    symbol = "PYTESTREOPEN.NS"
    _cleanup(db, symbol)

    portfolio_service = PortfolioService(db)
    risk = {"entry": 100.0, "quantity": 10, "stop_loss": 98, "target": 104}

    first = portfolio_service.add_position(symbol, risk)
    assert first.status == "OPEN"

    portfolio_service.close_position(symbol, 104.0)
    closed = portfolio_service.repository.get_position(symbol)
    assert closed is None  # get_position only returns OPEN positions

    # This used to raise sqlalchemy.exc.IntegrityError: UNIQUE
    # constraint failed: portfolio.symbol
    second = portfolio_service.add_position(symbol, risk)
    assert second.status == "OPEN"
    assert second.symbol == symbol

    portfolio_service.close_position(symbol, 106.0)

    _cleanup(db, symbol)
    db.close()
