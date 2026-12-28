from app.alerts.channel import AlertChannel


class ConsoleAlertChannel(AlertChannel):

    name = "CONSOLE"

    def send(self, subject, body):
        print(f"\n[ALERT] {subject}\n{body}")
