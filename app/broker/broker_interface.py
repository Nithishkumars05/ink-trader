"""
Broker abstraction.

Signal -> Decision -> Execution Engine -> BrokerInterface -> Order
Management -> Portfolio Update

Every broker implementation (paper or live) exposes the same six
methods so the execution engine never has to know which one it's
talking to.
"""

from abc import ABC, abstractmethod


class BrokerInterface(ABC):

    @abstractmethod
    def place_order(self, symbol, side, quantity, order_type="MARKET",
                     limit_price=None, stop_loss=None, target=None):
        """Submit a new order. Returns an Order."""
        raise NotImplementedError

    @abstractmethod
    def modify_order(self, order_id, **changes):
        """Modify a pending/open order. Returns the updated Order."""
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, order_id):
        """Cancel a pending/open order. Returns the updated Order."""
        raise NotImplementedError

    @abstractmethod
    def get_order_status(self, order_id):
        """Returns the current Order, or None if unknown."""
        raise NotImplementedError

    @abstractmethod
    def get_positions(self):
        """Returns a list of currently open positions."""
        raise NotImplementedError

    @abstractmethod
    def get_balance(self):
        """Returns available capital/balance."""
        raise NotImplementedError
