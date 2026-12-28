from app.indicators.engine import IndicatorEngine
from app.risk.risk_engine import RiskEngine
from app.risk import risk_scoring


def test_risk_engine_sizes_position_within_capital(uptrend_history):
    engine = IndicatorEngine()
    row = engine.calculate(uptrend_history)

    risk_engine = RiskEngine(capital=1670)
    risk = risk_engine.calculate(row)

    assert risk is not None
    assert risk["required_capital"] <= risk["capital"] + 1  # tiny rounding slack
    assert risk["quantity"] >= 1
    assert risk["stop_loss"] < risk["entry"] < risk["target"]
    assert risk["risk_reward"] > 0


def test_risk_engine_charges_include_stt():
    engine = RiskEngine(capital=5000)
    charges = engine.calculate_charges(100, 106, 10)
    # brokerage(20) + exchange + sebi + stt + gst should exceed just brokerage
    assert charges > 20


def test_risk_scoring_flags_high_concentration():
    row = {"Close": 100, "ATR": 0.5, "RVOL": 1.2}
    risk = {"capital": 1000, "required_capital": 950, "risk_reward": 2.0}
    level, reasons = risk_scoring.assess(row, risk)
    assert level in ("MEDIUM", "HIGH")
    assert any("concentration" in r.lower() for r in reasons)


def test_risk_scoring_low_risk_case():
    row = {"Close": 200, "ATR": 0.5, "RVOL": 1.0}
    risk = {"capital": 10000, "required_capital": 2000, "risk_reward": 2.5}
    level, _ = risk_scoring.assess(row, risk)
    assert level == "LOW"
