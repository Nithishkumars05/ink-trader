import tempfile
from pathlib import Path

from app.watchlist.watchlist_manager import WatchlistManager


def test_watchlist_add_remove_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WatchlistManager(directory=tmp)

        wm.create("test.csv", ["AAA.NS", "BBB.NS"])
        rows = wm.load("test.csv")
        assert {r["symbol"] for r in rows} == {"AAA.NS", "BBB.NS"}

        added = wm.add_symbol("test.csv", "CCC.NS", sector="IT", priority=1, favorite=True)
        assert added is True

        dup = wm.add_symbol("test.csv", "ccc.ns")  # case-insensitive dup check
        assert dup is False

        removed = wm.remove_symbol("test.csv", "AAA.NS")
        assert removed is True

        rows = wm.load("test.csv")
        symbols = {r["symbol"] for r in rows}
        assert symbols == {"BBB.NS", "CCC.NS"}


def test_watchlist_backward_compatible_symbol_only_csv():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "legacy.csv"
        path.write_text("symbol\r\nRELIANCE.NS\r\nTCS.NS\r\n")

        wm = WatchlistManager(directory=tmp)
        rows = wm.load("legacy.csv")

        assert len(rows) == 2
        assert rows[0]["priority"] == 999
        assert rows[0]["favorite"] is False


def test_get_active_symbols_orders_favorites_and_priority():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WatchlistManager(directory=tmp)
        wm.save("a.csv", [
            {"symbol": "LOW.NS", "sector": "", "priority": 50, "favorite": False},
            {"symbol": "FAV.NS", "sector": "", "priority": 50, "favorite": True},
            {"symbol": "HIGH.NS", "sector": "", "priority": 1, "favorite": False},
        ])

        ordered = wm.get_active_symbols(names=["a.csv"])

        assert ordered[0] == "FAV.NS"  # favorites always first
        assert ordered.index("HIGH.NS") < ordered.index("LOW.NS")  # then priority


def test_load_ignores_blank_lines_comments_and_invalid_tickers():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "messy.csv"
        path.write_text(
            "symbol\r\n"
            "RELIANCE.NS\r\n"
            "\r\n"                      # blank line
            "# this is a comment\r\n"   # comment line
            "not a ticker!!\r\n"        # garbage / invalid ticker
            "TCS.NS\r\n"
        )

        wm = WatchlistManager(directory=tmp)
        rows = wm.load("messy.csv")

        assert {r["symbol"] for r in rows} == {"RELIANCE.NS", "TCS.NS"}


def test_load_deduplicates_case_insensitively_within_one_file():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dupes.csv"
        path.write_text(
            "symbol\r\n"
            "reliance.ns\r\n"
            "RELIANCE.NS\r\n"
            "Reliance.Ns\r\n"
        )

        wm = WatchlistManager(directory=tmp)
        rows = wm.load("dupes.csv")

        assert len(rows) == 1
        assert rows[0]["symbol"] == "RELIANCE.NS"


def test_load_allows_ampersand_and_hyphen_tickers():
    """Real NSE tickers like M&M.NS and L&T.NS must not be rejected
    by the ticker-format check."""

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "special.csv"
        path.write_text("symbol\r\nM&M.NS\r\nL&T.NS\r\n")

        wm = WatchlistManager(directory=tmp)
        rows = wm.load("special.csv")

        assert {r["symbol"] for r in rows} == {"M&M.NS", "L&T.NS"}
