from app.models.portfolio import Portfolio
from app.repositories.portfolio_repository import PortfolioRepository
from app.risk.risk_engine import RiskEngine


class PortfolioService:

    def __init__(self, db):

        self.repository = PortfolioRepository(db)

    # ==========================================
    # ADD POSITION
    # ==========================================

    def add_position(self, symbol, risk):

        position = self.repository.get_position(symbol)

        if position:
            return position

        investment = (
            risk["entry"]
            * risk["quantity"]
        )

        portfolio = Portfolio(
            symbol=symbol,
            quantity=risk["quantity"],
            average_price=risk["entry"],
            invested_amount=investment,
            current_price=risk["entry"],
            current_value=investment,
            unrealized_profit=0,
            realized_profit=0,
            status="OPEN",
        )

        return self.repository.add(portfolio)

    # ==========================================
    # UPDATE LIVE PRICE
    # ==========================================

    def update_price(self, symbol, current_price):

        position = self.repository.get_position(symbol)

        if position is None:
            return

        position.current_price = current_price

        position.current_value = (
            current_price
            * position.quantity
        )

        position.unrealized_profit = (
            position.current_value
            - position.invested_amount
        )

        self.repository.update()

    # ==========================================
    # CLOSE POSITION
    # ==========================================

    def close_position(self, symbol, exit_price):

        position = self.repository.get_position(symbol)

        if position is None:
            return None

        position.current_price = exit_price

        position.current_value = (
            exit_price
            * position.quantity
        )

        gross_profit = (
            position.current_value
            - position.invested_amount
        )

        # Available capital is starting_capital - invested + realized
        # profit (see CapitalService), so realized_profit here must be
        # net of round-trip charges -- otherwise available capital is
        # silently overstated by the brokerage/STT/GST/stamp duty on
        # every closed trade.
        charges = RiskEngine.calculate_charges(
            position.average_price,
            exit_price,
            position.quantity,
        )

        position.realized_profit = round(gross_profit - charges, 2)

        position.unrealized_profit = 0

        position.status = "CLOSED"

        self.repository.update()

        return position

    # ==========================================
    # SUMMARY
    # ==========================================

    def get_summary(self):

        return {

            "open_positions":
                len(
                    self.repository.get_open_positions()
                ),

            "invested":
                round(
                    self.repository.get_total_investment(),
                    2,
                ),

            "current_value":
                round(
                    self.repository.get_total_current_value(),
                    2,
                ),

            "unrealized_profit":
                round(
                    self.repository.get_total_unrealized_profit(),
                    2,
                ),
        }

    # ==========================================
    # HELPERS
    # ==========================================

    def get_open_positions(self):

        return self.repository.get_open_positions()

    def get_all_positions(self):

        return self.repository.get_all_positions()