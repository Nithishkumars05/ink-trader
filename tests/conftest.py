import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session", autouse=True)
def _apply_database_migrations():
    """
    Tests use the local data/trades.db (same file main.py uses).
    Import models first so they register on Base.metadata, then apply
    the same create_all + run_migrations sequence main.py runs, so
    schema changes (e.g. new columns) are present before any
    DB-touching test executes.
    """
    import app.models.trade      # noqa: F401
    import app.models.portfolio  # noqa: F401
    from app.database.database import Base, engine, run_migrations

    Base.metadata.create_all(bind=engine)
    run_migrations()



@pytest.fixture
def uptrend_history():
    np.random.seed(1)
    n = 200
    base = np.linspace(100, 140, n) + np.random.normal(0, 0.4, n)
    high = base + np.random.uniform(0.1, 0.6, n)
    low = base - np.random.uniform(0.1, 0.6, n)
    open_ = base - np.random.uniform(-0.2, 0.2, n)
    volume = np.random.randint(8000, 20000, n)
    volume[-1] = 40000

    idx = pd.date_range("2026-08-01 09:15", periods=n, freq="5min")
    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": base, "Volume": volume},
        index=idx,
    )


@pytest.fixture
def downtrend_history():
    np.random.seed(2)
    n = 60
    close = np.linspace(140, 100, n) + np.random.normal(0, 0.3, n)
    idx = pd.date_range("2026-07-01", periods=n, freq="15min")
    return pd.DataFrame({"Close": close}, index=idx)
