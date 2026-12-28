from app.config.trading import RISK_PERCENT
from app.config.settings import STT_RATE_INTRADAY, STAMP_DUTY_RATE


class RiskEngine:

    def __init__(self, capital):

        self.capital = capital

    # =====================================================
    # POSITION SIZING
    # =====================================================

    def calculate(self, row):

        entry = row["Close"]
        atr = row["ATR"]

        if atr <= 0:
            return None

        # ATR Based Stop Loss
        stop_loss = entry - (atr * 2)

        risk_per_share = entry - stop_loss

        if risk_per_share <= 0:
            return None

        # Maximum money willing to lose
        max_loss = (
            self.capital
            * RISK_PERCENT
            / 100
        )

        # Position Size
        quantity = int(
            max_loss / risk_per_share
        )

        if quantity <= 0:
            quantity = 1

        # Capital Check
        required_capital = (
            entry * quantity
        )

        if required_capital > self.capital:

            quantity = int(
                self.capital / entry
            )

            if quantity <= 0:
                return None

        # Recalculate Required Capital
        required_capital = (
            entry * quantity
        )

        # Risk
        risk = (
            entry - stop_loss
        )

        # 2:1 Reward
        target = (
            entry + (risk * 2)
        )

        gross_profit = (
            target - entry
        ) * quantity

        gross_loss = (
            entry - stop_loss
        ) * quantity

        charges = self.calculate_charges(
            entry,
            target,
            quantity
        )

        net_profit = (
            gross_profit - charges
        )

        risk_reward = (
            (target - entry)
            /
            (entry - stop_loss)
        )

        return {

            "capital": round(
                self.capital,
                2
            ),

            "risk_amount": round(
                max_loss,
                2
            ),

            "entry": round(
                entry,
                2
            ),

            "stop_loss": round(
                stop_loss,
                2
            ),

            "target": round(
                target,
                2
            ),

            "quantity": quantity,

            "required_capital": round(
                required_capital,
                2
            ),

            "gross_profit": round(
                gross_profit,
                2
            ),

            "gross_loss": round(
                gross_loss,
                2
            ),

            "charges": round(
                charges,
                2
            ),

            "net_profit": round(
                net_profit,
                2
            ),

            "risk_reward": round(
                risk_reward,
                2
            )

        }

    # =====================================================
    # BROKERAGE CALCULATION
    # =====================================================

    @staticmethod
    def calculate_charges(
        buy_price,
        sell_price,
        quantity,
    ):

        turnover = (
            buy_price +
            sell_price
        ) * quantity

        brokerage = 20

        exchange = (
            turnover * 0.0000345
        )

        sebi = (
            turnover * 0.000001
        )

        # STT (Securities Transaction Tax) - intraday equity is
        # charged only on the sell-side turnover.
        stt = (
            sell_price * quantity * STT_RATE_INTRADAY
        )

        # Stamp duty - intraday equity, buy-side only.
        stamp_duty = (
            buy_price * quantity * STAMP_DUTY_RATE
        )

        gst = (
            brokerage +
            exchange +
            sebi
        ) * 0.18

        return (
            brokerage +
            exchange +
            sebi +
            stt +
            stamp_duty +
            gst
        )