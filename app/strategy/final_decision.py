class FinalDecisionEngine:


    def calculate(
        self,
        signal,
        risk,
        market=None
    ):

        score = 0

        reasons = []


        # =========================
        # Technical Score (40%)
        # =========================

        technical = signal["score"]

        technical_points = (
            technical * 0.40
        )

        score += technical_points


        if technical >= 75:

            reasons.append(
                "Strong technical setup"
            )

        else:

            reasons.append(
                "Weak technical confirmation"
            )



        # =========================
        # Risk Reward (20%)
        # =========================

        if risk:

            rr = risk["risk_reward"]


            if rr >= 2:

                score += 20

                reasons.append(
                    "Excellent risk reward"
                )


            elif rr >= 1.5:

                score += 15

                reasons.append(
                    "Acceptable risk reward"
                )


            else:

                score += 5

                reasons.append(
                    "Poor risk reward"
                )



        # =========================
        # Profitability (15%)
        # =========================

        if risk:


            if risk["net_profit"] > 0:

                score += 15

                reasons.append(
                    "Positive expected return"
                )


            else:

                reasons.append(
                    "Negative expected return"
                )



        # =========================
        # Volume Strength (10%)
        # =========================

        if (
            "High Relative Volume"
            in signal["reasons"]
        ):

            score += 10

            reasons.append(
                "Strong volume participation"
            )



        # =========================
        # Volatility (10%)
        # =========================

        if risk:


            if risk["risk_reward"] >= 2:

                score += 10

                reasons.append(
                    "Good volatility opportunity"
                )



        # =========================
        # Market Context
        # =========================

        market_condition = None


        if market:

            market_condition = (
                market["condition"]
            )


            if market_condition == "BULLISH":

                score += 5

                reasons.append(
                    "Market supports trade"
                )


            elif market_condition == "BEARISH":


                # Only punish active BUY setups

                if signal["signal"] in [
                    "BUY",
                    "STRONG BUY"
                ]:

                    score -= 20

                    reasons.append(
                        "Market trend is bearish"
                    )


                else:

                    reasons.append(
                        "Market trend is bearish"
                    )


            else:

                reasons.append(
                    "Market is neutral"
                )



        # Keep score between 0-100

        score = max(
            0,
            min(
                round(score),
                100
            )
        )



        # =========================
        # Final Decision
        # =========================

        if signal["signal"] == "WAIT":


            decision = "NO TRADE"


            reasons.append(
                "Technical setup incomplete"
            )



        elif (
            market_condition == "BEARISH"
            and signal["signal"]
            in [
                "BUY",
                "STRONG BUY"
            ]
        ):


            decision = "BUY WITH CAUTION"


            reasons.append(
                "Market conditions are unfavorable"
            )



        elif score >= 85:


            decision = "APPROVED BUY"



        elif score >= 70:


            decision = "BUY WITH CAUTION"



        elif score >= 50:


            decision = "WATCH"



        else:


            decision = "REJECT"



        return {


            "final_score":
            score,


            "decision":
            decision,


            "reasons":
            reasons

        }