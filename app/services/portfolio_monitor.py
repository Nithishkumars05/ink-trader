from app.services.portfolio_service import PortfolioService
from app.services.exit_service import ExitService
from app.providers.yahoo_provider import YahooProvider
from app.utils.logger import app_logger
from app.utils.helpers import format_currency


class PortfolioMonitor:
    """
    Refreshes live prices for every open position and checks each one
    against its stop loss / trailing stop / target.

    Crucially this runs for *every* open position, not just the
    symbols that happen to pass today's pre-filter/watchlist scan --
    otherwise a position could silently blow through its stop loss on
    a day it gets filtered out of the scan list.
    """

    def __init__(self, db):

        self.portfolio_service = PortfolioService(db)

        self.exit_service = ExitService(db)

        self.provider = YahooProvider()

    def update_positions(self):
        """Refresh prices and evaluate exits for all open positions.
        Returns a list of exit signals that were triggered this pass."""

        exit_signals = []

        positions = (
            self.portfolio_service
            .repository
            .get_open_positions()
        )

        for position in positions:

            history = self.provider.get_history(
                position.symbol,
                period="1d",
                interval="5m"
            )

            if history.empty:
                app_logger.warning(
                    f"No price data for open position {position.symbol}; "
                    "skipping this cycle's exit check."
                )
                continue

            current_price = float(history.iloc[-1]["Close"])

            self.portfolio_service.update_price(
                position.symbol,
                current_price
            )

            print(
                f"Position Update: {position.symbol:<15} "
                f"Entry {format_currency(position.average_price):<12} "
                f"Current {format_currency(current_price):<12} "
                f"P/L {format_currency(position.unrealized_profit)}"
            )

            exit_signal = self.exit_service.check_exit(
                position.symbol,
                current_price,
            )

            if exit_signal:
                exit_signal["symbol"] = position.symbol
                exit_signals.append(exit_signal)

        return exit_signals
