from app.alerts.channel import AlertChannel


class EmailAlertChannel(AlertChannel):

    name = "EMAIL"

    def __init__(self, email_service):
        self.email_service = email_service

    def send(self, subject, body):
        self.email_service.send(subject, body)
