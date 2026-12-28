"""
Backtesting foundation (realistic pass).

Reuses the same building blocks as live trading (IndicatorEngine ->
StrategyManager -> AdvancedRiskEngine sizing/charges -> TradeQualityFilter)
so a strategy that looks good in a backtest reflects what the live
scanner would actually have done.

Realism added on top of the original MVP backtester:
- Brokerage + STT + exchange + SEBI + GST charges (via RiskEngine,
  same formula used live).
- Slippage: fills are worse than the signal price by SLIPPAGE_PERCENT,
  in the trader's disfavour on both entry and exit.
- Order delay: a signal on bar i fills at bar i+1's Open (not
  instantly at bar i's Close), approximating real execution lag.
- Partial fills: with PARTIAL_FILL_PROBABILITY, a fraction of the
  intended quantity fills instead of the full size.

Scope still intentionally bounded for an MVP-plus foundation:
- Single symbol per run.
- One position open at a time.
- No order-book depth / market-impact model beyond the flat slippage
  percentage above.
- Market condition (used to pick a strategy) is approximated per-bar
  from the stock's own EMA9/EMA21 relationship, since a single-symbol
  backtest has no NIFTY/BANKNIFTY index history to compute the real
  market condition live trading uses.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np

from app.config.settings import (
    BID_ASK_SPREAD_PERCENT,
    ORDER_DELAY_SECONDS,
    PARTIAL_FILL_PROBABILITY,
    SLIPPAGE_PERCENT,
    STOP_LOSS_SLIPPAGE_PERCENT,
)
from app.indicators.engine import IndicatorEngine
from app.risk.risk_engine import RiskEngine
from app.risk.trade_filter import TradeQualityFilter
from app.strategy.strategy_manager import StrategyManager


@dataclass
class BacktestTrade:
    symbol: str
    signal_time: object
    entry_time: object
    entry_price: float
    stop_loss: float
    target: float
    intended_quantity: int
    quantity: int
    exit_time: object = None
    exit_price: float = None
    exit_reason: str = None
    charges: float = 0.0
    net_profit: float = 0.0
    strategy: str = None
    partial_fill: bool = False


@dataclass
class BacktestResult:
    symbol: str
    starting_capital: float
    trades: list = field(default_factory=list)
    equity_curve: list = field(default_factory=list)
    final_capital: float = None

    def report(self):
        closed = [t for t in self.trades if t.exit_price is not None]

        total_trades = len(closed)
        wins = [t for t in closed if t.net_profit > 0]
        losses = [t for t in closed if t.net_profit <= 0]

        gross_win = sum(t.net_profit for t in wins)
        gross_loss = abs(sum(t.net_profit for t in losses))

        win_rate = (len(wins) / total_trades * 100) if total_trades else 0.0

        profit_factor = (
            round(gross_win / gross_loss, 2) if gross_loss > 0 else
            (float("inf") if gross_win > 0 else 0.0)
        )

        net_profit = sum(t.net_profit for t in closed)
        final_capital = self.final_capital if self.final_capital is not None else (
            self.starting_capital + net_profit
        )

        total_return_pct = (
            (final_capital - self.starting_capital) / self.starting_capital * 100
            if self.starting_capital else 0.0
        )

        max_dd = self._max_drawdown()

        return {
            "symbol": self.symbol,
            "total_trades": total_trades,
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate_pct": round(win_rate, 2),
            "starting_capital": round(self.starting_capital, 2),
            "final_capital": round(final_capital, 2),
            "net_profit": round(net_profit, 2),
            "total_return_pct": round(total_return_pct, 2),
            "cagr_pct": self._cagr(closed, final_capital),
            "gross_profit": round(gross_win, 2),
            "gross_loss": round(gross_loss, 2),
            "profit_factor": profit_factor,
            "average_win": round(gross_win / len(wins), 2) if wins else 0.0,
            "average_loss": round(-gross_loss / len(losses), 2) if losses else 0.0,
            "largest_winner": round(max((t.net_profit for t in wins), default=0.0), 2),
            "largest_loser": round(min((t.net_profit for t in losses), default=0.0), 2),
            "max_drawdown": round(max_dd, 2),
            "recovery_factor": round(net_profit / max_dd, 2) if max_dd > 0 else None,
            "max_consecutive_wins": self._max_streak(closed, lambda t: t.net_profit > 0),
            "max_consecutive_losses": self._max_streak(closed, lambda t: t.net_profit <= 0),
            "average_holding_time_minutes": self._average_holding_minutes(closed),
            "sharpe_ratio": self._sharpe_ratio(closed),
            "monthly_performance": self._monthly_performance(closed),
        }

    def _cagr(self, closed, final_capital):
        if not closed or self.starting_capital <= 0 or final_capital <= 0:
            return None

        start = closed[0].entry_time
        end = closed[-1].exit_time

        try:
            days = (end - start).days
        except Exception:
            return None

        if days <= 0:
            return None

        years = days / 365.25

        # Annualizing a return over a very short window produces a
        # meaningless, often absurd figure (e.g. a 5-day 2% gain
        # "annualizes" to millions of percent). Require at least a
        # month of span before reporting a CAGR at all.
        if years < (30 / 365.25):
            return None

        cagr = (final_capital / self.starting_capital) ** (1 / years) - 1

        return round(cagr * 100, 2)

    def _max_drawdown(self):
        if not self.equity_curve:
            return 0.0

        peak = self.equity_curve[0]
        max_dd = 0.0

        for value in self.equity_curve:
            peak = max(peak, value)
            drawdown = peak - value
            max_dd = max(max_dd, drawdown)

        return max_dd

    @staticmethod
    def _max_streak(closed, predicate):
        streak = 0
        worst = 0

        for trade in closed:
            if predicate(trade):
                streak += 1
                worst = max(worst, streak)
            else:
                streak = 0

        return worst

    @staticmethod
    def _average_holding_minutes(closed):
        if not closed:
            return None

        durations = []
        for t in closed:
            try:
                delta = (t.exit_time - t.entry_time).total_seconds() / 60
                durations.append(delta)
            except Exception:
                continue

        if not durations:
            return None

        return round(sum(durations) / len(durations), 1)

    @staticmethod
    def _monthly_performance(closed):
        """Net profit grouped by the calendar month each trade closed."""

        monthly = {}

        for t in closed:
            try:
                key = t.exit_time.strftime("%Y-%m")
            except Exception:
                continue

            monthly[key] = round(monthly.get(key, 0.0) + t.net_profit, 2)

        return dict(sorted(monthly.items()))

    def daily_equity_curve(self):
        """End-of-day capital, derived from each day's last closed trade."""

        closed = [t for t in self.trades if t.exit_price is not None]

        if not closed:
            return []

        running = self.starting_capital
        by_day = {}

        for t in closed:
            running += t.net_profit
            try:
                day = t.exit_time.strftime("%Y-%m-%d")
            except Exception:
                continue
            by_day[day] = running

        return [{"date": d, "capital": round(c, 2)} for d, c in sorted(by_day.items())]

    def to_json(self, path):
        import json

        payload = {
            "report": self.report(),
            "daily_equity_curve": self.daily_equity_curve(),
            "trades": [
                {
                    "symbol": t.symbol,
                    "strategy": t.strategy,
                    "entry_time": str(t.entry_time),
                    "entry_price": t.entry_price,
                    "exit_time": str(t.exit_time) if t.exit_time else None,
                    "exit_price": t.exit_price,
                    "exit_reason": t.exit_reason,
                    "quantity": t.quantity,
                    "intended_quantity": t.intended_quantity,
                    "partial_fill": t.partial_fill,
                    "charges": t.charges,
                    "net_profit": t.net_profit,
                }
                for t in self.trades
            ],
        }

        with open(path, "w") as f:
            json.dump(payload, f, indent=2, default=str)

    def to_csv(self, path):
        import csv

        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "symbol", "strategy", "entry_time", "entry_price", "exit_time",
                "exit_price", "exit_reason", "quantity", "intended_quantity",
                "partial_fill", "charges", "net_profit",
            ])
            for t in self.trades:
                writer.writerow([
                    t.symbol, t.strategy, t.entry_time, t.entry_price, t.exit_time,
                    t.exit_price, t.exit_reason, t.quantity, t.intended_quantity,
                    t.partial_fill, t.charges, t.net_profit,
                ])

    def _sharpe_ratio(self, closed):
        """
        A simplified *per-trade* Sharpe ratio (mean / stdev of each
        trade's return on starting capital, scaled by sqrt(N)) --
        not a true annualized daily-return Sharpe, since a
        single-symbol event-driven backtest doesn't produce a clean
        daily equity series. Useful for relative comparison between
        runs of this same backtester, not as an industry-standard
        annualized figure.
        """

        if len(closed) < 2 or self.starting_capital <= 0:
            return None

        returns = [t.net_profit / self.starting_capital for t in closed]

        mean = float(np.mean(returns))
        std = float(np.std(returns, ddof=1))

        if std == 0:
            return None

        sharpe = (mean / std) * (len(returns) ** 0.5)

        return round(sharpe, 2)


class BacktestEngine:

    def __init__(self, starting_capital: float, min_score: int = 60, seed: int = None):
        self.starting_capital = starting_capital
        self.min_score = min_score

        self.indicator_engine = IndicatorEngine()
        self.strategy_manager = StrategyManager()
        self.trade_filter = TradeQualityFilter()

        self._rng = random.Random(seed)

        # ORDER_DELAY_SECONDS is conceptual at 5m/15m bar resolution --
        # any positive value means "fill on the next bar", modeling
        # execution lag structurally rather than literally in seconds.
        self.simulate_order_delay = ORDER_DELAY_SECONDS > 0

    def run(self, symbol: str, history) -> BacktestResult:

        result = BacktestResult(symbol=symbol, starting_capital=self.starting_capital)

        indicators_df = self.indicator_engine.calculate_series(history)

        if indicators_df is None:
            return result

        capital = self.starting_capital

        open_trade = None
        pending_signal = None  # (row, timestamp, strategy_name) waiting for next-bar fill

        risk_engine = RiskEngine(capital)

        rows = list(indicators_df.iterrows())

        for idx, (timestamp, row) in enumerate(rows):

            if row[["EMA9", "EMA21", "RSI", "MACD", "ATR", "VWAP", "RVOL"]].isna().any():
                continue

            # =====================================================
            # FILL A PENDING ENTRY (order-delay simulation)
            # =====================================================

            if pending_signal is not None and open_trade is None:

                signal_row, signal_time, strategy_name = pending_signal
                pending_signal = None

                fill_price = self._with_slippage(row["Open"], worse_for="BUY")

                risk = risk_engine.calculate(signal_row)

                if risk is not None and self.trade_filter.validate(risk):

                    quantity, partial = self._apply_partial_fill(risk["quantity"])

                    if quantity > 0:
                        open_trade = BacktestTrade(
                            symbol=symbol,
                            signal_time=signal_time,
                            entry_time=timestamp,
                            entry_price=round(fill_price, 2),
                            stop_loss=risk["stop_loss"],
                            target=risk["target"],
                            intended_quantity=risk["quantity"],
                            quantity=quantity,
                            strategy=strategy_name,
                            partial_fill=partial,
                        )

                continue

            # =====================================================
            # MANAGE OPEN POSITION
            # =====================================================

            if open_trade is not None:

                exit_price = None
                exit_reason = None

                if row["Low"] <= open_trade.stop_loss:
                    exit_price = self._with_slippage(
                        open_trade.stop_loss, worse_for="SELL", stop_loss=True
                    )
                    exit_reason = "STOP LOSS"

                elif row["High"] >= open_trade.target:
                    exit_price = self._with_slippage(
                        open_trade.target, worse_for="SELL", stop_loss=False
                    )
                    exit_reason = "TARGET"

                if exit_price is not None:

                    charges = risk_engine.calculate_charges(
                        open_trade.entry_price,
                        exit_price,
                        open_trade.quantity,
                    )

                    gross = (exit_price - open_trade.entry_price) * open_trade.quantity
                    net = gross - charges

                    open_trade.exit_time = timestamp
                    open_trade.exit_price = round(exit_price, 2)
                    open_trade.exit_reason = exit_reason
                    open_trade.charges = round(charges, 2)
                    open_trade.net_profit = round(net, 2)

                    capital += net

                    result.trades.append(open_trade)
                    result.equity_curve.append(capital)

                    open_trade = None
                    risk_engine.capital = capital

                continue

            # =====================================================
            # LOOK FOR A NEW ENTRY
            # =====================================================

            if idx == len(rows) - 1:
                continue  # no next bar left to fill on

            market_condition = self._proxy_market_condition(row)

            signal = self.strategy_manager.generate(row, market_condition=market_condition)

            if signal is None or signal["score"] < self.min_score:
                continue

            if signal["signal"] not in ("BUY", "STRONG BUY"):
                continue

            pending_signal = (row, timestamp, signal.get("strategy", "TREND_FOLLOWING"))

        result.final_capital = capital

        return result

    # =====================================================
    # HELPERS
    # =====================================================

    @staticmethod
    def _proxy_market_condition(row):
        """No index history in a single-symbol backtest -- approximate
        the market condition from the stock's own EMA relationship."""

        if row["EMA9"] > row["EMA21"]:
            return "BULLISH"
        if row["EMA9"] < row["EMA21"]:
            return "BEARISH"
        return "NEUTRAL"

    @staticmethod
    def _with_slippage(price, worse_for, stop_loss=False):
        """
        Slippage always works against the trader. Two components:
        - half the bid/ask spread, crossed on every fill
        - execution slippage, worse for stop-loss exits (fast-moving
          market) than for entries or target exits
        """

        slippage_pct = STOP_LOSS_SLIPPAGE_PERCENT if stop_loss else SLIPPAGE_PERCENT

        total_pct = slippage_pct + BID_ASK_SPREAD_PERCENT

        adjustment = price * (total_pct / 100)

        if worse_for == "BUY":
            return price + adjustment

        return price - adjustment

    def _apply_partial_fill(self, intended_quantity):

        if intended_quantity <= 1:
            return intended_quantity, False

        if self._rng.random() < PARTIAL_FILL_PROBABILITY:
            fraction = self._rng.uniform(0.4, 0.9)
            filled = max(1, int(intended_quantity * fraction))
            return filled, True

        return intended_quantity, False
