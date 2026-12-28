import itertools
import uuid
from dataclasses import dataclass, field
from datetime import datetime


_id_counter = itertools.count(1)


@dataclass
class Order:
    symbol: str
    side: str                      # "BUY" | "SELL"
    quantity: int
    order_type: str = "MARKET"     # "MARKET" | "LIMIT"
    limit_price: float = None
    stop_loss: float = None
    target: float = None

    order_id: str = field(default_factory=lambda: f"ORD{next(_id_counter):06d}-{uuid.uuid4().hex[:6]}")
    status: str = "PENDING"        # PENDING -> FILLED / REJECTED / CANCELLED
    filled_price: float = None
    filled_quantity: int = 0
    reason: str = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
