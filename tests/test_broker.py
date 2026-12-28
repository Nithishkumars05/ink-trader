from app.database.database import Base, engine, SessionLocal
from app.broker.paper_broker import PaperBroker
from app.services.capital_service import CapitalService

# Import models so they register on Base.metadata before create_all().
import app.models.trade      # noqa: F401
import app.models.portfolio  # noqa: F401


def _fresh_db():
    Base.metadata.create_all(bind=engine)
    return SessionLocal()


def test_paper_broker_buy_and_sell_roundtrip():
    db = _fresh_db()

    capital_service = CapitalService(db)
    broker = PaperBroker(db, capital_service)

    symbol = "PYTESTSTOCK.NS"

    signal = {"signal": "BUY", "score": 80}
    risk = {
        "entry": 50.0, "stop_loss": 49.0, "target": 52.0, "quantity": 5,
        "gross_profit": 10.0, "charges": 3.0, "net_profit": 7.0,
    }

    buy_order = broker.place_order(
        symbol=symbol, side="BUY", quantity=5, risk=risk, signal=signal,
        stop_loss=49.0, target=52.0,
    )

    assert buy_order.status == "FILLED"
    assert buy_order.filled_price == 50.0

    positions = {p.symbol: p for p in broker.get_positions()}
    assert symbol in positions

    # duplicate buy should be rejected (position already open)
    dup_order = broker.place_order(
        symbol=symbol, side="BUY", quantity=5, risk=risk, signal=signal,
    )
    assert dup_order.status == "REJECTED"

    sell_order = broker.place_order(
        symbol=symbol, side="SELL", quantity=5, limit_price=51.5,
    )
    assert sell_order.status == "FILLED"
    assert sell_order.filled_price == 51.5

    positions_after = {p.symbol: p for p in broker.get_positions()}
    assert symbol not in positions_after

    # cleanup
    db.query(type(list(positions.values())[0])).filter_by(symbol=symbol).delete()
    from app.models.trade import Trade
    db.query(Trade).filter_by(symbol=symbol).delete()
    db.commit()
    db.close()


def test_paper_broker_rejects_sell_without_price():
    db = _fresh_db()
    capital_service = CapitalService(db)
    broker = PaperBroker(db, capital_service)

    order = broker.place_order(symbol="NOPRICE.NS", side="SELL", quantity=1)
    assert order.status == "REJECTED"

    db.close()
