from datetime import datetime, timezone

from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Integer
from sqlalchemy import String

from app.database.database import Base


class Portfolio(Base):

    __tablename__ = "portfolio"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # NOTE: intentionally NOT unique. This is an intraday system --
    # the same symbol is expected to be opened and closed repeatedly
    # across different sessions/days. A unique constraint here used
    # to crash the app (IntegrityError) the first time any symbol was
    # traded a second time after its first position closed. See
    # database.run_migrations() for the one-time fix-up that rebuilds
    # an existing table created under the old (buggy) schema.
    symbol = Column(
        String,
        nullable=False,
        index=True,
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=0,
    )

    average_price = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    invested_amount = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    current_price = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    current_value = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    unrealized_profit = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    realized_profit = Column(
        Float,
        nullable=False,
        default=0.0,
    )

    highest_price = Column(
        Float,
        nullable=True,
    )

    trailing_stop = Column(
        Float,
        nullable=True,
    )

    status = Column(
        String,
        nullable=False,
        default="OPEN",
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )