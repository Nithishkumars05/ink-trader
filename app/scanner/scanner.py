from app.config.settings import HTF_INTERVAL, HTF_PERIOD, LTF_INTERVAL, LTF_PERIOD, REQUIRE_HTF_CONFIRMATION
from app.providers.yahoo_provider import YahooProvider
from app.indicators.engine import IndicatorEngine
from app.strategy.strategy_manager import StrategyManager
from app.strategy.final_decision import FinalDecisionEngine
from app.strategy.timeframe_confirmation import confirms_long_entry, get_htf_trend
from app.risk.advanced_risk_engine import AdvancedRiskEngine
from app.risk.trade_filter import TradeQualityFilter
from app.market.market_provider import MarketProvider
from app.market.market_analyzer import MarketAnalyzer
from app.market.context import MarketContext
from app.utils.logger import app_logger


class MarketScanner:

    def __init__(self, capital):

        self.provider = YahooProvider()

        self.indicators = IndicatorEngine()

        self.strategy_manager = StrategyManager()

        self.risk_engine = AdvancedRiskEngine(capital)

        self.trade_filter = TradeQualityFilter()

        self.final_decision = FinalDecisionEngine()

        self.market_context = MarketContext(
            MarketProvider(),
            MarketAnalyzer()
        )

    def update_capital(self, capital):
        """Refresh available capital before each scan cycle so position
        sizing reflects funds actually free right now, not the capital
        available when the scanner was first created."""

        self.risk_engine.capital = capital

    def update_open_positions(self, symbols):
        self.risk_engine.update_open_positions(symbols)

    def scan_stock(self, symbol):

        history = self.provider.get_history(
            symbol,
            period=LTF_PERIOD,
            interval=LTF_INTERVAL,
        )

        if history.empty:
            return None

        latest = self.indicators.calculate(history)

        if latest is None:
            return None

        market = self.market_context.get_context()

        signal = self.strategy_manager.generate(
            latest,
            market_condition=market["condition"],
        )

        if signal is None:
            return None

        # =====================================================
        # MULTI-TIMEFRAME CONFIRMATION (15m trend vs 5m entry)
        # =====================================================

        htf_trend = None

        if REQUIRE_HTF_CONFIRMATION:

            htf_history = self.provider.get_history(
                symbol,
                period=HTF_PERIOD,
                interval=HTF_INTERVAL,
            )

            htf_trend = get_htf_trend(htf_history)

            if signal["signal"] in ("BUY", "STRONG BUY") and not confirms_long_entry(htf_trend):

                signal["signal"] = "WAIT"
                signal["reasons"].append(
                    f"Rejected: {HTF_INTERVAL} trend is {htf_trend}, disagrees with {LTF_INTERVAL} entry"
                )

        risk = None

        trade_status = "NOT EVALUATED"

        # Gate on the same condition application.py uses to count
        # "signals found": a WAIT signal (including one just flipped
        # from BUY/STRONG BUY by the HTF veto above) can never become
        # a real trade -- FinalDecisionEngine forces "NO TRADE" for
        # it regardless of risk/trade_status. Computing risk and an
        # APPROVED/REJECTED verdict for it anyway wasted work and,
        # worse, made the scanner's Approved/Rejected counters
        # inconsistent with Signals Found (e.g. "Signals Found: 0" but
        # "Approved: 3" was possible before this fix, since score
        # survives the WAIT override untouched).
        if signal["score"] >= 60 and signal["signal"] in ("STRONG BUY", "BUY", "WATCH"):

            try:
                risk = self.risk_engine.calculate(
                    latest,
                    symbol=symbol,
                )
            except Exception as exc:
                app_logger.warning(f"Risk calculation failed for {symbol}: {exc}")
                risk = None

            if self.trade_filter.validate(risk):
                trade_status = "APPROVED"
            else:
                trade_status = "REJECTED"

        final = self.final_decision.calculate(
            signal,
            risk,
            market
        )

        return {

            "market": latest,

            "signal": signal,

            "risk": risk,

            "trade_status": trade_status,

            "final": final,

            "market_context": market,

            "htf_trend": htf_trend,

        }
