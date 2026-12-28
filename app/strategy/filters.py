class TradeFilter:

    def validate(self, row):

        if row is None:
            return False

        price = row["Close"]

        if price < 1:
            return False

        if price > 350:
            return False

        if row["RVOL"] < 1.20:
            return False

        if row["ATR"] < 0.20:
            return False

        return True