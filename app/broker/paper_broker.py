from datetime import datetime

from app.broker.broker_interface import BrokerInterface
from app.broker.order import Order
from app.services.trade_service import TradeService
from app.services.portfolio_service import PortfolioService


class PaperBroker(BrokerInterface):
    """
    Simulated execution. Orders fill immediately at the supplied
    price (no real order book), but every fill is written through the
    same TradeService/PortfolioService used by the rest of the app,
    so paper trades are real rows in trades.db, not fake data.

    Order objects themselves (the order-management layer) live in
    memory for the process's lifetime -- the durable record of what
    actually happened is the Trade/Portfolio tables.
    """

    def __init__(self, db, capital_service):
        self.trade_service = TradeService(db)
        self.portfolio_service = PortfolioService(db)
        self.capital_service = capital_service
        self._orders = {}

    def place_order(
        self,
        symbol,
        side,
        quantity,
        order_type="MARKET",
        limit_price=None,
        stop_loss=None,
        target=None,
        risk=None,
        signal=None,
        reasons=None,
    ):
        order = Order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            order_type=order_type,
            limit_price=limit_price,
            stop_loss=stop_loss,
            target=target,
        )

        self._orders[order.order_id] = order

        if side == "BUY":

            if risk is None or signal is None:
                order.status = "REJECTED"
                order.reason = "Missing risk/signal payload for paper BUY"
                return self._finalize(order)

            trade = self.trade_service.buy(symbol, signal, risk, reasons=reasons)

            if trade is None:
                order.status = "REJECTED"
                order.reason = "Position already open for this symbol"
                return self._finalize(order)

            try:
                self.portfolio_service.add_position(symbol, risk)
            except Exception as exc:
                # The Trade row above already committed. If the
                # position insert then fails, we'd otherwise be left
                # with an OPEN trade that PortfolioMonitor never sees
                # (it only walks the Portfolio table) -- an orphaned
                # position nobody is watching for stop-loss/target.
                # Roll the trade back and reject cleanly instead.
                self.trade_service.repository.delete(trade)
                order.status = "REJECTED"
                order.reason = f"Failed to open position: {exc}"
                return self._finalize(order)

            order.status = "FILLED"
            order.filled_price = risk["entry"]
            order.filled_quantity = risk["quantity"]

        elif side == "SELL":

            fill_price = limit_price

            if fill_price is None:
                order.status = "REJECTED"
                order.reason = "No fill price supplied for paper SELL"
                return self._finalize(order)

            trade = self.trade_service.sell(symbol, fill_price)
            self.portfolio_service.close_position(symbol, fill_price)

            if trade is None:
                order.status = "REJECTED"
                order.reason = "No open trade found for this symbol"
                return self._finalize(order)

            order.status = "FILLED"
            order.filled_price = fill_price
            order.filled_quantity = quantity

        else:
            order.status = "REJECTED"
            order.reason = f"Unknown order side: {side}"

        return self._finalize(order)

    def modify_order(self, order_id, **changes):

        order = self._orders.get(order_id)

        if order is None:
            return None

        if order.status != "PENDING":
            # Paper orders fill synchronously, so by the time you could
            # call modify_order() it has already settled.
            return order

        for key, value in changes.items():
            if hasattr(order, key):
                setattr(order, key, value)

        return self._finalize(order)

    def cancel_order(self, order_id):

        order = self._orders.get(order_id)

        if order is None:
            return None

        if order.status == "FILLED":
            return order

        order.status = "CANCELLED"

        return self._finalize(order)

    def get_order_status(self, order_id):
        return self._orders.get(order_id)

    def get_positions(self):
        return self.portfolio_service.get_open_positions()

    def get_balance(self):
        return self.capital_service.get_available_capital()

    @staticmethod
    def _finalize(order):
        order.updated_at = datetime.now()
        return order
