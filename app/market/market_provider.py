"""
Lightweight market data provider used for index/market-context checks
(NIFTY / BANKNIFTY). Delegates to YahooProvider so index history
fetches share the same cache and retry/validation behaviour as stock
history fetches.
"""

import pandas as pd

from app.config.settings import LTF_INTERVAL, LTF_PERIOD
from app.providers.yahoo_provider import YahooProvider


class MarketProvider:

    def __init__(self):
        self._provider = YahooProvider()

    def get_history(
        self,
        symbol: str,
        period: str = LTF_PERIOD,
        interval: str = LTF_INTERVAL,
    ) -> pd.DataFrame:

        return self._provider.get_history(
            symbol,
            period=period,
            interval=interval,
        )
