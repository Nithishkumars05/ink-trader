from abc import ABC
from abc import abstractmethod


class MarketProvider(ABC):

    @abstractmethod
    def get_quote(self, symbol: str):
        pass

    @abstractmethod
    def get_history(
        self,
        symbol: str,
        period="5d",
        interval="5m",
    ):
        pass