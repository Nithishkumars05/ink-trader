from app.models.portfolio import Portfolio
from app.repositories.base_repository import BaseRepository


class PortfolioRepository(BaseRepository):

    def get_position(self, symbol):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.symbol == symbol,
                Portfolio.status == "OPEN"
            )
            .first()
        )

    def get_any_position(self, symbol):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.symbol == symbol
            )
            .order_by(
                Portfolio.id.desc()
            )
            .first()
        )

    def get_open_positions(self):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.status == "OPEN"
            )
            .all()
        )

    def get_closed_positions(self):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.status == "CLOSED"
            )
            .all()
        )

    def get_all_positions(self):

        return (
            self.db.query(Portfolio)
            .order_by(
                Portfolio.id.desc()
            )
            .all()
        )

    def get_total_investment(self):

        positions = self.get_open_positions()

        return sum(
            p.invested_amount
            for p in positions
        )

    def get_total_current_value(self):

        positions = self.get_open_positions()

        return sum(
            p.current_value
            for p in positions
        )

    def get_total_unrealized_profit(self):

        positions = self.get_open_positions()

        return sum(
            p.unrealized_profit
            for p in positions
        )

    def get_total_realized_profit(self):

        positions = self.get_closed_positions()

        return sum(
            p.realized_profit
            for p in positions
        )

    def get_open_position_count(self):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.status == "OPEN"
            )
            .count()
        )

    def get_closed_position_count(self):

        return (
            self.db.query(Portfolio)
            .filter(
                Portfolio.status == "CLOSED"
            )
            .count()
        )