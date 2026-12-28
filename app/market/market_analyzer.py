import pandas as pd


class MarketAnalyzer:


    def calculate(self, data):


        if data.empty:

            return None



        close = data["Close"]



        if isinstance(close, pd.DataFrame):

            close = close.iloc[:,0]



        ema9 = (
            close
            .ewm(span=9)
            .mean()
            .iloc[-1]
        )


        ema21 = (
            close
            .ewm(span=21)
            .mean()
            .iloc[-1]
        )



        current = close.iloc[-1]



        if current > ema9 > ema21:

            trend = "BULLISH"


        elif current < ema9 < ema21:

            trend = "BEARISH"


        else:

            trend = "NEUTRAL"



        return {

            "price":
            round(float(current),2),


            "ema9":
            round(float(ema9),2),


            "ema21":
            round(float(ema21),2),


            "trend":
            trend

        }