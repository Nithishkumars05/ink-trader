from app.config.settings import MIN_RISK_REWARD


class TradeQualityFilter:

    def validate(self, risk):

        if risk is None:
            return False

        # Explicit rejection from the advanced risk engine (HIGH risk
        # score or correlation breach) always wins first.
        if risk.get("approved") is False:
            return False

        # minimum reward after charges
        if risk["net_profit"] <= 0:
            return False

        # minimum risk reward
        if risk["risk_reward"] < MIN_RISK_REWARD:
            return False

        return True
