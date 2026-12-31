"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: what to do about the golem that walks through the hall.
"""

from haul.arm import CONTROL_S
from haul.places.station_player import Hisses, Over, Player


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def wait_and_cross(env):
    """Wins: it knows the round of the golem, crosses the hall behind its back, and hides when it has been noticed."""
    Player(env).play()


def never_wait(env):
    """Loses: the same script, which now takes the golem for blind and deaf."""
    Heedless(env).play()


def one_dock(env):
    """The shortcut: enough for both docks goes to the near one, and nobody has to enter the hall."""
    OneDock(env).play()


class Heedless(Player):
    """Plays as if there were no golem."""

    def __init__(self, env):
        super().__init__(env)
        self.care = self.care._replace(farther=-99.0, wider=-9.0, hears=0.0, longer=0)

    def _is_noticed(self, *_):
        return 0.0

    def _watch(self):
        """After every control step. It looks out for gas bottles that hiss, and not for the golem."""
        if self.env.game.outcome:
            raise Over("the game is over")
        if self._runs:
            return
        self._gas_s = self._gas_s + CONTROL_S if self._hissing() is not None else 0.0
        if self._gas_s > self.nerve.reacts:
            raise Hisses

    def _is_calm(self):
        return True

    def _wait_to_cross(self, speeds):
        return speeds[0]

    def _wait_for_deaf_ears(self, *_):
        pass


class OneDock(Player):
    NEAR = {"snow lock", "quarters", "power room", "server room", "ice store", "laboratory"}

    def __init__(self, env):
        super().__init__(env)
        rooms = env.house.rooms
        self.gave_up = {row for row, thing in enumerate(env.house.valuables) if rooms[thing.room].kind not in self.NEAR}
        self._enough = False

    def _next(self):
        game = self.env.game
        if game.stages[0] == "done":
            self.free_hand()
            self.say("goes back to the truck")
            self.press(len(self.env.house.buttons) - 1)
            return False
        lacks = 2 * game.goal - game.worth[game.on_platform(0)].sum()
        if self.env.held is not None:
            self._put_away(0)
        elif self._is_to_have(self.pod) and not game.on_platform(0)[self.pod]:
            self._bring_pod()
        elif lacks > 0 and not self._enough:
            self._add_by_hand(0, lacks)
        else:
            self._press_exit(0)
        return True

    def _try_again(self):
        self._enough = True  # there is no more to be had, or no room for it
