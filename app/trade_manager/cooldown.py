from datetime import datetime, timedelta

from app.config.settings import COOLDOWN_MINUTES


class CooldownManager:


    def __init__(self):

        self.cooldown_minutes = COOLDOWN_MINUTES



    def allowed(self, last_exit_time):

        if last_exit_time is None:

            return True


        current_time = datetime.now()


        difference = (
            current_time - last_exit_time
        )


        if difference >= timedelta(
            minutes=self.cooldown_minutes
        ):

            return True


        return False