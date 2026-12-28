from app.config.settings import MAX_CORRELATION
from app.providers.yahoo_provider import YahooProvider
from app.risk import correlation, risk_scoring
from app.risk.risk_engine import RiskEngine


class AdvancedRiskEngine:
    """
    Wraps the original RiskEngine (unchanged, still handles the core
    ATR-stop / capital-based position sizing and Indian brokerage
    charges) and adds:

    - risk scoring (LOW / MEDIUM / HIGH)
    - volatility-based position size adjustment (MEDIUM -> half size)
    - rejection of HIGH risk setups
    - correlation check against currently open positions
    """

    def __init__(self, capital):
        self.base = RiskEngine(capital)
        self.provider = YahooProvider()
        self.open_symbols = []

    @property
    def capital(self):
        return self.base.capital

    @capital.setter
    def capital(self, value):
        self.base.capital = value

    def update_open_positions(self, symbols):
        self.open_symbols = symbols

    def calculate(self, row, symbol=None):

        risk = self.base.calculate(row)

        if risk is None:
            return None

        level, reasons = risk_scoring.assess(row, risk)

        risk["risk_level"] = level
        risk["risk_reasons"] = reasons
        risk["approved"] = True

        if level == "HIGH":
            risk["approved"] = False
            return risk

        if level == "MEDIUM":
            # Halve position size rather than reject outright -- still
            # tradeable, just smaller.
            reduced_qty = max(1, risk["quantity"] // 2)

            if reduced_qty != risk["quantity"]:
                risk = self._resize(row, risk, reduced_qty)
                risk["risk_level"] = level
                risk["risk_reasons"] = reasons
                risk["approved"] = True

        if symbol and self.open_symbols:

            corr, corr_symbol = correlation.max_correlation(
                symbol, self.provider, self.open_symbols
            )

            risk["correlation"] = round(corr, 2)
            risk["correlated_with"] = corr_symbol

            if abs(corr) > MAX_CORRELATION:
                risk["approved"] = False
                risk["risk_reasons"] = risk["risk_reasons"] + [
                    f"Too correlated with open position {corr_symbol} ({corr:.2f})"
                ]

        return risk

    @staticmethod
    def _resize(row, risk, new_quantity):
        """Recompute all derived risk fields for a smaller quantity."""

        entry = risk["entry"]
        stop_loss = risk["stop_loss"]
        target = risk["target"]

        risk = dict(risk)
        risk["quantity"] = new_quantity
        risk["required_capital"] = round(entry * new_quantity, 2)

        gross_profit = (target - entry) * new_quantity
        gross_loss = (entry - stop_loss) * new_quantity

        risk_engine = RiskEngine(risk["capital"])
        charges = risk_engine.calculate_charges(entry, target, new_quantity)

        risk["gross_profit"] = round(gross_profit, 2)
        risk["gross_loss"] = round(gross_loss, 2)
        risk["charges"] = round(charges, 2)
        risk["net_profit"] = round(gross_profit - charges, 2)

        return risk
