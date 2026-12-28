from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

from app.config.settings import DATABASE_PATH

DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

Base = declarative_base()


def run_migrations():
    """
    Very small SQLite-only migration: adds any column that exists on a
    model but not yet on the underlying table. This keeps an existing
    trades.db (with real trade history) working after model changes,
    instead of requiring the user to delete their database.

    Not a replacement for Alembic in a larger system, but sufficient
    for this project's single-file SQLite database.
    """

    inspector = inspect(engine)

    existing_tables = set(inspector.get_table_names())

    with engine.begin() as conn:

        for table in Base.metadata.sorted_tables:

            if table.name not in existing_tables:
                # Brand-new table: create_all() already handles this.
                continue

            existing_columns = {
                col["name"] for col in inspector.get_columns(table.name)
            }

            for column in table.columns:

                if column.name in existing_columns:
                    continue

                col_type = column.type.compile(engine.dialect)

                conn.execute(
                    text(
                        f'ALTER TABLE "{table.name}" '
                        f'ADD COLUMN "{column.name}" {col_type}'
                    )
                )

    _fix_portfolio_symbol_unique_constraint()


def _fix_portfolio_symbol_unique_constraint():
    """
    One-time fix-up for databases created under the old Portfolio
    model, which incorrectly had UNIQUE on `symbol`. That constraint
    made the app crash (IntegrityError) the first time a symbol was
    traded a second time after its first position closed -- a real
    bug in an intraday system where re-trading the same symbol on a
    later day/session is the normal case.

    SQLite can't drop a column constraint with ALTER TABLE, so this
    rebuilds the table: create a new one from the current (fixed)
    model, copy every row across, then swap it in. Idempotent and a
    no-op on any database that doesn't have the old constraint
    (including brand-new databases, which are created straight from
    the fixed model and never hit this).
    """

    inspector = inspect(engine)

    if "portfolio" not in inspector.get_table_names():
        return

    unique_constraints = inspector.get_unique_constraints("portfolio")
    symbol_is_unique = any(
        "symbol" in uc.get("column_names", []) for uc in unique_constraints
    )

    if not symbol_is_unique:
        return

    with engine.begin() as conn:

        conn.execute(text('ALTER TABLE "portfolio" RENAME TO "portfolio_pre_fix"'))

        # Recreate from the current (fixed) model definition.
        Base.metadata.tables["portfolio"].create(conn)

        old_columns = {
            col["name"] for col in inspect(conn).get_columns("portfolio_pre_fix")
        }
        new_columns = [
            c.name for c in Base.metadata.tables["portfolio"].columns
            if c.name in old_columns
        ]
        column_list = ", ".join(f'"{c}"' for c in new_columns)

        conn.execute(
            text(
                f'INSERT INTO "portfolio" ({column_list}) '
                f'SELECT {column_list} FROM "portfolio_pre_fix"'
            )
        )

        conn.execute(text('DROP TABLE "portfolio_pre_fix"'))
