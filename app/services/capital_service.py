from app.config.settings import STARTING_CAPITAL
from app.services.portfolio_service import PortfolioService


class CapitalService:
    """
    Available capital = starting capital
                         - money currently locked in open positions
                         + realized profit/loss booked from closed positions

    This is recalculated on every scan cycle (see Application.scan)
    so position sizing always reflects capital that is actually free,
    not a stale snapshot taken at startup.
    """

    def __init__(self, db):
        self.portfolio = PortfolioService(db)

    def get_available_capital(self):

        summary = self.portfolio.get_summary()

        invested = summary["invested"]

        realized_profit = self.portfolio.repository.get_total_realized_profit()

        available = STARTING_CAPITAL - invested + realized_profit

        # Never let a bad day push "available capital" below zero and
        # start producing nonsensical (negative) position sizes.
        return round(max(available, 0.0), 2)
