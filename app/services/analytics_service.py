from app.repositories.trade_repository import TradeRepository


class AnalyticsService:

    def __init__(self, db):

        self.repository = TradeRepository(db)

    def get_statistics(self):

        trades = self.repository.get_trade_history()

        total_trades = len(trades)

        open_trades = [
            t for t in trades
            if t.status == "OPEN"
        ]

        closed_trades = [
            t for t in trades
            if t.status == "CLOSED"
        ]

        winning = [
            t for t in closed_trades
            if t.net_profit > 0
        ]

        losing = [
            t for t in closed_trades
            if t.net_profit <= 0
        ]

        gross_profit = sum(
            t.gross_profit
            for t in closed_trades
        )

        charges = sum(
            t.charges
            for t in closed_trades
        )

        net_profit = sum(
            t.net_profit
            for t in closed_trades
        )

        total_wins = len(winning)

        total_losses = len(losing)

        if total_trades > 0:

            win_rate = (
                total_wins
                / total_trades
            ) * 100

        else:

            win_rate = 0

        average_win = 0

        if total_wins > 0:

            average_win = (
                sum(
                    t.net_profit
                    for t in winning
                )
                / total_wins
            )

        average_loss = 0

        if total_losses > 0:

            average_loss = (
                sum(
                    abs(t.net_profit)
                    for t in losing
                )
                / total_losses
            )

        best_trade = None

        worst_trade = None

        if closed_trades:

            best_trade = max(
                closed_trades,
                key=lambda x: x.net_profit,
            )

            worst_trade = min(
                closed_trades,
                key=lambda x: x.net_profit,
            )

        return {

            "total_trades": total_trades,

            "open_trades": len(open_trades),

            "closed_trades": len(closed_trades),

            "wins": total_wins,

            "losses": total_losses,

            "win_rate": round(
                win_rate,
                2,
            ),

            "gross_profit": round(
                gross_profit,
                2,
            ),

            "charges": round(
                charges,
                2,
            ),

            "net_profit": round(
                net_profit,
                2,
            ),

            "average_win": round(
                average_win,
                2,
            ),

            "average_loss": round(
                average_loss,
                2,
            ),

            "best_trade": (
                best_trade.symbol
                if best_trade
                else "-"
            ),

            "best_trade_pnl": (
                round(best_trade.net_profit, 2)
                if best_trade
                else None
            ),

            "worst_trade": (
                worst_trade.symbol
                if worst_trade
                else "-"
            ),

            "worst_trade_pnl": (
                round(worst_trade.net_profit, 2)
                if worst_trade
                else None
            ),
        }