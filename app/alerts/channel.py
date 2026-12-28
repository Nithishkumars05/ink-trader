from abc import ABC, abstractmethod


class AlertChannel(ABC):

    name = "base"

    @abstractmethod
    def send(self, subject, body):
        raise NotImplementedError
