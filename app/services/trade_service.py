from datetime import date, datetime, timezone

from sqlalchemy import func

from app.models.trade import Trade
from app.repositories.trade_repository import TradeRepository
from app.risk.risk_engine import RiskEngine


class TradeService:

    def __init__(self, db):
        self.db = db
        self.repository = TradeRepository(db)

    # =====================================================
    # BUY
    # =====================================================

    def buy(self, symbol, signal, risk, reasons=None):

        existing = self.repository.get_open_trade(symbol)

        if existing:
            return None

        reasons_text = "; ".join(reasons) if reasons else None

        trade = Trade(
            symbol=symbol,
            action="BUY",
            quantity=risk["quantity"],
            entry_price=risk["entry"],
            stop_loss=risk["stop_loss"],
            target=risk["target"],
            gross_profit=risk["gross_profit"],
            charges=risk["charges"],
            net_profit=risk["net_profit"],
            status="OPEN",
            decision=signal["signal"],
            confidence=signal["score"],
            reasons=reasons_text,
        )

        self.repository.add(trade)

        return trade

    # =====================================================
    # SELL
    # =====================================================

    def sell(self, symbol, exit_price):

        trade = self.repository.get_open_trade(symbol)

        if trade is None:
            return None

        # Recompute the ACTUAL outcome from the real exit price. Until
        # this fix, gross_profit/charges/net_profit stayed frozen at
        # the entry-time *projected* values (based on the planned
        # target), which silently broke the trade journal and the
        # daily-loss-limit check (which reads net_profit to decide
        # whether trading should stop for the day).
        gross_profit = (exit_price - trade.entry_price) * trade.quantity

        charges = RiskEngine.calculate_charges(
            trade.entry_price,
            exit_price,
            trade.quantity,
        )

        net_profit = gross_profit - charges

        trade.exit_price = exit_price
        trade.gross_profit = round(gross_profit, 2)
        trade.charges = round(charges, 2)
        trade.net_profit = round(net_profit, 2)
        trade.status = "CLOSED"
        trade.closed_at = datetime.now(timezone.utc)

        self.repository.update()

        return trade

    # =====================================================
    # DASHBOARD HELPERS
    # =====================================================

    def get_open_trade_count(self):

        return (
            self.db.query(Trade)
            .filter(Trade.status == "OPEN")
            .count()
        )

    def get_today_loss(self):

        trades = (
            self.db.query(Trade)
            .filter(
                Trade.status == "CLOSED",
                func.date(Trade.closed_at) == date.today(),
            )
            .all()
        )

        loss = 0

        for trade in trades:

            if trade.net_profit < 0:
                loss += abs(trade.net_profit)

        return round(loss, 2)