import time

from app.config.settings import SCAN_INTERVAL
from app.market.session_manager import SessionManager


class MarketScheduler:

    # ====================================
    # DEVELOPMENT MODE
    # Overrides real session/holiday checks so the app can be tested
    # any time. Set to False for real market-hours behaviour.
    # ====================================

    DEV_MODE = True

    def __init__(self):
        self.session = SessionManager()

    def is_market_open(self):

        if self.DEV_MODE:
            return True

        return self.session.is_market_open()

    def can_enter_new_trades(self):

        if self.DEV_MODE:
            return True

        return self.session.can_enter_new_trades()

    def wait_until_open(self):

        if self.DEV_MODE:
            return

        while True:

            state = self.session.get_session_state()

            if state == "OPEN":
                break

            if not self.session.is_trading_day():
                print("Not a trading day (weekend/holiday). Checking again in 10 minutes...")
                time.sleep(600)
                continue

            print("Waiting for market open...")
            time.sleep(60)

    def wait_next_scan(self):

        seconds = SCAN_INTERVAL

        while seconds > 0:

            print(
                f"\rNext scan in {seconds:02d} seconds...",
                end="",
                flush=True,
            )

            time.sleep(1)

            seconds -= 1

        print("\rStarting next scan...          ")
