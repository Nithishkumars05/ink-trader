from collections import Counter
import time

from app.config.settings import APPROVAL_TIMEOUT_SECONDS, MODE, DEBUG_MODE

from app.database.database import SessionLocal

from app.scanner.scanner import MarketScanner
from app.scanner.pre_filter import PreFilter

from app.services.capital_service import CapitalService
from app.services.portfolio_service import PortfolioService
from app.services.trade_service import TradeService
from app.services.exit_service import ExitService
from app.services.portfolio_monitor import PortfolioMonitor
from app.services.analytics_service import AnalyticsService

from app.notifications.email_service import EmailService

from app.alerts.alert_dispatcher import AlertDispatcher
from app.alerts.console_channel import ConsoleAlertChannel
from app.alerts.email_channel import EmailAlertChannel

from app.broker.paper_broker import PaperBroker
from app.broker.live_broker import LiveBroker, LiveBrokerNotConfigured
from app.execution.execution_engine import ExecutionEngine
from app.execution.trade_queue import PendingRecommendation, TradeQueue

from app.trade_manager.manager import TradeManager

from app.strategy.ranking import TradeRanking

from app.analysis.market_commentary import generate_commentary

from app.watchlist.watchlist_manager import WatchlistManager

from app.utils.approval import request_approval
from app.utils.logger import app_logger
from app.utils.helpers import format_currency, format_percent, format_quantity


class Application:

    def __init__(self):

        self.db = SessionLocal()

        self.capital_service = CapitalService(self.db)

        capital = self.capital_service.get_available_capital()

        self.scanner = MarketScanner(capital)

        self.trade_service = TradeService(
            self.db
        )

        self.portfolio_service = PortfolioService(
            self.db
        )

        self.exit_service = ExitService(
            self.db
        )

        self.trade_manager = TradeManager(capital=capital)

        self.portfolio_monitor = PortfolioMonitor(
            self.db
        )

        self.analytics_service = AnalyticsService(
            self.db
        )

        self.email_service = EmailService()

        self.pre_filter = PreFilter()

        self.ranking = TradeRanking()

        self.watchlist_manager = WatchlistManager()

        self.trade_queue = TradeQueue()

        self.broker = self._build_broker()

        self.execution_engine = ExecutionEngine(self.broker)

        self.alerts = self._build_alert_dispatcher()

    # =====================================================
    # SETUP HELPERS
    # =====================================================

    def _build_broker(self):

        if MODE == "LIVE":
            try:
                return LiveBroker()
            except LiveBrokerNotConfigured as exc:
                app_logger.warning(f"{exc} Falling back to PaperBroker.")
                print(f"\n[MODE=LIVE requested but unavailable: {exc}]")

        return PaperBroker(self.db, self.capital_service)

    def _build_alert_dispatcher(self):

        channels = [ConsoleAlertChannel()]

        if self.email_service.enabled:
            channels.append(EmailAlertChannel(self.email_service))

        # Telegram intentionally omitted unless configured -- see
        # app/alerts/telegram_channel.py; adding it here when
        # TELEGRAM_ENABLED is True but unconfigured would just raise
        # on every dispatch, so it's opt-in once a token exists.

        return AlertDispatcher(channels)

    def close(self):
        """Release the database session. Call this explicitly when the
        application is shutting down (see main.py)."""

        try:
            self.db.close()
        except Exception as exc:
            app_logger.warning(f"Error closing database session: {exc}")

    # =====================================================
    # MAIN SCAN CYCLE
    # =====================================================

    def scan(self, allow_new_entries=True):

        scan_started_at = time.perf_counter()

        # =====================================================
        # REFRESH CAPITAL BEFORE SIZING ANY NEW TRADE
        # =====================================================

        capital = self.capital_service.get_available_capital()

        self.scanner.update_capital(capital)

        self.trade_manager.update_capital(capital)

        self.scanner.provider.reset_cache_stats()

        open_symbols = [
            p.symbol for p in self.portfolio_service.get_open_positions()
        ]

        self.scanner.update_open_positions(open_symbols)

        self.show_dashboard(capital, open_symbols)

        # =====================================================
        # UPDATE + EXIT-CHECK EVERY OPEN POSITION
        # (independent of today's watchlist filter results, and
        # regardless of allow_new_entries -- exits always run)
        # =====================================================

        portfolio_exits = self.portfolio_monitor.update_positions()

        for exit_signal in portfolio_exits:
            self._handle_exit_signal(exit_signal["symbol"], exit_signal)

        if not allow_new_entries:
            print("\nMarket session does not allow new entries right now "
                  "(pre-open/after-close). Existing positions are still monitored.")
            return

        symbols = self.watchlist_manager.get_active_symbols()

        if not symbols:
            print(f"\nNo symbols in active watchlists: {self.watchlist_manager.list_watchlists()}")
            return

        print(
            "\nFinding today's best stocks..."
        )

        symbols = self.pre_filter.filter(
            symbols
        )

        # Positions already open were just fully exit-checked above by
        # PortfolioMonitor.update_positions() (which covers every open
        # position, not just today's watchlist -- see the comment on
        # that call). Re-scanning them here for a *new* BUY signal is
        # both wasteful (duplicate indicator/risk computation and a
        # second, redundant exit-check that always no-ops) and would
        # only ever be rejected downstream anyway (PaperBroker refuses
        # a second open position in the same symbol). Skip them.
        symbols = [s for s in symbols if s not in open_symbols]

        print(
            f"Selected {len(symbols)} stocks.\n"
        )

        opportunities = []

        scanned_count = 0
        signals_found = 0
        approved_count = 0
        rejected_count = 0
        rejection_reasons = Counter()

        for symbol in symbols:

            try:

                scanned_count += 1

                result = self.scanner.scan_stock(
                    symbol
                )

                if result is None:

                    continue

                market = result["market"]

                signal = result["signal"]

                risk = result["risk"]

                trade_status = result["trade_status"]

                final = result["final"]

                market_context = result["market_context"]

                if signal["signal"] in ("STRONG BUY", "BUY", "WATCH"):
                    signals_found += 1

                if trade_status == "APPROVED":
                    approved_count += 1
                elif trade_status == "REJECTED":
                    rejected_count += 1
                    if risk and risk.get("risk_reasons"):
                        for reason in risk["risk_reasons"]:
                            rejection_reasons[reason] += 1
                    elif risk:
                        rejection_reasons["Reward not sufficient"] += 1

                print(
                    "\n"
                    + "=" * 70
                )

                print(
                    symbol
                )

                print(
                    "\nMarket Context:"
                )

                print(

                    f"NIFTY     : {market_context['nifty']['trend']}"

                )

                print(

                    f"BANKNIFTY : {market_context['banknifty']['trend']}"

                )

                print(

                    f"Condition : {market_context['condition']}"

                )

                if result.get("htf_trend"):
                    print(f"15m Trend : {result['htf_trend']}")

                print(f"Strategy  : {signal.get('strategy', 'TREND_FOLLOWING')}")

                print(
                    "\nMarket Details:"
                )

                print(
                    f"Price      : {format_currency(market['Close'])}"
                )

                print(
                    f"EMA 9      : {market['EMA9']:.2f}"
                )

                print(
                    f"EMA 21     : {market['EMA21']:.2f}"
                )

                print(
                    f"RSI        : {market['RSI']:.2f}"
                )

                print(
                    f"MACD       : {market['MACD']:.2f}"
                )

                print(
                    f"MACD Signal: {market['MACD_SIGNAL']:.2f}"
                )

                print(
                    f"VWAP       : {market['VWAP']:.2f}"
                )

                print(
                    f"ATR        : {market['ATR']:.2f}"
                )

                print(
                    f"RVOL       : {market['RVOL']:.2f}"
                )

                print(
                    "\nSignal:"
                )

                print(

                    f"Decision : {signal['signal']}"

                )

                print(

                    f"Score    : {signal['score']}/100"

                )

                print(
                    "\nReasons:"
                )

                for reason in signal["reasons"]:

                    print(
                        " \u2713",
                        reason
                    )

                print(
                    "\nTrade Status:",
                    trade_status
                )

                if risk and "risk_level" in risk:
                    print(f"Risk Level  : {risk['risk_level']}")
                    if risk.get("correlated_with"):
                        print(f"Correlation : {risk['correlation']} with {risk['correlated_with']}")

                print(
                    "\nFINAL DECISION:"
                )

                print(

                    f"Action : {final['decision']}"

                )

                print(

                    f"Score  : {final['final_score']}/100"

                )

                for reason in final["reasons"]:

                    print(
                        " \u2713",
                        reason
                    )

                if risk and trade_status == "APPROVED":

                    print(
                        "\nTrade Plan:"
                    )

                    print(
                        f"Entry      : {format_currency(risk['entry'])}"
                    )

                    print(
                        f"Capital    : {format_currency(risk['capital'])}"
                    )

                    print(
                        f"Quantity   : {format_quantity(risk['quantity'])}"
                    )

                    print(
                        f"Stop Loss  : {format_currency(risk['stop_loss'])}"
                    )

                    print(
                        f"Target     : {format_currency(risk['target'])}"
                    )

                    print(
                        f"Risk Reward: 1:{risk['risk_reward']:.2f}"
                    )

                    print(
                        f"Gross P/L  : {format_currency(risk['gross_profit'])}"
                    )

                    print(
                        f"Charges    : {format_currency(risk['charges'])}"
                    )

                    print(
                        f"Net Profit : {format_currency(risk['net_profit'])}"
                    )

                    # FinalDecisionEngine only ever returns "APPROVED
                    # BUY", "BUY WITH CAUTION", "WATCH", "REJECT", or
                    # "NO TRADE" -- the plain "BUY" this used to check
                    # for can never occur; removed as dead code.
                    if final["decision"] in (

                        "APPROVED BUY",

                        "BUY WITH CAUTION"

                    ):

                        opportunities.append({

                            "symbol": symbol,

                            "score": final["final_score"],

                            "signal": signal,

                            "risk": risk,

                            "reasons": final["reasons"]

                        })

                elif risk and trade_status == "REJECTED":

                    print(
                        "\nRisk Analysis:"
                    )

                    print(

                        f"Expected Profit : {format_currency(risk['gross_profit'])}"

                    )

                    print(

                        f"Charges         : {format_currency(risk['charges'])}"

                    )

                    print(

                        f"Net Outcome     : {format_currency(risk['net_profit'])}"

                    )

                    if risk.get("risk_reasons"):
                        for reason in risk["risk_reasons"]:
                            print(f"Reason : {reason}")
                    else:
                        print("Reason : Reward not sufficient")

                print()

            except Exception as e:

                app_logger.error(f"Error scanning {symbol}: {e}")

                print(

                    f"Error scanning {symbol}: {e}"

                )

        # =====================================================
        # SCANNER SUMMARY
        # =====================================================

        print("\n" + "-" * 60)
        print("SCANNER SUMMARY")
        print("-" * 60)
        print(f"Stocks Scanned  : {scanned_count}")
        print(f"Signals Found   : {signals_found}")
        print(f"Approved Trades : {approved_count}")
        print(f"Rejected Trades : {rejected_count}")

        if rejection_reasons:
            print("Rejection Reasons:")
            for reason, count in rejection_reasons.most_common(5):
                print(f"  {count}x  {reason}")

        print("-" * 60)

        scan_duration = round(time.perf_counter() - scan_started_at, 2)
        cache_stats = self.scanner.provider.cache_stats()

        app_logger.info(
            "Scan completed | "
            f"duration={scan_duration}s | "
            f"symbols={scanned_count} | "
            f"signals={signals_found} | "
            f"approved={approved_count} | "
            f"rejected={rejected_count} | "
            f"cache_hits={cache_stats['hits']} | "
            f"cache_misses={cache_stats['misses']}"
        )

        if DEBUG_MODE:
            print(
                f"[debug] Scan duration: {scan_duration}s "
                f"(cache hits={cache_stats['hits']}, "
                f"misses={cache_stats['misses']})"
            )

        # =====================================================
        # TOP OPPORTUNITIES (ranked)
        # =====================================================

        ranked = self.ranking.rank(opportunities)

        if ranked:
            print("\n--- TOP OPPORTUNITIES ---")
            for opp in ranked[:5]:
                print(
                    f"{opp['symbol']:<15} "
                    f"Confidence {format_percent(opp['score']):<10} "
                    f"Entry {format_currency(opp['risk']['entry']):<12} "
                    f"RR 1:{opp['risk']['risk_reward']:.2f}"
                )

        # =====================================================
        # SELECT BEST OPPORTUNITY
        # =====================================================

        print(
            "\n========== BEST OPPORTUNITY =========="
        )

        best = self.ranking.best(
            opportunities
        )

        if best is None:

            print(
                "No valid trade today"
            )

            return

        print(

            f"Symbol : {best['symbol']}"

        )

        print(

            f"Score  : {best['score']}/100"

        )

        print(
            "\nReasons:"
        )

        for reason in best["reasons"]:

            print(

                " \u2713",

                reason

            )

        self.alerts.dispatch(
            "NEW_SIGNAL",
            symbol=best["symbol"],
            score=best["score"],
            reasons="; ".join(best["reasons"]),
        )

        # =====================================================
        # DATABASE TRADE SAFETY CHECK
        # =====================================================

        open_trades = self.trade_service.get_open_trade_count()

        daily_loss = self.trade_service.get_today_loss()

        open_positions = self.portfolio_service.repository.get_open_position_count()

        permission = self.trade_manager.approve_trade(
            open_trades=open_trades,
            daily_loss=daily_loss,
            open_positions=open_positions,
        )

        if not permission["approved"]:

            print(

                "\nTrade Manager BLOCKED:",

                permission["reason"]

            )

            if "loss limit" in permission["reason"].lower():
                self.alerts.dispatch(
                    "DAILY_LOSS_LIMIT_REACHED",
                    daily_loss=daily_loss,
                )

            return

        # =====================================================
        # HUMAN APPROVAL (Phase 9 - manual trading assistant)
        #
        # INK Trader never places an order automatically. The
        # scanner, strategy manager, and risk engine only produce a
        # recommendation; a person must explicitly approve it before
        # it reaches the broker, paper or live.
        # =====================================================

        recommendation = self.trade_queue.add(
            PendingRecommendation(
                symbol=best["symbol"],
                signal=best["signal"],
                risk=best["risk"],
                reasons=best["reasons"],
                score=best["score"],
            )
        )

        print("\n" + "=" * 60)
        print("RECOMMENDATION - AWAITING HUMAN APPROVAL")
        print("=" * 60)
        print(
            f"BUY {best['symbol']}  x{format_quantity(best['risk']['quantity'])}  "
            f"@ {format_currency(best['risk']['entry'])}"
        )
        print(f"Strategy   : {best['signal'].get('strategy', 'TREND_FOLLOWING')}")
        print(f"Confidence : {format_percent(best['score'])}")
        print(f"Stop Loss  : {format_currency(best['risk']['stop_loss'])}")
        print(f"Target     : {format_currency(best['risk']['target'])}")
        print(f"Risk:Reward: 1:{best['risk']['risk_reward']:.2f}")
        print(f"Capital Required : {format_currency(best['risk']['capital'])}")
        print(f"Estimated Charges: {format_currency(best['risk']['charges'])}")

        approved = request_approval(
            f"\nApprove this trade? [y/N, {APPROVAL_TIMEOUT_SECONDS}s to respond]: ",
            timeout_seconds=APPROVAL_TIMEOUT_SECONDS,
        )

        if approved is None:
            recommendation.status = "PENDING_APPROVAL"
            print(
                "\nNo response received (no interactive terminal, or timed out). "
                "Trade NOT executed -- it remains in the queue for manual review."
            )
            return

        if not approved:
            recommendation.status = "DECLINED"
            print("\nTrade declined. Not executed.")
            return

        recommendation.status = "APPROVED"

        # =====================================================
        # EXECUTE THROUGH THE BROKER
        # =====================================================

        order = self.execution_engine.execute_buy(
            best["symbol"],
            best["signal"],
            best["risk"],
            reasons=best["reasons"],
        )

        if order.status != "FILLED":

            print(

                f"\nOrder not filled: {order.reason}"

            )

            return

        print(

            "\nDatabase : Best Trade Saved"

        )

        # A single dispatch reaches every configured channel (console,
        # email, Telegram-once-configured) -- there used to be a
        # second, separate direct email send here that duplicated
        # this one on every trade. See AlertDispatcher/EmailAlertChannel.
        self.alerts.dispatch(
            "TRADE_EXECUTED",
            symbol=best["symbol"],
            entry=order.filled_price,
            quantity=order.filled_quantity,
            stop_loss=best["risk"]["stop_loss"],
            target=best["risk"]["target"],
            confidence=best["score"],
            expected_profit=best["risk"]["net_profit"],
        )

    def _handle_exit_signal(self, symbol, exit_signal):

        print(
            "\nEXIT SIGNAL"
        )

        print(
            f"Symbol : {symbol}"
        )

        print(
            f"Action : {exit_signal['action']}"
        )

        print(
            f"Reason : {exit_signal['reason']}"
        )

        print(
            f"Price  : {format_currency(exit_signal['price'])}"
        )

        pnl = exit_signal.get("profit", exit_signal.get("loss", 0))

        print(
            f"P/L    : {format_currency(pnl)}"
        )

        event = "TARGET_ACHIEVED" if "TARGET" in exit_signal["reason"] else (
            "TRAILING_STOP_HIT" if "TRAILING" in exit_signal["reason"] else "STOP_LOSS_HIT"
        )

        # See the note in _process_best_opportunity: one dispatch call
        # reaches every configured channel, including email. There
        # used to be a second, separate direct email send here too.
        self.alerts.dispatch(
            event,
            symbol=symbol,
            price=exit_signal["price"],
            reason=exit_signal["reason"],
            pnl=pnl,
        )

    # =====================================================
    # DASHBOARD (console)
    # =====================================================

    def show_dashboard(self, capital, open_symbols):

        summary = self.portfolio_service.get_summary()

        stats = self.analytics_service.get_statistics()

        daily_loss = self.trade_service.get_today_loss()

        market = self.scanner.market_context.get_context()

        print("\n")
        print("#" * 60)
        print(f"#  INK TRADER DASHBOARD  ({MODE} MODE)")
        print("#" * 60)

        print("\n--- ACCOUNT ---")
        print(f"Available Balance : {format_currency(capital)}")
        print(f"Invested          : {format_currency(summary['invested'])}")
        print(f"Daily P/L (loss)  : {format_currency(daily_loss)}")
        print(f"Total Net P/L     : {format_currency(stats['net_profit'])}")

        print("\n--- MARKET ---")
        print(f"NIFTY     : {market['nifty']['trend'] if market['nifty'] else 'N/A'}")
        print(f"BANKNIFTY : {market['banknifty']['trend'] if market['banknifty'] else 'N/A'}")
        print(f"Condition : {market['condition']}")
        print(generate_commentary(market))

        print("\n--- OPEN TRADES ---")
        if open_symbols:
            for position in self.portfolio_service.get_open_positions():
                trade = self.trade_service.repository.get_open_trade(position.symbol)
                sl = trade.stop_loss if trade else None
                trailing = trade.trailing_stop if (trade and trade.trailing_stop) else None
                target = trade.target if trade else None
                print(
                    f"{position.symbol:<15} "
                    f"Entry {format_currency(position.average_price):<12} "
                    f"Current {format_currency(position.current_price):<12} "
                    f"SL {format_currency(sl):<12} "
                    f"Trail {format_currency(trailing):<12} "
                    f"Target {format_currency(target)}"
                )
        else:
            print("No open positions")

        pending = self.trade_queue.pending()
        if pending:
            print("\n--- TRADE QUEUE (awaiting human approval) ---")
            for rec in pending:
                print(
                    f"{rec.symbol:<15} Confidence {rec.score}% "
                    f"Entry {format_currency(rec.risk['entry'])} "
                    f"Stop {format_currency(rec.risk['stop_loss'])} "
                    f"Target {format_currency(rec.risk['target'])} "
                    f"(queued {rec.created_at:%H:%M:%S})"
                )

        print("=" * 60)

    def show_portfolio_summary(self):

        summary = self.portfolio_service.get_summary()

        print("\n")

        print("=" * 35)

        print("PORTFOLIO SUMMARY")

        print("=" * 35)

        print(

            f"Open Positions : {summary['open_positions']}"

        )

        print(

            f"Invested       : {format_currency(summary['invested'])}"

        )

        print(

            f"Current Value  : {format_currency(summary['current_value'])}"

        )

        print(

            f"Unrealized P/L : {format_currency(summary['unrealized_profit'])}"

        )

        print("=" * 35)

    def show_trade_analytics(self):

        stats = self.analytics_service.get_statistics()

        print("\n")

        print("=" * 35)

        print("TRADE ANALYTICS")

        print("=" * 35)

        print(

            f"Total Trades  : {stats['total_trades']}"

        )

        print(

            f"Open Trades   : {stats['open_trades']}"

        )

        print(

            f"Closed Trades : {stats['closed_trades']}"

        )

        print(

            f"Wins          : {stats['wins']}"

        )

        print(

            f"Losses        : {stats['losses']}"

        )

        print(

            f"Win Rate      : {format_percent(stats['win_rate'])}"

        )

        print(

            f"Gross Profit  : {format_currency(stats['gross_profit'])}"

        )

        print(

            f"Charges       : {format_currency(stats['charges'])}"

        )

        print(

            f"Net Profit    : {format_currency(stats['net_profit'])}"

        )

        print(

            f"Average Win   : {format_currency(stats['average_win'])}"

        )

        print(

            f"Average Loss  : {format_currency(stats['average_loss'])}"

        )

        print(

            f"Best Trade    : {stats['best_trade']} "
            f"({format_currency(stats['best_trade_pnl'])})"

        )

        print(

            f"Worst Trade   : {stats['worst_trade']} "
            f"({format_currency(stats['worst_trade_pnl'])})"

        )

        print("=" * 35)
