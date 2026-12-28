import smtplib
from email.mime.text import MIMEText

from app.config.settings import (
    EMAIL_ADDRESS,
    EMAIL_ENABLED,
    EMAIL_PASSWORD,
    EMAIL_TO,
    SMTP_HOST,
    SMTP_PORT,
)
from app.utils.logger import app_logger


class EmailService:
    """
    Sends BUY/SELL notification emails over SMTP (stdlib only, no
    extra dependency). Never raises: a failed notification should
    never crash the trading loop, it should just be logged.
    """

    def __init__(self):

        self.sender = EMAIL_ADDRESS
        self.password = EMAIL_PASSWORD
        self.receiver = EMAIL_TO

        self.enabled = bool(
            EMAIL_ENABLED
            and self.sender
            and self.password
            and self.receiver
        )

    def send(self, subject, body):
        """Generic entry point used by the alert dispatcher for events
        beyond the dedicated buy/sell templates below."""
        self._send(subject, body)

    def _send(self, subject, body):

        if not self.enabled:

            print(
                "\nEmail Notification : DISABLED"
            )

            return

        message = MIMEText(body)
        message["Subject"] = subject
        message["From"] = self.sender
        message["To"] = self.receiver

        try:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15) as server:
                server.login(self.sender, self.password)
                server.sendmail(self.sender, [self.receiver], message.as_string())

            print(
                "\nEmail Notification Sent"
            )

        except Exception as exc:
            app_logger.warning(f"Email notification failed: {exc}")
            print(f"\nEmail Notification : FAILED ({exc})")


