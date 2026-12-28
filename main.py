from rich import print

from app.database.database import Base
from app.database.database import engine
from app.database.database import run_migrations

from app.utils.logger import app_logger

from app.config.settings import MODE

from app.core.application import Application

from app.scheduler.market_scheduler import MarketScheduler


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

Base.metadata.create_all(bind=engine)

run_migrations()

app_logger.info(
    "Database initialized."
)


# =====================================================
# HEADER
# =====================================================

print(
    "[bold green]==========================================[/bold green]"
)

print(
    f"[bold cyan]         INK Trader v1.0  ({MODE} MODE)[/bold cyan]"
)

print(
    "[bold green]==========================================[/bold green]"
)

if MODE == "LIVE":
    print(
        "[bold red]LIVE mode requested, but no live broker adapter is "
        "implemented yet. Falling back to PAPER trading.[/bold red]"
    )


# =====================================================
# APPLICATION
# =====================================================

app = Application()

scheduler = MarketScheduler()


try:

    # =====================================================
    # WAIT FOR MARKET OPEN
    # =====================================================

    scheduler.wait_until_open()

    # =====================================================
    # LIVE MARKET LOOP
    # =====================================================

    while scheduler.is_market_open():

        try:

            print(
                "\n\nScanning Market..."
            )

            app.scan(allow_new_entries=scheduler.can_enter_new_trades())

        except KeyboardInterrupt:

            print(
                "\nINK Trader stopped manually."
            )

            break

        except Exception as exc:

            # A single bad scan cycle should never take the whole
            # application down. Log it, tell the user, and keep going.
            app_logger.exception(f"Unhandled error during scan cycle: {exc}")
            print(f"\n[bold red]Scan cycle failed: {exc}[/bold red]")

        try:
            scheduler.wait_next_scan()
        except KeyboardInterrupt:
            print(
                "\nINK Trader stopped manually."
            )
            break

    print(
        "\nMarket Closed. INK Trader stopped."
    )

finally:

    app.close()
