"""The script that wins in the arctic station. It knows the round of the golem and what it sees: it crosses the
hall behind its back, waits behind the machines, and runs when it has been noticed all the same.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace
from typing import NamedTuple

import numpy as np

from haul.arm import CONTROL_S
from haul.body import DRIVE_ACCELERATION, hand_down
from haul.cart import BAR, BEHIND
from haul.env import Haul
from haul.house import PLATFORM, SIDES
from haul.perils import LOUD
from haul.places.station import Golem
from haul.places.station_gas import Gas
from haul.places.station_round import BOLD, HORIZON, TICK, Care, Leg, Now, Plan, Sneak, lane
from haul.places.station_round import CAREFUL as WARY
from haul.player import BETWEEN, CAREFUL, DROPS_AT, OVER_BAR, STANDS, Manner, NotEnough, Stuck
from haul.player import Player as Before
from haul.robot import CLOSEST, STEP_BACK
from haul.rules import COUNTDOWN_S, SETTLE_S
from haul.shapes import Box
from haul.turns import Pose, yaw_of
from haul.ways import along

NORTH = math.pi / 2
WAITS_AT, DOCKS_AT = -3.1, 23.09  # y of the robot that holds the cart: out of the golem's sight, and in Dock B
POD_WAY = (10.75, 5.95), (12.0, 5.95), (12.0, 0.0), (6.0, 0.0), (6.0, -6.15)  # for the middle of the cryo pod
POD_LAGS = math.radians(7)  # so far its bar turns in the hand before it turns with it
QUICK = 60.0  # dollars a second, for which it takes something along before it crosses the hall
GUARD = Care(0.1, math.radians(3), 0.0, 0)  # what a careful player looks at while it handles things
PACE = 0.72  # m/s, with corners and all, when it runs


class Nerve(NamedTuple):
    """How a player behaves towards the golem and the bottles. The numbers are our own."""

    careful: bool
    late: float  # seconds by which it misjudges where the golem is, as a standard deviation
    patience: float  # seconds that it waits at most
    reacts: float  # seconds until it runs
    aims: int  # how often it corrects the direction of the pod
    wits: float  # how often it runs into the best room and not into the next best, and so on


NERVE = Nerve(True, 0.0, 200.0, 0.3, 4, 1.0)


class Noticed(Exception):
    """The golem is after the robot."""


class Hisses(Exception):
    """A gas bottle next to the robot is about to explode."""


class Exposed(Exception):
    """The golem is about to look where the robot stands."""


class CutOff(Exception):
    """The golem gets in the way of a robot that runs."""


class Over(Stuck):
    """The game has ended."""


class Player(Before):
    def __init__(self, env: Haul, manner: Manner = CAREFUL, tell=print, luck: int = 0):
        super().__init__(env, replace(manner, high=max(manner.high, 0.10)), tell, luck)
        self.nerve = NERVE
        self.care = WARY if self.nerve.careful else BOLD
        self.golem = next(p for p in env.perils if isinstance(p, Golem))
        self.gas = next(p for p in env.perils if isinstance(p, Gas))
        self.sneak = Sneak(env.house, self.ways)
        self.docks = [env.house.rooms[cell].middle for cell in env.house.exits]
        self.pod = next(row for row, v in enumerate(env.house.valuables) if v.kind.bar)
        self.refuges = self._find_refuges()
        self._stays, self._tail = 8.0, None  # seconds at the end of a way, or the places after it
        self._late = 0.0
        self._hot_s = self._gas_s = 0.0
        self._runs = self._drives = False
        self._run: tuple[float, np.ndarray] | None = None  # when it began to run, and where it is every 0.1 s from then on
        self._turned_s = self._ticks = 0
        self._pod_tries = self._cleared = self._cart_tries = 0
        self._stands: dict[tuple, tuple | None] = {}

    # ---------------------------------------------------------------- the whole game

    def play(self) -> None:
        self.begin()
        self.env.watch = self._watch
        todo, troubles = self._next, 0
        try:
            while True:
                try:
                    if todo() is False:
                        return
                    todo = self._next
                except Over:
                    return
                except Noticed:
                    todo = self._flee
                except Hisses:
                    todo = self._dodge
                except Exposed:
                    todo = self._slip_away
                except NotEnough:
                    raise
                except Stuck as trouble:
                    troubles += 1
                    if troubles > 16:
                        raise
                    self._tell(f"[{self.env.game.time:6.1f} s] TROUBLE {trouble}")
                    todo = self._recover
        finally:
            self.env.watch = None

    def say(self, text: str) -> None:
        if self.env.game.outcome:
            raise Over("the game is over")
        super().say(text)

    def _next(self) -> bool:
        """Do the next thing that has to be done, whatever has happened before."""
        stages = self.env.game.stages
        if stages[0] != "done":
            self._first_exit()
        elif stages[1] != "done":
            self._second_exit()
        else:
            self.free_hand()
            self.leave()
            return False
        return True

    def _first_exit(self) -> None:
        """The pod goes to Dock A, and the cart gets its first load meanwhile."""
        env, game = self.env, self.env.game
        cart_in = env.house.room_at(env.cart.at)
        if env.held is not None:
            self._put_away(0)
        elif cart_in == (0, -1) and self._cart_stands():
            self.take_cart()
            self.push_to((0, 0))
            self.let_go()
        elif cart_in == (0, 0) and self._cart_stands() and self._is_to_have(row := self._row("fire extinguisher")):
            self._load(row)
        elif self._is_to_have(self.pod) and not game.on_platform(0)[self.pod]:
            self._bring_pod()
        elif (lacks := game.goal - game.worth[game.on_platform(0)].sum()) > 0:
            self._add_by_hand(0, lacks)
        else:
            self._press_exit(0)

    def _second_exit(self) -> None:
        """The cart has to get through the hall, and then it is filled where it stands."""
        env, game = self.env, self.env.game
        at_dock = self._in_dock()
        lacks = 1.01 * game.goal - game.worth[game.on_platform(1)].sum()
        if env.held is not None:
            self._put_away(1)
        elif lacks > 0 and self._cart_serves() and not at_dock:
            if env.cart.at[1] < 3 and not self.has_cart:
                row, rate = self._best(lacks - game.cart_worth, south=True)
                if row is not None and rate > QUICK:
                    return self._load(row)
            self._cross()
        elif lacks > 0 and self._cart_serves():
            self.let_go()
            row, _ = self._best(lacks)
            self._load(row) if row is not None else self._try_again()
        elif lacks > 0:
            self._add_by_hand(1, lacks)
        else:
            self.let_go()
            self._press_exit(1)

    def _load(self, row: int) -> None:
        """Fetch a thing and put it into the cart, or beside it if there is no room and that will do."""
        self.let_go()
        if not self._bring(row) and not (self.env.held == row and self._in_dock() and self._put_on(1, row)):
            self.gave_up.add(row)
            self.say(f"gives up on the {self.name(row)}")
            self.drop()

    def _put_away(self, number: int) -> None:
        """Something is in the hand after a flight, or because nothing better came of it."""
        row = self.env.held
        if row in self.gave_up or not ((self._cart_serves() and self.stow(row)) or (self.env.held == row and (number == 0 or self._in_dock() or not self._cart_serves()) and self._put_on(number, row))):
            self.drop()

    def _in_dock(self) -> bool:
        """Whether the cart is where the second press takes what is in it."""
        return bool(np.abs(self.env.cart.at[:2] - self.docks[1]).max() < 0.40)

    def _add_by_hand(self, number: int, lacks: float) -> None:
        """One more thing for a platform, without the cart."""
        self.let_go()
        row, _ = self._best(lacks, south=number == 0)
        if row is None and number == 0:
            row, _ = self._best(lacks)
        if row is None:
            return self._try_again()
        if not (self.fetch(row) and self._put_on(number, row)):
            self.gave_up.add(row)
            self.drop()

    def _try_again(self) -> None:
        self._cleared += 1
        if not self.gave_up or self._cleared > 3:
            raise NotEnough("not enough is left in the house")
        self.gave_up.clear()

    def _recover(self) -> None:
        """Let go of whatever it is, and begin anew."""
        self.has_cart = self.has_cart and self.env.holds_cart
        self.body.stay()
        if self.env.at_bar == self.pod:
            self._let_pod_go()
        else:
            self.free_hand()
        self._step_clear()

    def _step_clear(self) -> None:
        """Away from what it stands too close to, or it finds no way from here."""
        others, (x, y, turn) = self._others(), self.body.base
        if self.has_cart or self.env.at_bar is not None or self.ways.free([(x, y)], others)[0] >= CLOSEST:
            return
        turns = np.arange(16) * math.tau / 16
        for far in (0.3, 0.5, 0.7, 0.9):
            spots = np.array((x, y)) + far * np.column_stack([np.cos(turns), np.sin(turns)])
            room = self.ways.free(spots, others)
            if room.max() >= CLOSEST + 0.03:
                self.body.go(*spots[int(np.argmax(room))], turn, 0.4)
                return

    def _cart_stands(self) -> bool:
        return self.env.cart.turn[2, 2] > STANDS

    def _cart_serves(self) -> bool:
        """Whether it is still worth something, or has been left somewhere."""
        return self._cart_stands() and self._cart_tries < 3

    def _row(self, name: str) -> int:
        return next(row for row, v in enumerate(self.env.house.valuables) if v.kind.name == name)

    def _is_to_have(self, row: int) -> bool:
        game = self.env.game
        return bool(game.there[row] and not game.in_cart[row] and row not in self.gave_up)

    def _best(self, lacks: float, south: bool = False) -> tuple[int | None, float]:
        """The thing that brings most for the time that it takes, and how many dollars a second."""
        env, game = self.env, self.env.game
        here, best = env.robot[:2], (None, 0.0)
        on_platforms = game.on_platform(0) | game.on_platform(1)
        rows = [row for row in np.flatnonzero(game.there & ~game.in_cart & ~on_platforms) if row not in self.gave_up and env.house.valuables[row].kind.bar is None and env.thing(row).turn[2, 2] > 0.97]
        if south:
            rows = [row for row in rows if env.thing(row).at[1] < 3 and env.thing(row).at[0] > -9]
        to = env.cart.at[:2] if self._cart_serves() else self.docks[1]

        def worth_it(row: int, seconds: float) -> float:
            return min(float(game.worth[row]), max(lacks, 1000.0)) / seconds

        def far(row: int) -> float:
            at = env.thing(row).at[:2]
            return 1.25 * float(np.linalg.norm(at - here) + np.linalg.norm(at - to)) / self.manner.drive

        rows = sorted(rows, key=lambda row: -worth_it(row, 28 + far(row)))[:7]
        ahead, others = self._ahead(), self._others()
        for row in rows:
            seconds = 28 + far(row)
            if self.nerve.careful:
                if (stand := self._stand_once(row)) is None:
                    continue
                x, y, turn = stand
                tail = np.repeat([[x, y]], round(13 / TICK), axis=0)
                plan = self.sneak.plan(ahead, here, (x - STEP_BACK * math.cos(turn), y - STEP_BACK * math.sin(turn)), tail, self.care, others)
                if plan is None:
                    continue
                seconds = plan.arrives + 28 + 1.25 * float(np.linalg.norm(np.array([x, y]) - to)) / self.manner.drive
            rate = worth_it(int(row), seconds) * self._luck.uniform(0.85, 1.15)
            if rate > best[1]:
                best = int(row), rate
        return best

    def _stand_once(self, row: int):
        key = row, *np.round(self.env.thing(row).at, 2).tolist()
        if key not in self._stands:
            self._stands[key] = self.stand_for(row)
        return self._stands[key]

    # ---------------------------------------------------------------- how long it stays where it goes

    def fetch(self, row: int) -> bool:
        self._stays = 13.0
        return super().fetch(row)

    def stow(self, row: int) -> bool:
        self._stays = 13.0
        return super().stow(row)

    def take_cart(self) -> None:
        self._stays = 11.0
        super().take_cart()

    def push_down(self, wanted) -> None:
        self._stays = 8.0
        super().push_down(wanted)

    # ---------------------------------------------------------------- the golem

    def _watch(self) -> None:
        """After every control step."""
        if self.env.game.outcome:
            raise Over("the game is over")
        if self._runs:
            self._ticks += 1
            if self._run and self._ticks % 20 == 0:
                self._look_ahead()
            return
        self._hot_s = self._hot_s + CONTROL_S if self._is_after_it() else 0.0
        if self._hot_s > self.nerve.reacts:
            raise Noticed
        self._gas_s = self._gas_s + CONTROL_S if self._hissing() is not None else 0.0
        if self._gas_s > self.nerve.reacts:
            raise Hisses
        if self.nerve.careful and not (self._drives or self.has_cart) and self.golem.mood == "roams":
            self._ticks += 1
            if self._ticks % 25 == 0 and self.env.at_bar is None:
                rows = self._ahead(3.5)
                if self.sneak.exposed(rows, np.repeat([self.env.robot[:2]], len(rows), axis=0), 0, GUARD) > 0.45:
                    raise Exposed

    def _look_ahead(self) -> None:
        """While it runs: whether it still gets by."""
        began, places = self._run
        time, golem = self.env.game.time, self.golem._at
        first = max(0, int((time - began) / 0.1))
        if time - self._turned_s < 1.2 or first + 1 >= len(places) or self.golem.mood in ("strikes", "rests", "stunned"):
            return
        soon = np.linalg.norm(places[first : first + 14] - golem, axis=1) - 0.05 * np.arange(len(places[first : first + 14]))
        if soon.min() < 0.70 and soon.min() < soon[0] - 0.10:
            self._turned_s = time
            raise CutOff

    def _is_after_it(self) -> bool:
        golem = self.golem
        if golem.mood in ("chases", "strikes", "rests"):
            return True
        # It comes to look at what it has heard
        return self.nerve.careful and golem.mood == "searches" and golem.far(self.env) < 5 and float(np.linalg.norm(golem._last_seen - self.env.robot[:2])) < 2.5

    def _hissing(self) -> int | None:
        """The bottle close to the robot that is about to explode."""
        fuse, age = self.gas._fuse, self.gas._age
        if fuse.max() < 0:
            return None
        far = np.linalg.norm(self.gas._at[:, :2] - self.env.robot[:2], axis=1)
        near = [int(i) for i in np.flatnonzero((fuse > 0.05) & (age < 0)) if far[i] < Gas.FAR]
        return min(near, key=lambda i: far[i]) if near else None

    def _ahead(self, seconds: float = HORIZON) -> np.ndarray:
        """Where the golem will be, or where the player believes that it will be."""
        late = round(self._late / TICK)
        if late < 0:
            late += round(self.sneak.round.seconds / TICK)
        rows = self.sneak.round.ahead(Now.of(self.golem, self.env.game.time), seconds + late * TICK)
        return rows[late:]

    def _look_out(self, seconds: float) -> None:
        """Wait, with the head towards the golem."""
        x, y = self.golem._at
        self.body.head.look_at(self.body.seen_from_base(Pose(np.array([x, y, 1.1]), np.eye(3))).at)
        self.body.wait(seconds)

    def _is_calm(self) -> bool:
        """Whether the golem is on its round. A careful player waits for that."""
        if not self.nerve.careful or self.golem.mood == "roams":
            return True
        self.say("waits until the golem is on its round again")
        for _ in range(240):
            self._look_out(0.25)
            if self.golem.mood == "roams":
                self._look_out(1.0)
                return True
        return False

    # ---------------------------------------------------------------- driving without being noticed

    def _others(self, but: int | None = None) -> list[Box]:
        """Without the golem, which is somewhere else by the time that the robot gets there."""
        return self._without_golem(super()._others(but))

    def _without_golem(self, boxes: list[Box]) -> list[Box]:
        there = {tuple(b.center) for b in self.env.loose_boxes()}
        return [b for b in boxes if tuple(b.center) not in there]

    def travel(self, stand, step: float = STEP_BACK) -> None:
        if self._runs:
            return super().travel(stand, step)
        self.body.head.turn()
        x, y, turn = stand
        here = self.body.base
        if math.hypot(x - here[0], y - here[1]) < 0.02 and abs(math.remainder(turn - here[2], math.tau)) < 0.03:
            return  # it stands there already
        before = np.array([x - step * math.cos(turn), y - step * math.sin(turn)])
        tail = self._tail if self._tail is not None else np.repeat([[x, y]], max(1, round(self._stays / TICK)), axis=0)
        self._late = float(self._luck.normal(0, self.nerve.late)) if self.nerve.late else 0.0
        fear = 1 - self.env.game.health / 100  # whoever has been hurt is more careful
        self._late *= 1 - fear
        patience = self.nerve.patience + 60 * fear
        began, env = self.env.game.time, self.env
        for _ in range(14):
            self._is_calm()
            ahead, made, others = self._ahead(), env.game.time, self._others()
            plan = self._straight_there(ahead, before, turn, tail, others)
            plan = plan or self.sneak.plan(ahead, env.robot[:2], before, tail, self.care, others)
            if made - began + (plan.legs[0].starts if plan else 5.0) > patience:
                break
            if plan is None:
                self.say("waits for a better moment")
                self._look_out(4.0)
            elif self._follow(plan, stand, step, made, ahead):
                return
        super().travel(stand, step)

    def _timed(self, way: np.ndarray, turn: float) -> np.ndarray:
        """Where it is every tick if it sets off now."""
        manner = self.manner
        places = [place[:2] for place, _ in along(way, self.body.base[2], turn, manner.drive, manner.spin, DRIVE_ACCELERATION)]
        return np.array(places[:: round(TICK / CONTROL_S)] or [way[-1]])

    def _is_noticed(self, ahead: np.ndarray, places: np.ndarray, first: int, wary: bool) -> float:
        """Seconds for which the golem would see it on such a way, or hear it if it is wary."""
        care = self.care._replace(farther=0.15, wider=math.radians(3), longer=0) if wary else BOLD
        seconds = self.sneak.exposed(ahead, places, first, care)
        if wary:
            rows = ahead[first : first + len(places)]
            near = np.linalg.norm(rows[:, :2] - places[: len(rows)], axis=1) < 3.1
            seconds = max(seconds, float(near.sum()) * TICK)
        return seconds

    def _straight_there(self, ahead, before, turn, tail, others) -> Plan | None:
        """If the golem is far away or looks elsewhere all the time, it just goes there."""
        way = self.ways.route(self.env.robot[:2], before, others)
        if way is None:
            return None
        places = self._timed(way, turn)
        whole = np.vstack([places, tail])
        if len(whole) >= len(ahead) or self._is_noticed(ahead, places, 0, self.nerve.careful) > 0.3:
            return None
        if self.sneak.exposed(ahead, tail, len(places), self.care) > 0.3:
            return None
        if self.nerve.careful and self.sneak.round.sees(ahead, tail[-1], self.care.farther, self.care.wider).any():
            return None  # then it has to be sure that it gets away from there again
        return Plan([Leg(0.0, way)], len(places) * TICK)

    def _follow(self, plan: Plan, stand, step: float, made: float, ahead: np.ndarray) -> bool:
        """Returns whether it has got there. If not, it is time for a new plan."""
        self._drives = True
        try:
            return self._drive_along(plan, stand, step, made, ahead)
        finally:
            self._drives = False

    def _drive_along(self, plan: Plan, stand, step: float, made: float, ahead: np.ndarray) -> bool:
        env, body, manner = self.env, self.body, self.manner
        x, y, turn = stand
        for number, leg in enumerate(plan.legs):
            last = number == len(plan.legs) - 1
            if not self._wait_until(made + leg.starts, made, ahead):
                return False
            body.head.turn()
            look = turn
            if not last:
                look = math.atan2(*(plan.legs[number + 1].points[1] - leg.points[-1])[::-1])
            way = self._smooth(np.vstack([env.robot[:2], leg.points[1:]]), look, ahead, round((env.game.time - made) / TICK))
            if not body.follow(along(way, body.base[2], look, manner.drive, manner.spin, DRIVE_ACCELERATION)):
                self.say("something is in the way")
                body.drive(ahead=-0.12, speed=0.3)
                return False
        if step and not body.go(x, y, self._near(turn), 0.35):
            self.say("stops short")
        return True

    def _wait_until(self, when: float, made: float, ahead: np.ndarray) -> bool:
        """Returns whether the golem has done what was expected."""
        game = self.env.game
        if when - game.time > 1.5:
            self.say("waits until the golem has gone by")
        while when - game.time > 0.02:
            self._look_out(min(when - game.time, 0.25))
            if self.nerve.careful and self.golem.mood != "roams":
                return False
        if not self.nerve.careful:
            return True
        x, y, _ = ahead[min(round((game.time - made) / TICK), len(ahead) - 1)]
        return math.hypot(x - self.golem._at[0], y - self.golem._at[1]) < 0.5

    def _smooth(self, points: np.ndarray, look: float, ahead: np.ndarray, first: int) -> np.ndarray:
        """A way with fewer corners, if it is as good."""
        others = self._others()
        kept, i = [0], 0
        while i < len(points) - 1:
            for j in range(len(points) - 1, i, -1):
                line = np.linspace(points[i], points[j], max(2, math.ceil(np.linalg.norm(points[j] - points[i]) / 0.1)))
                if j == i + 1 or self.ways.free(line, others).min() >= CLOSEST + 0.08:
                    break
            kept.append(j)
            i = j
        ways = [w for w in (self.ways.route(points[0], points[-1], others), points[kept], points) if w is not None]
        costs = []
        for way in ways:
            costs.append(self._is_noticed(ahead, self._timed(way, look), first, self.nerve.careful))
            if costs[-1] < 0.3:
                return way
        return ways[int(np.argmin(costs))]

    # ---------------------------------------------------------------- when it has been noticed

    def _slip_away(self) -> None:
        """The golem is about to look here: go where it never looks, and think again there."""
        env, body = self.env, self.body
        self._drives = True
        try:
            body.stay()
            self.say("slips away before the golem looks here")
            hand = body.aim().at
            if math.hypot(hand[0], hand[1]) > 0.46 or hand[2] < 0.70:
                body.reach(Pose(hand + (0, 0, 0.15), body.aim().turn), 0.8)
                x, y, turn = body.base
                body.go(*self.ways.back_off((x, y), -np.array([math.cos(turn), math.sin(turn)]), self._others()), turn, 0.6)
                body.carry()
            plan = self.sneak.hide(self._ahead(30.0), env.robot[:2], GUARD._replace(hears=3.0), self._others())
            for leg in plan.legs if plan else ():
                way = np.vstack([env.robot[:2], leg.points[1:]])
                look = math.atan2(*(way[-1] - way[-2])[::-1])
                body.follow(along(way, body.base[2], look, self.manner.drive, self.manner.spin, DRIVE_ACCELERATION))
        finally:
            self._drives = False

    def _find_refuges(self) -> list[np.ndarray]:
        """In every room but the hall some places that one sees from few of its doorways."""
        house, found = self.env.house, []
        for cell, room in house.rooms.items():
            if room.kind == "machine hall":
                continue
            a = np.arange(-2.5, 2.51, 0.5)
            spots = room.middle + np.stack(np.meshgrid(a, a, indexing="ij"), axis=-1).reshape(-1, 2)
            spots = spots[self.ways.free(spots) >= 0.42]
            seen = -0.1 * np.linalg.norm(spots - room.middle, axis=1)
            for side in room.doors:
                door = room.middle + 3.3 * np.array(SIDES[side])
                seen += self.sneak.round.free(np.broadcast_to(door, spots.shape), spots)
            chosen: list[np.ndarray] = []
            for i in np.argsort(seen):
                if len(chosen) < 3 and all(np.linalg.norm(spots[i] - other) > 2.0 for other in chosen):
                    chosen.append(spots[i])
            found += chosen
        return found

    def _flee(self) -> None:
        body = self.body
        self._runs, self._hot_s = True, 0.0
        try:
            body.stay()
            self.say("runs away from the golem")
            self._get_free()
            for _ in range(14):
                way = self._way_out()
                if way is None:  # it stands right behind the cart, for example
                    self._step_clear()
                    body.wait(0.1)
                    continue
                look = math.atan2(*(way[-1] - way[-2])[::-1])
                places = list(along(way, body.base[2], look, 0.8, 1.4, DRIVE_ACCELERATION))
                self._run = self.env.game.time, np.array([place[:2] for place, _ in places[::10]])
                try:
                    if not body.follow(places):
                        self._run = None
                        body.drive(ahead=-0.15, speed=0.5)
                        continue
                except CutOff:
                    body.stay()
                    continue
                finally:
                    self._run = None
                if self._lie_low():
                    break
        finally:
            self._runs, self._run = False, None
            self.has_cart = self.has_cart and self.env.holds_cart

    def _get_free(self) -> None:
        """Let go of what it pushes, and draw in the arm if there is time for that."""
        env, body = self.env, self.body
        if self.has_cart or env.at_bar is not None:
            body.open()
            self.has_cart = False
            body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), 1.2)
        elif body.aim().at[2] < 0.5:
            body.reach(Pose(body.aim().at + (0, 0, 0.20), body.aim().turn), 1.2)
        if self.golem.far(env) > 2.2:
            body.carry()

    def _way_out(self) -> np.ndarray | None:
        """To one of the refuges, or just to another place in this room if the golem stands in the way."""
        env = self.env
        here, others = env.robot[:2].copy(), self._others()  # the golem itself does not stay where it is
        reach = self.ways.reach(env.robot, others)
        a = np.arange(-2.4, 2.41, 0.8)
        around = env.house.rooms[env.cell].middle + np.stack(np.meshgrid(a, a, indexing="ij"), axis=-1).reshape(-1, 2) if env.cell else np.empty((0, 2))
        around = around[self.ways.free(around, others) >= 0.36] if len(around) else around
        ways = []
        for spots, most in ((self.refuges, 60), (around, 14)):
            costs = sorted((reach.cost(spot), i) for i, spot in enumerate(spots) if np.linalg.norm(spot - here) > 1.2)
            ways += [reach.way(spots[i]) for cost, i in costs[:most] if cost < 60]
        ways = [way for way in ways if way is not None and len(way) > 1]
        found = self._foreseen(ways) if ways else []
        if not found or min(found)[0] > 0 or min(found)[1]:  # it would be struck or found
            ways += self._around_it(reach, around, others)
            found = self._foreseen(ways) if ways else []
        rooms: dict = {}  # the best way into each room, the best room first
        for way in sorted(found):
            rooms.setdefault(env.house.room_at(ways[way[-1]][-1]), ways[way[-1]])
        if not rooms:
            return None
        return list(rooms.values())[min(int(self._luck.geometric(self.nerve.wits)), len(rooms)) - 1]

    def _around_it(self, reach, around: np.ndarray, others: list[Box]) -> list[np.ndarray]:
        """First to another place in this room, so that the golem comes in, and then past it into another room."""
        house, ways, rooms = self.env.house, [], []
        for cost, i in sorted((reach.cost(spot), i) for i, spot in enumerate(self.refuges)):
            room = house.room_at(self.refuges[i])
            if room == self.env.cell or room in rooms or len(rooms) == 3 or not math.isfinite(cost):
                continue
            rooms.append(room)
            back = self.ways.reach((*self.refuges[i], 0.0), others)
            for spot in around:
                if math.isfinite(reach.cost(spot)) and math.isfinite(back.cost(spot)):
                    there, on = reach.way(spot), back.way(spot)
                    if there is not None and on is not None:
                        ways.append(np.vstack([there, on[::-1][1:]]))
        return [way for way in ways if len(way) > 1]

    def _foreseen(self, ways: list[np.ndarray]) -> list[tuple]:
        """What comes of each way if the golem goes on like that: how often it strikes home on the way or stands in
        it, whether it then finds the robot at its end, and how soon it has lost it, or how far away it is then."""
        golem, count, step = self.golem, len(ways), 0.1
        long = [np.append(0.0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))) for way in ways]
        ends = np.array([far[-1] for far in long]) / PACE + 0.4
        times = np.arange(0.0, ends.max() + 18.0, step)  # until it has looked there, too
        at = np.empty((len(times), count, 2))
        for i, (way, far) in enumerate(zip(ways, long)):
            gone = np.clip(PACE * (times - 0.4), 0, far[-1])
            at[:, i] = np.column_stack([np.interp(gone, far, way[:, k]) for k in (0, 1)])
        body, last = np.repeat([golem._at], count, axis=0).astype(float), np.repeat([golem._last_seen], count, axis=0).astype(float)
        since = self.env.game.time - golem._since
        rests = {"strikes": Golem.RAISES + Golem.RESTS - since, "rests": Golem.RESTS - since, "stunned": golem.stunned}.get(golem.mood, 0.0)
        busy, raised = np.full(count, rests), np.full(count, since if golem.mood == "strikes" else -1.0)
        seen, hits, near = np.zeros(count), np.zeros(count), np.full(count, math.inf)
        found, lead = np.zeros(count, dtype=bool), np.zeros(count)
        for time, here in zip(times, at):
            apart, comes = np.linalg.norm(here - body, axis=1), time < ends
            lead[comes] = apart[comes]
            sees = apart < Golem.sees
            sees[sees] = self.sneak.round.free(body[sees], here[sees])
            last[sees], seen[sees] = here[sees], time
            found |= sees & ~comes & (time < ends + 18.0)
            near = np.where(comes, np.minimum(near, apart), near)
            begins = (busy <= 0) & sees & (apart < Golem.REACH)
            busy[begins], raised[begins] = Golem.RAISES + Golem.RESTS, 0.0
            raised[raised >= 0] += step
            lands = raised > Golem.RAISES
            hits += lands & comes & (apart < Golem.REACH + 0.20)
            raised[lands] = -1.0
            way = last - body
            far = np.maximum(np.linalg.norm(way, axis=1), 1e-6)
            goes = (busy <= 0) & (far > 0.2)
            speed = np.where(time - seen < Golem.FORGETS, Golem.runs, Golem.walks)
            body[goes] += (way / far[:, None] * np.minimum(speed * step, far)[:, None])[goes]
            busy -= step
        first = float(np.linalg.norm(at[0][0] - golem._at))
        hits += near < min(0.60, first - 0.02)
        house = self.env.house
        trapped = np.array([len(house.rooms[house.room_at(way[-1])].doors) < 2 for way in ways])
        hits += 0.5 * (trapped & found)
        return [(float(hits[i]), bool(found[i]), round(-lead[i] if found[i] else float(seen[i]) + 0.3 * long[i][-1], 1), i) for i in range(count)]

    def _lie_low(self) -> bool:
        """Wait out of its sight. Returns whether it has given up."""
        env, golem = self.env, self.golem
        self.say("hides and waits")
        calm, careful = 0.0, self.nerve.careful
        for _ in range(320):
            self._look_out(0.25)
            if golem.sees_robot(env) or (golem.mood in ("chases", "strikes", "rests") and golem.far(env) < 3.5):
                self.say("has to run again")
                return False
            quiet = golem.mood == "roams" if careful else golem.mood in ("roams", "searches", "stunned") and golem.far(env) > 4.5
            calm = calm + 0.25 if quiet else 0.0
            if calm > (2.0 if careful else 1.5 + 8 * (1 - env.game.health / 100)):
                return True
        return True

    def _dodge(self) -> None:
        """A bottle hisses: away from it."""
        env, body = self.env, self.body
        self._runs, self._gas_s = True, 0.0
        try:
            body.stay()
            number = self._hissing()
            if number is None:
                return
            self.say("gets away from the gas bottle")
            if env.held is not None:
                body.fingers = 0.04
            here, bottle = env.robot[:2].copy(), self.gas._at[number, :2]
            turns = np.arange(24) * math.tau / 24
            ways = np.column_stack([np.cos(turns), np.sin(turns)])
            best, most = here, 0.0
            others = super()._others()
            for far in (0.5, 0.9, 1.3):
                for way in ways:
                    room = self.ways.free(np.linspace(here, here + far * way, 8), others)
                    apart = float(np.linalg.norm(here + far * way - bottle))
                    if room.min() >= min(CLOSEST, room[0]) - 0.02 and apart > most:
                        best, most = here + far * way, apart
            body.go(*best, body.base[2], 0.8)
            for _ in range(40):
                if self.gas._age[number] >= 0:
                    break
                body.wait(0.1)
            body.wait(0.6)
            self.has_cart = self.has_cart and env.holds_cart
            if not self.has_cart and env.at_bar is None:
                if env.held is None:
                    body.open()
                body.carry()
        finally:
            self._runs = False

    # ---------------------------------------------------------------- the cart through the hall

    def _line_up(self) -> None:
        """The cart looks north, on the line that leads through the doors."""
        body = self.body
        body.wheel(BETWEEN, self._near(NORTH) - body.base[2], 0.6 * self.manner.spin)
        x, y, _ = body.base
        if abs(x) > 0.05:
            body.go(0.0, y + min(1.5 * abs(x), 1.5), self._near(NORTH), 0.3)

    def _cross(self) -> None:
        env, body, nerve = self.env, self.body, self.nerve
        speeds = (0.65, 0.60, 0.70) if nerve.careful else (0.8,)
        if env.cart.at[1] < 3:
            if env.house.room_at(env.cart.at) != (0, 0):
                self.take_cart()
                self.push_to((0, 0))
            self.take_cart()
            self._line_up()
            self.say("draws the cart back, out of sight")
            body.go(0.0, WAITS_AT, self._near(NORTH), 0.35)
            speed = self._wait_to_cross(speeds)
        else:  # it was left somewhere in the hall
            at = env.cart.points_out((BAR[0] - BEHIND, 0, 0))
            wait = np.repeat([[at[0], at[1]]], round(12 / TICK), axis=0)
            speed = speeds[0]
            if abs(at[0]) > 1.2:  # not even near the line that leads through the doors
                self._cart_tries = 3
                return self.say("leaves the cart where it is")
            self._tail = np.vstack([wait, lane(at[1], DOCKS_AT, speed, at[0])]) if at[1] < DOCKS_AT - 0.1 else wait
            try:
                self.take_cart()
            finally:
                self._tail = None
            self._line_up()
        self.say("pushes the cart through the hall")
        self._drives = True
        try:
            got_through = body.go(0.0, DOCKS_AT, self._near(NORTH), speed)
        finally:
            self._drives = False
        if not got_through:
            self._cart_tries += 1
            raise Stuck("the cart did not get through")
        self.let_go()

    def _wait_to_cross(self, speeds: Sequence[float]) -> float:
        """Until the golem looks away for long enough. Returns how fast it has to be."""
        began, game = self.env.game.time, self.env.game
        fear = 1 - game.health / 100
        self._late = float(self._luck.normal(0, self.nerve.late)) * (1 - fear) if self.nerve.late else 0.0
        patience = self.nerve.patience + 60 * fear
        while game.time - began < patience:
            self._is_calm()
            ahead, made, best = self._ahead(), game.time, None
            for speed in speeds:
                wait = self.sneak.when(ahead, lane(self.body.base[1], DOCKS_AT, speed), self.care)
                if wait is not None and (best is None or wait < best[0] - 5):
                    best = wait, speed
            if best is None:
                self.say("waits for a better moment")
                self._look_out(4.0)
            elif self._wait_until(min(made + best[0], began + patience), made, ahead):
                return best[1]
        return speeds[0]

    # ---------------------------------------------------------------- the exits

    def _press_exit(self, number: int) -> None:
        env, game, body = self.env, self.env.game, self.body
        self.let_go()
        if game.stages[number] == "waiting":
            self.say("goes to the button")
            if self.nerve.careful:
                if (stand := self.stand_for_button(number)) is None:
                    raise Stuck("finds no place to press the button from")
                self._wait_for_deaf_ears(number, stand)
            self.press(number)
        self.say("waits for the press")
        for _ in range(120):
            if game.stages[number] == "done":
                break
            body.wait(0.1)
        else:
            raise Stuck("the press does not come")
        body.wait(0.5)

    def _wait_for_deaf_ears(self, number: int, stand) -> None:
        """The press is loud. A careful player lets it come down while the golem is far away, and does not
        stand at the button before."""
        x, y, turn = stand
        for tried in range(300):
            way = self.ways.route(self.env.robot[:2], (x, y), self._others())
            there = 0 if way is None else len(self._timed(way, turn)) + round(1.0 / TICK)
            then = there + round((3.0 + SETTLE_S + COUNTDOWN_S) / TICK)
            rows = self._ahead(then * TICK + 5.0)
            far = np.linalg.norm(rows[max(then - 8, 0) : then + 14, :2] - self.docks[number], axis=1).min()
            unseen = self.sneak.exposed(rows, np.repeat([[x, y]], round(8.0 / TICK), axis=0), there, self.care) == 0
            if self.golem.mood == "roams" and unseen and far > LOUD["delivered"] + 0.5:
                return
            if not tried:
                self.say("waits until the golem is far away")
            self._look_out(0.5)

    def _put_on(self, number: int, row: int) -> bool:
        """Put what the hand holds onto a platform, without the cart."""
        env, body, manner = self.env, self.body, self.manner
        kind, middle, others = env.house.valuables[row].kind, self.docks[number], self._others(row)
        self.say(f"brings the {kind.name} to the platform")
        reach, size, best = self.ways.reach(env.robot, others), kind.radius + 0.03, None
        for dx in np.arange(-0.60, 0.61, 0.12):
            for dy in np.arange(-0.60, 0.61, 0.12):
                spot = middle + (dx, dy)
                if max(abs(dx), abs(dy)) + size > PLATFORM - 0.03 or self.ways.free([spot], others)[0] < size:
                    continue
                for turn in np.arange(8) * math.tau / 8:
                    look = np.array([math.cos(turn), math.sin(turn)])
                    stand, behind = spot - DROPS_AT * look, spot - (DROPS_AT + STEP_BACK) * look
                    if self.ways.free([stand, behind], others).min() < CLOSEST:
                        continue
                    cost = reach.cost(behind) + 2 * max(0.0, PLATFORM + 0.25 - float(np.abs(stand - middle).max()))
                    if math.isfinite(cost) and (best is None or cost < best[0]):
                        best = cost, (*stand, turn)
        if best is None:
            self.say(f"finds no room on the platform for the {kind.name}")
            return False
        self._stays = 9.0
        self.travel(best[1])
        if env.held != row:
            self.say(f"has lost the {kind.name} on the way")
            return False
        self.say(f"puts the {kind.name} onto the platform")
        high, turn = body.aim().at[2], body.aim().turn
        for z in (high, 0.02):
            body.reach(Pose(np.array([DROPS_AT, 0.0, z]), turn), manner.lower if z < high else manner.arm, feel=z < high)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.14), turn), manner.lift)
        body.carry()
        body.drive(ahead=-0.2, speed=0.4)
        return bool(env.game.on_platform(number)[row])

    # ---------------------------------------------------------------- the pod

    def _bring_pod(self) -> None:
        """On its own wheels, through three rooms and onto the platform of Dock A."""
        self._pod_tries += 1
        if self._pod_tries > 5:
            self.gave_up.add(self.pod)
            return
        env, body = self.env, self.body
        self.let_go()
        self._take_pod()
        x, y = env.thing(self.pod).at[:2]
        way, near = np.array(POD_WAY), []
        for a, b in zip(way, way[1:]):
            t = np.clip(np.dot((x, y) - a, b - a) / np.dot(b - a, b - a), 0, 1)
            near.append(float(np.linalg.norm(a + t * (b - a) - (x, y))))
        first = max(i for i, far in enumerate(near) if far < min(near) + 0.05)
        self.say("pushes the cryo pod to Dock A")
        for corner in way[first + 1 :]:
            for tried in range(6):
                if self._aim_pod(corner, min(4, self.nerve.aims + self._pod_tries - 1) if not tried else 4) and self._shove_pod(corner):
                    break
                self.say("gets stuck with the cryo pod")
                body.drive(ahead=-0.35, speed=0.3)
                if env.at_bar != self.pod:
                    raise Stuck("has lost hold of the cryo pod")
            else:
                raise Stuck("could not push the cryo pod")
        self._let_pod_go()

    def _take_pod(self) -> None:
        env, body, row = self.env, self.body, self.pod
        bar = np.array(env.house.valuables[row].kind.bar)
        self.say(f"goes to the cryo pod, worth ${env.game.worth[row]:.0f}")
        for _ in range(3):
            self._stays = 10.0
            self.travel(self._behind_pod(bar), step=0.0)
            self.say("takes the cryo pod by its bar")
            body.open()
            body.reach(hand_down((BEHIND, 0, bar[2] + OVER_BAR), -NORTH), self.manner.arm)
            x, y, turn = self._behind_pod(bar)
            body.go(x, y, self._near(turn), 0.3)
            at = body.seen_from_base(Pose(env.thing(row).points_out(bar), np.eye(3))).at
            body.reach(hand_down(at, -NORTH), 0.2)
            body.close()
            if env.at_bar == row:
                return
            self.say("misses the bar")
            self._let_pod_go()
        raise Stuck("missed the bar of the cryo pod")

    def _behind_pod(self, bar) -> tuple[float, float, float]:
        thing = self.env.thing(self.pod)
        x, y, _ = thing.points_out((bar[0] - BEHIND, 0, 0))
        return float(x), float(y), yaw_of(thing.turn)

    def _let_pod_go(self) -> None:
        body = self.body
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
        body.drive(ahead=-0.30, speed=0.4)
        body.carry()

    def _aim_pod(self, corner, most: int) -> bool:
        """Turn around the middle of the pod until it looks there. Its bar has some play in the hand."""
        env, body = self.env, self.body
        middle = env.ahead_of_bar(self.pod)[1]
        for tried in range(most + 1):
            thing = env.thing(self.pod)
            way = np.asarray(corner) - thing.at[:2]
            if np.linalg.norm(way) < 0.25:
                return True
            wanted = math.atan2(way[1], way[0])
            lean = math.remainder(wanted - yaw_of(thing.turn), math.tau)
            if abs(lean) < 0.025 or (tried and tried == most):
                break
            wrong = float(self._luck.normal(0, 0.6 * self.manner.askew)) if self.manner.askew and most < 4 else 0.0
            more = math.copysign(POD_LAGS, lean) if most else 0.0
            if not body.wheel(middle, self._near(wanted + more + wrong) - body.base[2], 0.6):
                return False
            body.wait(0.2)
        if most:  # and stand straight behind it again
            body.wheel(BEHIND, self._near(yaw_of(env.thing(self.pod).turn)) - body.base[2], 0.5)
        return True

    def _shove_pod(self, corner) -> bool:
        """Straight ahead until its middle is there, with a look at the direction now and then."""
        env, body = self.env, self.body
        for _ in range(8):
            x, y, turn = body.base
            look = np.array([math.cos(turn), math.sin(turn)])
            left = float((np.asarray(corner) - env.thing(self.pod).at[:2]) @ look)
            if left < 0.03:
                return True
            step = min(left, 2.4) if self.nerve.careful else left
            if not body.go(x + step * look[0], y + step * look[1], turn, 0.5 if self.nerve.careful else self.manner.push):
                return False
            if left - step > 0.3 and not self._aim_pod(corner, 2):
                return False
        return True
