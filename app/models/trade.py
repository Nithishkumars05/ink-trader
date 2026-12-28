from datetime import datetime, timezone

from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Integer
from sqlalchemy import String

from app.database.database import Base


class Trade(Base):

    __tablename__ = "trades"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    symbol = Column(
        String,
        nullable=False,
    )

    action = Column(
        String,
        nullable=False,
    )

    quantity = Column(
        Integer,
        nullable=False,
    )

    entry_price = Column(
        Float,
        nullable=False,
    )

    exit_price = Column(
        Float,
        nullable=True,
    )

    stop_loss = Column(
        Float,
        nullable=False,
    )

    target = Column(
        Float,
        nullable=False,
    )

    gross_profit = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    charges = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    net_profit = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    status = Column(
        String,
        nullable=False,
        default="OPEN",
    )

    decision = Column(
        String,
        nullable=False,
    )

    confidence = Column(
        Integer,
        nullable=False,
    )

    reasons = Column(
        String,
        nullable=True,
    )

    trailing_stop = Column(
        Float,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )

    closed_at = Column(
        DateTime,
        nullable=True,
    )