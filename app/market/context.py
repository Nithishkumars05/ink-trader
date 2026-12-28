class MarketContext:


    def __init__(
        self,
        provider,
        analyzer
    ):


        self.provider = provider

        self.analyzer = analyzer



    def get_context(self):


        nifty_data = (
            self.provider
            .get_history("^NSEI")
        )


        bank_data = (
            self.provider
            .get_history("^NSEBANK")
        )



        nifty = (
            self.analyzer
            .calculate(nifty_data)
        )


        bank = (
            self.analyzer
            .calculate(bank_data)
        )



        bullish = 0

        bearish = 0



        for item in [nifty, bank]:


            if item is None:

                continue



            if item["trend"] == "BULLISH":

                bullish += 1



            elif item["trend"] == "BEARISH":

                bearish += 1



        if bullish == 2:

            condition = "BULLISH"


        elif bearish == 2:

            condition = "BEARISH"


        else:

            condition = "NEUTRAL"



        return {


            "condition":
            condition,


            "nifty":
            nifty,


            "banknifty":
            bank

        }