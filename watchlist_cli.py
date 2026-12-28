"""
Watchlist management CLI.

Usage:
    python watchlist_cli.py list
    python watchlist_cli.py show nse500.csv
    python watchlist_cli.py add nse500.csv RELIANCE.NS --sector Energy --priority 1 --favorite
    python watchlist_cli.py remove nse500.csv RELIANCE.NS
    python watchlist_cli.py import my_list.csv --name custom.csv
    python watchlist_cli.py export nse500.csv --dest ~/Desktop/nse500_export.csv
"""

import argparse

from app.watchlist.watchlist_manager import WatchlistManager


def main():
    parser = argparse.ArgumentParser(description="INK Trader watchlist manager")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List all watchlists")

    p_show = sub.add_parser("show", help="Show symbols in a watchlist")
    p_show.add_argument("name")

    p_add = sub.add_parser("add", help="Add a symbol to a watchlist")
    p_add.add_argument("name")
    p_add.add_argument("symbol")
    p_add.add_argument("--sector", default="")
    p_add.add_argument("--priority", type=int, default=999)
    p_add.add_argument("--favorite", action="store_true")

    p_remove = sub.add_parser("remove", help="Remove a symbol from a watchlist")
    p_remove.add_argument("name")
    p_remove.add_argument("symbol")

    p_import = sub.add_parser("import", help="Import symbols from a CSV as a new watchlist")
    p_import.add_argument("source")
    p_import.add_argument("--name", required=True)

    p_export = sub.add_parser("export", help="Export a watchlist to a CSV file")
    p_export.add_argument("name")
    p_export.add_argument("--dest", required=True)

    p_active = sub.add_parser("active", help="Show the combined, ordered, active scan list")

    args = parser.parse_args()

    manager = WatchlistManager()

    if args.command == "list":
        for name in manager.list_watchlists():
            print(name)

    elif args.command == "show":
        for row in manager.load(args.name):
            star = "*" if row["favorite"] else " "
            print(f"{star} [{row['priority']:>4}] {row['symbol']:<15} {row['sector']}")

    elif args.command == "add":
        added = manager.add_symbol(
            args.name, args.symbol, sector=args.sector,
            priority=args.priority, favorite=args.favorite,
        )
        print("Added." if added else "Symbol already present.")

    elif args.command == "remove":
        removed = manager.remove_symbol(args.name, args.symbol)
        print("Removed." if removed else "Symbol not found.")

    elif args.command == "import":
        manager.import_csv(args.source, args.name)
        print(f"Imported into watchlists/{args.name}")

    elif args.command == "export":
        manager.export(args.name, args.dest)
        print(f"Exported to {args.dest}")

    elif args.command == "active":
        for symbol in manager.get_active_symbols():
            print(symbol)


if __name__ == "__main__":
    main()
