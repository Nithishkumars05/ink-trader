from app.utils.logger import app_logger


class ExecutionEngine:
    """
    Signal -> Decision -> [Execution Engine] -> Broker -> Order Management
    -> Portfolio Update

    Thin orchestration layer: it doesn't know or care whether the
    underlying broker is paper or live, it just turns an approved
    decision into an order and reports what happened.
    """

    def __init__(self, broker):
        self.broker = broker

    def execute_buy(self, symbol, signal, risk, reasons=None):

        order = self.broker.place_order(
            symbol=symbol,
            side="BUY",
            quantity=risk["quantity"],
            order_type="MARKET",
            stop_loss=risk["stop_loss"],
            target=risk["target"],
            risk=risk,
            signal=signal,
            reasons=reasons,
        )

        if order.status == "FILLED":
            app_logger.info(
                f"BUY filled: {symbol} qty={order.filled_quantity} "
                f"@ {order.filled_price}"
            )
        else:
            app_logger.warning(
                f"BUY not filled for {symbol}: {order.status} ({order.reason})"
            )

        return order

    def execute_sell(self, symbol, price, quantity=None):

        if quantity is None:
            positions = {p.symbol: p for p in self.broker.get_positions()}
            position = positions.get(symbol)
            quantity = position.quantity if position else 0

        order = self.broker.place_order(
            symbol=symbol,
            side="SELL",
            quantity=quantity,
            order_type="MARKET",
            limit_price=price,
        )

        if order.status == "FILLED":
            app_logger.info(
                f"SELL filled: {symbol} qty={order.filled_quantity} "
                f"@ {order.filled_price}"
            )
        else:
            app_logger.warning(
                f"SELL not filled for {symbol}: {order.status} ({order.reason})"
            )

        return order
