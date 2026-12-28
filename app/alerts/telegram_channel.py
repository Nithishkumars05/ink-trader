from app.alerts.channel import AlertChannel


class TelegramNotConfigured(RuntimeError):
    pass


class TelegramAlertChannel(AlertChannel):
    """
    Interface-ready Telegram channel. No bot token is configured in
    this build, so sending raises a clear, specific error instead of
    silently doing nothing -- if TELEGRAM_ENABLED is turned on in
    .env without a real token, you'll know immediately rather than
    wondering why alerts never arrive.
    """

    name = "TELEGRAM"

    def __init__(self, token=None, chat_id=None):
        self.token = token
        self.chat_id = chat_id

    def send(self, subject, body):
        if not self.token or not self.chat_id:
            raise TelegramNotConfigured(
                "TELEGRAM_ENABLED is on but TELEGRAM_TOKEN/TELEGRAM_CHAT_ID "
                "are not set. Configure them in .env or disable Telegram alerts."
            )

        # A real implementation would POST to
        # https://api.telegram.org/bot{token}/sendMessage here.
        raise NotImplementedError("Telegram sendMessage integration is not implemented yet")
