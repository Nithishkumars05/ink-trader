# INK Trader

![tests](https://github.com/Nithishkumars05/ink-trader/actions/workflows/tests.yml/badge.svg)

A **paper-trading** assistant for Indian (NSE) stocks. It scans a watchlist, scores setups, sizes them by risk, and asks a human before opening any simulated trade.

> Learning project, not financial advice. It cannot place real orders: the live broker is an empty interface that raises an error on purpose.

## What it does

- **Scans** a CSV watchlist using Yahoo Finance data, with caching and retries
- **Computes** EMA 9/21, RSI, MACD, ATR, VWAP and relative volume
- **Confirms** each 5-minute entry against the 15-minute trend
- **Chooses** a trend, momentum or mean-reversion strategy from market conditions
- **Limits risk** with ATR stops, position sizing, a correlation check, and daily trade and loss caps
- **Asks for approval** in the terminal. No answer within 25 seconds means no trade
- **Backtests** a symbol with Indian charges, slippage and partial fills

## Paper-trading result

First three closed trades, August 2026, after estimated charges:

| Stock | Net result |
|---|---|
| NCC | +₹182.04 |
| NTPC | -₹73.32 |
| POWERGRID | -₹51.71 |
| **Total** | **+₹57.01** |

The one winner made 2.9 times the average loss, which is what the trailing stop is for. These are simulated trades, and three is far too few to prove a strategy.

## How it fits together

```mermaid
flowchart LR
  W[Watchlist] --> P[Pre-filter] --> I[Indicators] --> S[Strategy manager]
  S --> R[Risk engine] --> F[Quality filter] --> H{Human approval}
  H -->|yes| B[Paper broker] --> DB[(SQLite journal)]
  DB --> X[Exit checks: stop, trailing stop, target]
```

| Folder | Contents |
|---|---|
| `app/strategy/` | Strategies, scoring and the strategy manager |
| `app/risk/` | Sizing, correlation, risk scoring, quality filter |
| `app/broker/` | Broker interface, paper broker, live placeholder |
| `app/backtest/` | Historical replay engine |
| `app/services/` | Trades, portfolio, exits and analytics |
| `tests/` | 40 unit and regression tests |

## Run it

Tested on Python 3.13.

```bash
git clone https://github.com/Nithishkumars05/ink-trader.git
cd ink-trader
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python main.py                  # paper trading
python backtest.py RELIANCE.NS --period 60d --interval 5m
python watchlist_cli.py list
```

Settings are optional; see `.env.example`. `DEV_MODE` in `app/scheduler/market_scheduler.py` is on, so it also runs outside market hours.

Run the tests with `pip install pytest`, then `python -m pytest -q tests`.

## Bugs worth talking about

- **Frozen profit and loss.** Closed trades kept the profit projected at entry, which also broke the daily loss limit. Exits now recalculate the real result.
- **Zero signals, every day.** Yahoo's last, unfinished candle has zero volume, so relative volume was always near 0 and every strategy rejected every stock. Unfinished candles are now dropped.
- **Crash on the second trade of a symbol.** A `UNIQUE` constraint blocked re-entry. It was removed with a data-preserving migration.

Each one has a regression test.

## Limitations

- Yahoo data can be delayed or missing
- The NSE holiday list is fixed for 2026
- The backtester handles one symbol at a time
- Console interface only

## How this was built

Built with an AI pair-programmer. License: [MIT](LICENSE).
