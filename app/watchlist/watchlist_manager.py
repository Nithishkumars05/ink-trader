"""
Watchlist management.

Watchlists are plain CSV files under watchlists/, with columns:
symbol, sector, priority (lower = scanned first), favorite (1/0).

Fully backward compatible with the original single-column
(symbol-only) CSV files -- missing columns default to sector="",
priority=999, favorite=False.
"""

import csv
import re
from pathlib import Path

from app.config.settings import ACTIVE_WATCHLISTS, WATCHLIST_DIR
from app.utils.logger import app_logger

FIELDS = ["symbol", "sector", "priority", "favorite"]

# Loose on purpose -- just enough to catch the real failure modes
# (blank lines, comment lines, stray whitespace/punctuation from a
# hand-edited CSV) without rejecting legitimate NSE tickers that
# contain '&' or '-' (e.g. M&M.NS, L&T.NS).
_VALID_SYMBOL = re.compile(r"^[A-Z0-9&\-]+\.[A-Z]{1,4}$")


class WatchlistManager:

    def __init__(self, directory=WATCHLIST_DIR):
        self.directory = Path(directory)
        self.directory.mkdir(exist_ok=True)

    def list_watchlists(self):
        return sorted(p.name for p in self.directory.glob("*.csv"))

    def _path(self, name):
        return self.directory / name

    def load(self, name):
        path = self._path(name)

        if not path.exists():
            return []

        rows = []
        seen = set()

        with open(path, newline="") as f:
            reader = csv.DictReader(f)

            for row in reader:

                symbol = (row.get("symbol") or "").strip().upper()

                if not symbol or symbol.startswith("#"):
                    continue

                if not _VALID_SYMBOL.match(symbol):
                    app_logger.warning(
                        f"{name}: skipping '{symbol}' -- doesn't look "
                        "like a valid ticker (expected e.g. "
                        "RELIANCE.NS). Fix or remove this entry from "
                        "the watchlist file."
                    )
                    continue

                if symbol in seen:
                    continue
                seen.add(symbol)

                priority_raw = (row.get("priority") or "").strip()

                rows.append({
                    "symbol": symbol,
                    "sector": (row.get("sector") or "").strip(),
                    "priority": int(priority_raw) if priority_raw.isdigit() else 999,
                    "favorite": str(row.get("favorite", "")).strip().lower() in ("1", "true", "yes"),
                })

        return rows

    def save(self, name, rows):
        path = self._path(name)

        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()

            for row in rows:
                writer.writerow({
                    "symbol": row["symbol"],
                    "sector": row.get("sector", ""),
                    "priority": row.get("priority", 999),
                    "favorite": "1" if row.get("favorite") else "0",
                })

    def create(self, name, symbols=None):
        rows = [
            {"symbol": s.strip().upper(), "sector": "", "priority": 999, "favorite": False}
            for s in (symbols or [])
        ]
        self.save(name, rows)

    def add_symbol(self, name, symbol, sector="", priority=999, favorite=False):
        rows = self.load(name)
        symbol = symbol.strip().upper()

        if any(r["symbol"].upper() == symbol for r in rows):
            return False

        rows.append({
            "symbol": symbol, "sector": sector,
            "priority": priority, "favorite": favorite,
        })
        self.save(name, rows)
        return True

    def remove_symbol(self, name, symbol):
        rows = self.load(name)
        symbol = symbol.strip().upper()

        new_rows = [r for r in rows if r["symbol"].upper() != symbol]

        if len(new_rows) == len(rows):
            return False

        self.save(name, new_rows)
        return True

    def export(self, name, dest_path):
        rows = self.load(name)

        with open(dest_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()

            for row in rows:
                writer.writerow(row)

    def import_csv(self, source_path, name):
        with open(source_path, newline="") as f:
            reader = csv.DictReader(f)
            symbols = [
                row["symbol"].strip() for row in reader
                if row.get("symbol", "").strip()
            ]

        self.create(name, symbols)

    def get_active_symbols(self, names=None):
        """Combine every active watchlist, de-duplicate, and order by
        favorite first, then priority ascending."""

        names = names or ACTIVE_WATCHLISTS

        combined = {}

        for name in names:
            for row in self.load(name):

                existing = combined.get(row["symbol"])

                if existing is None or row["priority"] < existing["priority"]:
                    combined[row["symbol"]] = row

                if row["favorite"]:
                    combined[row["symbol"]]["favorite"] = True

        ordered = sorted(
            combined.values(),
            key=lambda r: (not r["favorite"], r["priority"]),
        )

        return [r["symbol"] for r in ordered]
