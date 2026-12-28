"""
Central configuration for INK Trader.

This is the single source of truth for paths, capital, risk, timeframe
and notification settings. app/config/trading.py and
app/config/risk_limits.py re-export values from here for backward
compatibility with modules that import from them directly.
"""

from pathlib import Path
import os

from dotenv import load_dotenv


# =====================================================
# BASE PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
WATCHLIST_DIR = BASE_DIR / "watchlists"

DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "trades.db"

WATCHLIST_FILE = WATCHLIST_DIR / os.getenv("WATCHLIST_FILE", "nse500.csv")


# =====================================================
# APPLICATION MODE
# =====================================================
# PAPER  -> simulated execution only (default, always safe)
# LIVE   -> reserved for future broker integration. The current
#           codebase has no live order-routing implementation, so
#           LIVE mode is intentionally blocked at startup until a
#           real broker adapter is wired in (see app/broker/).

MODE = os.getenv("MODE", "PAPER").strip().upper()

if MODE not in ("PAPER", "LIVE"):
    MODE = "PAPER"


# =====================================================
# TRADING SETTINGS
# =====================================================

SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", "30"))

# Prints per-scan timing (download/indicator/decision/total duration)
# to the console in addition to the structured log line that's always
# written regardless of this flag.
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"

PRICE_MIN = 0
PRICE_MAX = 350

STARTING_CAPITAL = float(os.getenv("STARTING_CAPITAL", "1670"))

RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "0.02"))
RISK_PERCENT = RISK_PER_TRADE * 100

BROKER = os.getenv("BROKER", "Groww")


# =====================================================
# RISK / TRADE LIMITS
# =====================================================

MAX_TRADES_PER_DAY = int(os.getenv("MAX_TRADES_PER_DAY", "5"))

MAX_DAILY_LOSS = float(os.getenv("MAX_DAILY_LOSS", "50"))

MAX_OPEN_POSITIONS = int(os.getenv("MAX_OPEN_POSITIONS", "2"))

COOLDOWN_MINUTES = int(os.getenv("COOLDOWN_MINUTES", "5"))

MIN_RISK_REWARD = float(os.getenv("MIN_RISK_REWARD", "1.5"))

MAX_DAILY_LOSS_PERCENT = float(os.getenv("MAX_DAILY_LOSS_PERCENT", "2"))

MAX_CORRELATION = float(os.getenv("MAX_CORRELATION", "0.75"))

# Securities Transaction Tax on intraday equity (sell-side only)
STT_RATE_INTRADAY = float(os.getenv("STT_RATE_INTRADAY", "0.00025"))

# Backtest realism
SLIPPAGE_PERCENT = float(os.getenv("SLIPPAGE_PERCENT", "0.05"))
ORDER_DELAY_SECONDS = float(os.getenv("ORDER_DELAY_SECONDS", "1"))
PARTIAL_FILL_PROBABILITY = float(os.getenv("PARTIAL_FILL_PROBABILITY", "0.05"))

# Stop-loss fills are typically worse than target fills in a fast
# market (the market is moving against you when a stop triggers) --
# modeled as extra slippage on top of the base SLIPPAGE_PERCENT.
STOP_LOSS_SLIPPAGE_PERCENT = float(os.getenv("STOP_LOSS_SLIPPAGE_PERCENT", "0.15"))

# Half bid/ask spread crossed on both entry and exit.
BID_ASK_SPREAD_PERCENT = float(os.getenv("BID_ASK_SPREAD_PERCENT", "0.02"))

# Stamp duty on intraday equity purchases (buy-side only), per Indian
# regulations. Distinct from STT, which is sell-side only.
STAMP_DUTY_RATE = float(os.getenv("STAMP_DUTY_RATE", "0.00003"))


# =====================================================
# MANUAL TRADING / HUMAN APPROVAL
# =====================================================
# INK Trader is a manual trading assistant: it scans, analyzes, sizes
# risk, and recommends -- it never places an order without an
# explicit human decision. This is not a togglable setting; only the
# approval timeout is configurable.

APPROVAL_TIMEOUT_SECONDS = int(os.getenv("APPROVAL_TIMEOUT_SECONDS", "25"))


# =====================================================
# WATCHLISTS
# =====================================================
# Comma-separated list of watchlist CSV filenames (relative to
# watchlists/) that the scanner actively combines and scans.

ACTIVE_WATCHLISTS = [
    name.strip()
    for name in os.getenv("ACTIVE_WATCHLISTS", os.getenv("WATCHLIST_FILE", "nse500.csv")).split(",")
    if name.strip()
]


# =====================================================
# MULTI-TIMEFRAME ANALYSIS
# =====================================================
# Higher timeframe decides direction, lower timeframe times entries.

HTF_INTERVAL = os.getenv("HTF_INTERVAL", "15m")
HTF_PERIOD = os.getenv("HTF_PERIOD", "1mo")

LTF_INTERVAL = os.getenv("LTF_INTERVAL", "5m")
LTF_PERIOD = os.getenv("LTF_PERIOD", "5d")

REQUIRE_HTF_CONFIRMATION = (
    os.getenv("REQUIRE_HTF_CONFIRMATION", "True").lower() == "true"
)


# =====================================================
# TRAILING STOP
# =====================================================

TRAILING_STOP_ENABLED = (
    os.getenv("TRAILING_STOP_ENABLED", "True").lower() == "true"
)

# Trailing stop activates once price has moved this many multiples
# of the original risk (R) in favour of the trade.
TRAILING_ACTIVATION_R = float(os.getenv("TRAILING_ACTIVATION_R", "1.0"))

# Once active, the stop trails this many ATRs behind the current price.
TRAILING_ATR_MULTIPLIER = float(os.getenv("TRAILING_ATR_MULTIPLIER", "1.5"))


# =====================================================
# MARKET DATA / CACHING
# =====================================================

# How long a fetched OHLC history is considered fresh, in seconds.
# Prevents refetching the same symbol twice within one scan cycle
# (pre-filter + scanner) and reduces Yahoo Finance rate-limit risk.
HISTORY_CACHE_TTL = int(os.getenv("HISTORY_CACHE_TTL", "20"))

# Number of retries on transient data-provider failures.
DATA_FETCH_RETRIES = int(os.getenv("DATA_FETCH_RETRIES", "2"))
DATA_FETCH_RETRY_DELAY = float(os.getenv("DATA_FETCH_RETRY_DELAY", "1.5"))


# =====================================================
# EMAIL SETTINGS
# =====================================================

EMAIL_ENABLED = (
    os.getenv("EMAIL_ENABLED", "False").lower() == "true"
)

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")

EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")

EMAIL_TO = os.getenv("EMAIL_TO", "")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))


# =====================================================
# TELEGRAM (Future)
# =====================================================

TELEGRAM_ENABLED = (
    os.getenv("TELEGRAM_ENABLED", "False").lower() == "true"
)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")

TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
