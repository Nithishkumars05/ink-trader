from app.models.trade import Trade
from app.repositories.base_repository import BaseRepository



class TradeRepository(BaseRepository):


    def get_open_trade(self, symbol):

        return (

            self.db.query(Trade)

            .filter(

                Trade.symbol == symbol,

                Trade.status == "OPEN"

            )

            .first()

        )



    def get_open_trades(self):

        return (

            self.db.query(Trade)

            .filter(

                Trade.status == "OPEN"

            )

            .all()

        )



    def get_trade_history(self):


        return (

            self.db.query(Trade)

            .order_by(

                Trade.id.desc()

            )

            .all()

        )