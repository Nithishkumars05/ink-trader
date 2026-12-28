from app.broker.broker_interface import BrokerInterface


class LiveBrokerNotConfigured(RuntimeError):
    pass


class LiveBroker(BrokerInterface):
    """
    Skeleton for a real broker integration (e.g. Kite Connect, Groww
    API). Deliberately unimplemented: every method raises rather than
    silently no-op'ing or faking a fill, so `MODE=LIVE` fails loudly
    and obviously instead of pretending to place real orders.

    To wire up a real broker: implement each method against that
    broker's SDK/REST API, handle auth/session tokens in __init__,
    and only then remove the NotImplementedError guards one at a time
    -- ideally behind an explicit paper-trading verification period
    and hard order-value caps.
    """

    def __init__(self, *args, **kwargs):
        raise LiveBrokerNotConfigured(
            "No live broker is configured. INK Trader currently only "
            "supports paper trading. See README.md 'Recommended next "
            "steps' before implementing real order routing."
        )

    def place_order(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.place_order is not implemented")

    def modify_order(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.modify_order is not implemented")

    def cancel_order(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.cancel_order is not implemented")

    def get_order_status(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.get_order_status is not implemented")

    def get_positions(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.get_positions is not implemented")

    def get_balance(self, *args, **kwargs):
        raise NotImplementedError("LiveBroker.get_balance is not implemented")
