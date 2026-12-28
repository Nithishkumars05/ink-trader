"""
Backtest CLI.

Usage:
    python backtest.py RELIANCE.NS
    python backtest.py RELIANCE.NS --period 60d --interval 5m --capital 5000

Notes:
    Yahoo Finance only serves 5m candles for roughly the last 60 days,
    so a single run covers a few weeks of intraday history. For a
    longer lookback, use a coarser interval (e.g. --interval 15m
    supports a longer period).
"""

import argparse
from datetime import datetime
from pathlib import Path

from rich import print
from rich.table import Table
from rich.console import Console

from app.backtest.engine import BacktestEngine
from app.config.settings import BASE_DIR, STARTING_CAPITAL
from app.providers.yahoo_provider import YahooProvider
from app.utils.helpers import format_currency, format_percent


def main():
    parser = argparse.ArgumentParser(description="INK Trader backtester")

    parser.add_argument("symbol", help="Ticker symbol, e.g. RELIANCE.NS")
    parser.add_argument("--period", default="60d", help="History window (default: 60d)")
    parser.add_argument("--interval", default="5m", help="Candle interval (default: 5m)")
    parser.add_argument(
        "--capital",
        type=float,
        default=STARTING_CAPITAL,
        help=f"Starting capital (default: {STARTING_CAPITAL})",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for partial-fill simulation (reproducible runs)",
    )
    parser.add_argument(
        "--no-export",
        action="store_true",
        help="Skip writing CSV/JSON reports to reports/",
    )

    args = parser.parse_args()

    provider = YahooProvider()

    print(f"\nFetching {args.symbol} history ({args.period}, {args.interval})...")

    history = provider.get_history(
        args.symbol,
        period=args.period,
        interval=args.interval,
        use_cache=False,
    )

    if history.empty:
        print("[bold red]No historical data returned. Check the symbol/period/interval "
              "or your network connection.[/bold red]")
        return

    print(f"Loaded {len(history)} candles. Running backtest...\n")

    engine = BacktestEngine(starting_capital=args.capital, seed=args.seed)

    result = engine.run(args.symbol, history)

    report = result.report()

    console = Console()

    table = Table(title=f"Backtest Report: {args.symbol}")
    table.add_column("Metric")
    table.add_column("Value", justify="right")

    _CURRENCY_METRICS = {
        "starting_capital", "final_capital", "net_profit", "gross_profit",
        "gross_loss", "average_win", "average_loss", "largest_winner",
        "largest_loser", "max_drawdown",
    }
    _PERCENT_METRICS = {"win_rate_pct", "total_return_pct", "cagr_pct"}

    for key, value in report.items():
        if key in _CURRENCY_METRICS:
            display = format_currency(value)
        elif key in _PERCENT_METRICS:
            display = format_percent(value) if value is not None else "-"
        else:
            display = str(value)
        table.add_row(key.replace("_", " ").title(), display)

    console.print(table)

    if result.trades:
        trade_table = Table(title="Trade Log")
        for col in ("Entry Time", "Entry", "Exit Time", "Exit", "Reason", "Strategy", "Qty", "Net P/L"):
            trade_table.add_column(col)

        for t in result.trades:
            trade_table.add_row(
                str(t.entry_time),
                format_currency(t.entry_price),
                str(t.exit_time),
                format_currency(t.exit_price) if t.exit_price else "-",
                t.exit_reason or "-",
                (t.strategy or "-") + (" (partial)" if t.partial_fill else ""),
                str(t.quantity),
                format_currency(t.net_profit),
            )

        console.print(trade_table)

    if not args.no_export:
        reports_dir = Path(BASE_DIR) / "reports"
        reports_dir.mkdir(exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_path = reports_dir / f"backtest_{args.symbol}_{stamp}.json"
        csv_path = reports_dir / f"backtest_{args.symbol}_{stamp}.csv"

        result.to_json(json_path)
        result.to_csv(csv_path)

        print(f"\nReports written:\n  {json_path}\n  {csv_path}")


if __name__ == "__main__":
    main()
