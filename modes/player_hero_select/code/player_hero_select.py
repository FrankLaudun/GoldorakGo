from mpf.core.mode import Mode


class PlayerHeroSelect(Mode):

    def mode_start(self, **kwargs):
        self.add_mode_event_handler(
            "player_add_request",
            self._player_add_request
        )

    def _player_add_request(self, **kwargs):
        game = self.machine.game

        if not game or not game.player:
            return False

        return (
            game.player.number == 1
            and game.player.ball <= 1
        )
