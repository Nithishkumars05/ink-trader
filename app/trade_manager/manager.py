from app.trade_manager.cooldown import CooldownManager
from app.trade_manager.limits import TradingLimits


class TradeManager:

    def __init__(self, capital=0):

        self.cooldown = CooldownManager()

        self.limits = TradingLimits(capital=capital)

    def update_capital(self, capital):
        self.limits.capital = capital

    def approve_trade(
        self,
        open_trades=0,
        daily_loss=0.0,
        open_positions=0,
        last_exit_time=None,
    ):

        # ==========================================
        # Maximum Trades Per Day
        # ==========================================

        if not self.limits.check_trade_limit(open_trades):

            return {
                "approved": False,
                "reason": "Maximum daily trade limit reached",
            }

        # ==========================================
        # Daily Loss Protection
        # ==========================================

        if not self.limits.check_loss_limit(daily_loss):

            return {
                "approved": False,
                "reason": "Daily loss limit reached",
            }

        # ==========================================
        # Maximum Open Positions
        # ==========================================

        if not self.limits.check_open_position_limit(open_positions):

            return {
                "approved": False,
                "reason": "Maximum open positions reached",
            }

        # ==========================================
        # Cooldown
        # ==========================================

        if not self.cooldown.allowed(last_exit_time):

            return {
                "approved": False,
                "reason": "Cooldown active",
            }

        # ==========================================
        # Approved
        # ==========================================

        return {
            "approved": True,
            "reason": "Trade approved",
        }
