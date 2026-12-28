class DecisionEngine:

    def decide(self, score):

        if score >= 90:
            return "STRONG BUY"

        if score >= 75:
            return "BUY"

        if score >= 60:
            return "WATCH"

        return "WAIT"