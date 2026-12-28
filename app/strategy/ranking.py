class TradeRanking:


    def rank(self, opportunities):

        return sorted(
            opportunities,
            key=lambda x: x["score"],
            reverse=True
        )


    def best(self, opportunities):

        ranked = self.rank(opportunities)

        if not ranked:
            return None

        return ranked[0]