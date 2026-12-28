from app.config.settings import TRAILING_STOP_ENABLED, TRAILING_ACTIVATION_R, TRAILING_ATR_MULTIPLIER
from app.services.trade_service import TradeService
from app.services.portfolio_service import PortfolioService


class ExitService:

    def __init__(self, db):

        self.trade_service = TradeService(db)

        self.portfolio_service = PortfolioService(db)

    def update_trailing_stop(self, symbol, current_price, atr=None):
        """
        Ratchets the stop loss up once price has moved far enough in
        the trade's favour. Never lowers an existing trailing stop.
        Returns the effective stop loss to use for exit checks.
        """

        position = self.portfolio_service.repository.get_position(symbol)
        trade = self.trade_service.repository.get_open_trade(symbol)

        if position is None or trade is None:
            return None

        if current_price > (position.highest_price or 0):
            position.highest_price = current_price
            self.portfolio_service.repository.update()

        if not TRAILING_STOP_ENABLED:
            return trade.stop_loss

        entry_price = trade.entry_price
        original_risk = entry_price - trade.stop_loss

        if original_risk <= 0:
            return trade.stop_loss

        gain_in_r = (current_price - entry_price) / original_risk

        if gain_in_r < TRAILING_ACTIVATION_R:
            return trade.stop_loss

        # Trail behind the running high using ATR distance where
        # available, otherwise fall back to the original risk distance.
        trail_distance = (atr * TRAILING_ATR_MULTIPLIER) if atr else original_risk

        candidate_stop = (position.highest_price or current_price) - trail_distance

        new_stop = max(trade.stop_loss, round(candidate_stop, 2))

        if new_stop != trade.stop_loss:
            trade.stop_loss = new_stop
            trade.trailing_stop = new_stop
            self.trade_service.repository.update()

            position.trailing_stop = new_stop
            self.portfolio_service.repository.update()

        return trade.stop_loss

    def check_exit(self, symbol, current_price, atr=None):

        # ==================================
        # GET OPEN PORTFOLIO POSITION
        # ==================================

        position = (
            self.portfolio_service
            .repository
            .get_position(symbol)
        )

        if position is None:

            return None

        # ==================================
        # GET OPEN TRADE
        # ==================================

        trade = (
            self.trade_service
            .repository
            .get_open_trade(symbol)
        )

        # ==================================
        # DETERMINE ENTRY / TARGET / SL
        # ==================================

        if trade:

            entry_price = trade.entry_price

            target = trade.target

            stop_loss = self.update_trailing_stop(symbol, current_price, atr)

            if stop_loss is None:
                stop_loss = trade.stop_loss

        else:

            # fallback protection
            # if trade record missing

            entry_price = position.average_price

            stop_loss = (
                entry_price * 0.997
            )

            target = (
                entry_price * 1.006
            )

        # ==================================
        # TARGET HIT
        # ==================================

        if current_price >= target:

            net_profit = self._close(symbol, current_price, entry_price, position.quantity)

            return {

                "action": "SELL",

                "reason": "TARGET HIT",

                "price": current_price,

                "profit": net_profit,

            }

        # ==================================
        # STOP LOSS HIT (static or trailing)
        # ==================================

        if current_price <= stop_loss:

            reason = "TRAILING STOP HIT" if (trade and trade.trailing_stop) else "STOP LOSS HIT"

            net_profit = self._close(symbol, current_price, entry_price, position.quantity)

            return {

                "action": "SELL",

                "reason": reason,

                "price": current_price,

                "loss": net_profit,

            }

        return None

    def _close(self, symbol, exit_price, entry_price, quantity):
        """Close the trade (and the portfolio position) at the actual
        exit price and return the realized net profit/loss (after
        brokerage/STT/GST/stamp duty), so callers get one accurate
        number regardless of whether the exit was a target, a stop,
        or a trailing stop.

        Uses TradeService.sell()/PortfolioService.close_position() --
        the same paths PaperBroker uses on a manual SELL -- so there
        is exactly one place that computes realized P&L, not three.
        """

        trade = self.trade_service.sell(symbol, exit_price)

        self.portfolio_service.close_position(symbol, exit_price)

        if trade is not None:
            return trade.net_profit

        # Fallback: no Trade row existed (see "trade record missing"
        # branch above) -- report gross P&L since there is no risk
        # payload to compute charges from.
        return round((exit_price - entry_price) * quantity, 2)
