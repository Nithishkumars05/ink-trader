from app.config.risk_limits import (
    MAX_TRADES_PER_DAY,
    MAX_DAILY_LOSS,
    MAX_DAILY_LOSS_PERCENT,
    MAX_OPEN_POSITIONS,
)


class TradingLimits:

    def __init__(self, capital=None):

        self.max_trades_per_day = MAX_TRADES_PER_DAY

        self.max_daily_loss = MAX_DAILY_LOSS

        self.max_daily_loss_percent = MAX_DAILY_LOSS_PERCENT

        self.max_open_positions = MAX_OPEN_POSITIONS

        self.capital = capital

    # ==========================================
    # Daily Trade Limit
    # ==========================================

    def check_trade_limit(self, today_trades):

        return today_trades < self.max_trades_per_day

    # ==========================================
    # Daily Loss Limit
    # Whichever limit (absolute rupee value or % of capital) is
    # tighter wins, so a small account is still protected in
    # percentage terms even if the absolute cap is set loosely.
    # ==========================================

    def check_loss_limit(self, daily_loss):

        if daily_loss >= self.max_daily_loss:
            return False

        if self.capital:
            percent_limit = self.capital * self.max_daily_loss_percent / 100
            if daily_loss >= percent_limit:
                return False

        return True

    # ==========================================
    # Open Position Limit
    # ==========================================

    def check_open_position_limit(self, open_positions):

        return open_positions < self.max_open_positions
