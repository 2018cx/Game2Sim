"""Monsters. Each one is a heavy body on a drive of its own that physics moves: walls and furniture
stop it, and it pushes what is in its way as far as its strength goes. Only its senses and what it
wants are rules. How fast they are, how far they see and how hard they hit is our own.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from haul.body import OPEN
from haul.house import Loose
from haul.perils import Noise, Peril, turned_to
from haul.shapes import Model, cylinder
from haul.turns import matrix_of, yaw_of

QUICKLY = 0.12  # seconds in which a drive makes up for most of what is lacking in speed
CHEST = 0.95  # metres; who sees this part of the robot sees the robot
STANDING = "z rx ry"  # a body that cannot tip over


class Foe(Peril):
    """A body that walks. What it wants is up to the kinds of monsters below."""

    mass, radius, high = 45.0, 0.25, 1.55
    strength = 380.0  # N
    walks, runs = 0.35, 0.60  # m/s
    eye = 1.40  # metres
    sees, wide = 9.0, math.radians(65)  # how far, and to each side

    def __init__(self, name: str, at: Sequence[float], yaw: float = 0.0):
        self.name = name
        self._first = (float(at[0]), float(at[1]), 0.004), yaw
        self.stunned = 0.0  # seconds that are left

    def looks(self) -> Model:
        """Standing on z = 0 and looking along x."""
        raise NotImplementedError

    def loose(self) -> list[Loose]:
        at, yaw = self._first
        body = cylinder(self.radius, self.high / 2 - 0.01, (0, 0, self.high / 2), 20)
        return [Loose(self.name, self.mass, (body,), self.looks(), at, yaw, STANDING)]

    def begin(self, env) -> None:
        self.row = env.world.loose_rows[self.name]
        self._way: np.ndarray | None = None
        self._goal: np.ndarray | None = None
        self._plan_at = -math.inf

    # ---------------------------------------------------------------- where it is and what it senses

    def place(self, env) -> np.ndarray:
        """x and y."""
        return env.poses[self.row][:2].astype(float)

    def facing(self, env) -> float:
        return yaw_of(matrix_of(env.poses[self.row][3:]))

    def far(self, env) -> float:
        """From its middle to that of the robot."""
        return float(np.linalg.norm(env.robot[:2] - self.place(env)))

    def sees_robot(self, env, wide: float | None = None) -> bool:
        if "golem_notices" in env.off:
            return False
        here, there = self.place(env), env.robot[:2]
        if self.far(env) > self.sees:
            return False
        off = math.remainder(turned_to(here, there) - self.facing(env), math.tau)
        if abs(off) > (self.wide if wide is None else wide) and self.far(env) > 0.9:
            return False
        return env.sight.free((*here, self.eye), (*there, CHEST))

    def hears(self, env) -> Noise | None:
        """The loudest of what has just made a noise, if it is close enough."""
        if "golem_notices" in env.off:
            return None
        here = self.place(env)
        near = [(n.far - float(np.linalg.norm(n.at - here)), n) for n in env.noises]
        near = [pair for pair in near if pair[0] > 0]
        return max(near, key=lambda pair: pair[0])[1] if near else None

    # ---------------------------------------------------------------- moving

    def drive(self, env, velocity=(0.0, 0.0), look: float | None = None) -> None:
        """Push itself until it goes so fast, and turn until it looks there."""
        speed = env.speeds[self.row]
        push = self.mass * (np.asarray(velocity, dtype=float) - speed[:2]) / QUICKLY
        push *= min(1.0, self.strength / max(float(np.linalg.norm(push)), 1e-9))
        off = 0.0 if look is None else math.remainder(look - self.facing(env), math.tau)
        spin = max(-3.0, min(3.0, 4.0 * off))
        turning = 0.5 * self.mass * self.radius**2 * (spin - speed[5]) / QUICKLY
        env.world.sim.push(self.row, (*push, 0.0), (0.0, 0.0, max(-60.0, min(60.0, turning))))

    def walk_to(self, env, goal, speed: float, look: float | None = None) -> bool:
        """Go to a place, around what stands in the way. Returns whether it is there."""
        here, goal = self.place(env), np.asarray(goal, dtype=float)[:2]
        if np.linalg.norm(goal - here) < 0.20:
            self.drive(env, look=look)
            return True
        time = env.game.time
        if self._way is None or time >= self._plan_at or np.linalg.norm(goal - self._goal) > 0.4:
            self._goal, self._plan_at = goal.copy(), time + 2.0
            way = env.ways.route(here, goal)
            self._way = np.array([goal]) if way is None else way[1:]
        while len(self._way) > 1 and np.linalg.norm(self._way[0] - here) < 0.18:
            self._way = self._way[1:]
        way = self._way[0] - here
        far = float(np.linalg.norm(way))
        self.drive(env, way / max(far, 1e-9) * min(speed, 3 * far + 0.1), turned_to(here, self._way[0]) if look is None else look)
        return False

    # ---------------------------------------------------------------- what it does to the robot

    def hits(self, env, health: float, push: float = 900.0) -> None:
        """A blow: the robot loses health, is pushed, and its hand opens."""
        way = env.robot[:2] - self.place(env)
        way = way / max(float(np.linalg.norm(way)), 1e-6)
        env.world.sim.push_robot((*(push * way), 0.0), 0.06)
        env.body.fingers = OPEN
        env.game.hurt(health, self.name)

    def stun(self, seconds: float) -> None:
        self.stunned = max(self.stunned, seconds)

    def rests(self, env, seconds: float) -> bool:
        """Whether it is stunned. Then nothing drives it."""
        if self.stunned <= 0:
            return False
        self.stunned -= seconds
        self.drive(env)
        return True


class Watcher(Foe):
    """It walks its beat. When it sees the robot it comes after it, slower than the robot can
    drive, and strikes from close by, after it has raised its arms for a moment. It forgets the
    robot when it has not seen it for some seconds."""

    REACTS, FORGETS, RAISES, RESTS, LOOKS = 0.8, 5.0, 1.1, 2.0, 5.0  # seconds
    REACH = 0.80  # metres, from its middle to that of the robot
    ACROSS, HELD_UP = 1.30, 0.6  # so many metres it reaches across something low, such as the cart, that
    # has kept it from coming closer for so many seconds
    BLOW = 35.0  # health
    MOODS = "roams", "chases", "strikes", "rests", "searches", "stunned"

    def __init__(self, name: str, beat: Sequence[Sequence[float]], yaw: float = 0.0):
        super().__init__(name, beat[0], yaw)
        self.beat = [np.array(p, dtype=float) for p in beat]

    def begin(self, env):
        super().begin(env)
        self.mood, self._since, self._next, self._seen_s = "roams", 0.0, 1 % len(self.beat), 0.0
        self._last_seen, self._seen_at = self.beat[0], -math.inf
        self._nearest, self._nearest_at, self._struck_from = math.inf, 0.0, self.REACH

    def _turn_to(self, env, mood: str) -> None:
        if mood != self.mood:
            env.game.tell(mood, self.name)
        self.mood, self._since = mood, env.game.time
        self._nearest, self._nearest_at = math.inf, env.game.time

    def _can_strike(self, env) -> bool:
        """Whether the robot is close enough, or as close as what stands between them allows."""
        far, time = self.far(env), env.game.time
        if far < self._nearest - 0.02:
            self._nearest, self._nearest_at = far, time
        if far < self.REACH or (far < self.ACROSS and time - self._nearest_at > self.HELD_UP):
            self._struck_from = max(far, self.REACH)
            return True
        return False

    def act(self, env, seconds):
        time, seen = env.game.time, self.sees_robot(env)
        if seen:
            self._last_seen, self._seen_at = env.robot[:2].copy(), time
        self._seen_s = self._seen_s + seconds if seen else 0.0
        if self.stunned > 0:
            self.mood = "stunned"
        if self.rests(env, seconds):
            if self.stunned <= 0:
                self._turn_to(env, "searches")
            return
        since = time - self._since
        if self.mood == "roams":
            if self._seen_s > self.REACTS:
                self._turn_to(env, "chases")
            elif self.walk_to(env, self.beat[self._next], self.walks):
                self._next = (self._next + 1) % len(self.beat)
        elif self.mood == "chases":
            if seen and self._can_strike(env):
                self._turn_to(env, "strikes")
            elif time - self._seen_at > self.FORGETS:
                self._turn_to(env, "searches")
            self.walk_to(env, self._last_seen, self.runs, turned_to(self.place(env), self._last_seen) if seen else None)
        elif self.mood == "strikes":
            self.drive(env, look=turned_to(self.place(env), env.robot[:2]))
            if since > self.RAISES:
                if self.far(env) < self._struck_from + 0.15:
                    self.hits(env, self.BLOW)
                self._turn_to(env, "rests")
        elif self.mood == "rests":
            self.drive(env)
            if since > self.RESTS:
                self._turn_to(env, "chases" if time - self._seen_at < self.FORGETS else "searches")
        elif self._seen_s > 0.3:
            self._turn_to(env, "chases")
        elif self.walk_to(env, self._last_seen, self.walks, self.facing(env) + 0.5 if np.linalg.norm(self._last_seen - self.place(env)) < 0.4 else None) or since > 4 * self.LOOKS:
            if since > self.LOOKS:
                self._turn_to(env, "roams")

    def now(self) -> dict[str, Any]:
        return {"mood": self.MOODS.index(self.mood)}

    def draw(self, world):
        for mood, model in self.faces().items():
            world.attach(self.name, mood, model, shown=mood == "calm")

    def faces(self) -> Mapping[str, Model]:
        """What is seen of it besides its body: "calm", "angry" and "raised" with the arms up."""
        return {"calm": [], "angry": [], "raised": []}

    def dress(self, world, now):
        mood = self.MOODS[int(now["mood"])]
        face = "raised" if mood == "strikes" else "angry" if mood in ("chases", "rests") else "calm"
        for other in ("calm", "angry", "raised"):
            world.show_part(self.name, other, other == face)
