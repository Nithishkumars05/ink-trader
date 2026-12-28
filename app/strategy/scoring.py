class ScoreEngine:

    def calculate(self, row):

        score = 0
        reasons = []

        # EMA
        if row["EMA9"] > row["EMA21"]:
            score += 20
            reasons.append("EMA Bullish")

        # MACD
        if row["MACD"] > row["MACD_SIGNAL"]:
            score += 20
            reasons.append("MACD Bullish")

        # RSI
        if 55 <= row["RSI"] <= 68:
            score += 15
            reasons.append("Healthy RSI")

        # VWAP
        if row["Close"] > row["VWAP"]:
            score += 15
            reasons.append("Above VWAP")

        # Relative Volume
        if row["RVOL"] >= 1.5:
            score += 15
            reasons.append("High Relative Volume")

        # ATR
        if row["ATR"] >= 0.5:
            score += 10
            reasons.append("Good Volatility")

        # Price Range
        if row["Close"] <= 350:
            score += 5

        return score, reasons