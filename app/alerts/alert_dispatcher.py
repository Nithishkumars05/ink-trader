from app.utils.helpers import format_currency
from app.utils.logger import app_logger


EVENT_TEMPLATES = {
    "NEW_SIGNAL": "New Signal: {symbol}",
    "TRADE_EXECUTED": "Trade Executed: {symbol}",
    "STOP_LOSS_HIT": "Stop Loss Hit: {symbol}",
    "TRAILING_STOP_HIT": "Trailing Stop Hit: {symbol}",
    "TARGET_ACHIEVED": "Target Achieved: {symbol}",
    "DAILY_LOSS_LIMIT_REACHED": "Daily Loss Limit Reached",
}

# Data keys that hold rupee amounts, formatted consistently (\u20b9 symbol,
# thousands separator, 2 decimals) wherever they show up across events,
# instead of every event/channel rolling its own currency formatting.
_CURRENCY_KEYS = {
    "entry", "stop_loss", "target", "price", "pnl", "daily_loss",
    "expected_profit", "net_profit", "gross_profit", "charges",
}


class AlertDispatcher:
    """
    Fan-out alert layer: one call here can reach the console, email,
    and (once configured) Telegram, without every part of the app
    needing to know which channels are active. A channel failing
    (e.g. Telegram not configured) never blocks the others.
    """

    def __init__(self, channels):
        self.channels = channels

    def dispatch(self, event, **data):

        subject_template = EVENT_TEMPLATES.get(event, event)
        subject = subject_template.format(**{**data, "symbol": data.get("symbol", "")})

        body_lines = [
            f"{key.replace('_', ' ').title()}: "
            f"{format_currency(value) if key in _CURRENCY_KEYS else value}"
            for key, value in data.items()
        ]
        body = "\n".join(body_lines)

        for channel in self.channels:
            try:
                channel.send(subject, body)
            except Exception as exc:
                app_logger.warning(f"Alert channel {channel.name} failed: {exc}")
