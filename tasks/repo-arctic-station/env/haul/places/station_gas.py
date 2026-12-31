"""The orange bottles of the arctic station. A medium or heavy bump tears the valve off: the gas hisses out and
burns, which drives the bottle about, and a moment later it explodes.

How the bottle moves, what the blast throws about and how that lands is physics. How far a blast reaches and what
it costs are rules, and all of their numbers are our own.
"""

from __future__ import annotations

import math

import numpy as np

from haul.body import OPEN
from haul.cart import MASS as CART
from haul.fire import blast, fire
from haul.foes import CHEST, Foe
from haul.forms import sheet
from haul.house import House
from haul.paint import paint
from haul.perils import Mark, Noise, Peril
from haul.scene import LAMPS
from haul.shapes import Model, Part, Skin, join, moved, tube
from haul.stuff import real

BOTTLE = "gas bottle"
JET = np.array([0.0, 0.94, 0.34])  # where the gas comes out of a bottle, as seen from it
VALVE = np.array([0.0, 0.026, 0.207])
MIDDLE = np.array([0.0, 0.0, 0.10])  # of its mass, about


class Gas(Peril):
    name = "gas"
    HISSES = 1.6  # seconds from the bump to the blast
    THRUST = 4.0  # N, with which the gas drives the bottle about
    FAR = 2.6  # metres that a blast reaches, past nothing solid
    HURTS = 60.0  # points of health right beside it. Less with the distance, as everything below
    COSTS = 0.50  # of the first value of a thing that is not in the cart
    THROWS, FASTEST = 14.0, 5.0  # N s, and at most so many m/s
    PUSHES = 850.0  # N for 0.06 s: the robot
    DROPS = 1.4  # metres. So close a blast opens the robot's hand
    STUNS, STUNNED = 3.2, 8.0  # metres, and the seconds that a monster does nothing
    HEARD = 15.0  # metres

    def __init__(self, house: House):
        self.rows = [row for row, v in enumerate(house.valuables) if v.kind.name == BOTTLE]

    # ---------------------------------------------------------------- what it does

    def begin(self, env):
        count = len(self.rows)
        self._fuse, self._age = np.full(count, -1.0), np.full(count, -1.0)  # seconds since it hisses, and since it blew up
        self._at = np.zeros((count, 3))
        self._known = 0  # so many of the game's events

    def act(self, env, seconds):
        for i in np.flatnonzero((self._fuse >= 0) & (self._age < 0)):
            turn = env.thing(self.rows[i]).turn
            force = -self.THRUST * (turn @ JET)
            env.world.sim.push(self.rows[i], force, np.cross(turn @ (VALVE - MIDDLE), force))  # it throws the bottle over

    def judge(self, env, seconds):
        game, gone = env.game, []
        news, self._known = game.events[self._known :], len(game.events)
        for e in news:
            if e.what == "bump" and e.note in ("medium", "heavy") and e.row in self.rows and game.there[e.row]:
                i = self.rows.index(e.row)
                if self._fuse[i] < 0:
                    self._fuse[i] = 0.0
                    game.tell("hisses", row=e.row)
        for i, row in enumerate(self.rows):
            if self._age[i] >= 0:
                self._age[i] += seconds
            elif self._fuse[i] >= 0 and not game.there[row]:  # delivered in the last moment, for example
                self._fuse[i] = -1.0
            elif self._fuse[i] >= 0:
                self._fuse[i] += seconds
                self._at[i] = env.thing(row).points_out((0, 0, 0.12))
                if self._fuse[i] >= self.HISSES:
                    gone += self._blast(env, i)
        return gone

    def _blast(self, env, i: int) -> list[int]:
        game, sim, at = env.game, env.world.sim, self._at[i].copy()
        self._age[i] = 0.0
        game.tell("explodes", row=self.rows[i])
        env.noises.append(Noise(at[:2].copy(), self.HEARD, "explodes"))
        gone = game.lose(self.rows[i], "exploded")
        safe = game.in_cart.copy()  # as it is from every other bump
        for number in range(len(game.stages)):
            safe |= game.on_platform(number)
        for row in np.flatnonzero(game.there & ~safe):
            kind = env.house.valuables[row].kind
            near, way = self._reaches(env, at, env.thing(row).points_out((0, 0, kind.height / 2)))
            if near > 0:
                self._throw(sim, int(row), near, way, kind.mass)
                gone += game.damage(int(row), self.COSTS * near, "blast")
        near, way = self._reaches(env, at, env.cart.points_out((0, 0, 0.35)))
        if near > 0:
            load = sum(env.house.valuables[row].kind.mass for row in np.flatnonzero(game.in_cart & game.there))
            self._throw(sim, env.world.cart_row, near, way, CART + load)
        x, y = env.robot[:2]
        near, way = max((self._reaches(env, at, (x, y, z)) for z in (0.45, CHEST)), key=lambda found: found[0])
        if near > 0:
            if math.hypot(x - at[0], y - at[1]) < self.DROPS:
                env.body.fingers = OPEN
            flat = way[:2] / max(float(np.linalg.norm(way[:2])), 1e-6)
            sim.push_robot((*(self.PUSHES * near * flat), 0.0), 0.06)
            game.hurt(round(self.HURTS * near), "explosion")
        for foe in env.perils:
            if isinstance(foe, Foe):
                there = foe.place(env)
                if np.linalg.norm(there - at[:2]) < self.STUNS and env.sight.free(at + (0, 0, 0.15), (*there, 0.9)):
                    foe.stun(self.STUNNED)
                    game.tell("stunned", foe.name)
        return gone

    def _reaches(self, env, at, middle) -> tuple[float, np.ndarray]:
        """How much of a blast gets there, from 0 to 1, and in which direction."""
        way = np.asarray(middle, dtype=float) - at
        far = float(np.linalg.norm(way))
        if far >= self.FAR or not env.sight.free(at + (0, 0, 0.15), middle):
            return 0.0, way
        return 1 - far / self.FAR, way / max(far, 1e-6)

    def _throw(self, sim, row: int, near: float, way: np.ndarray, mass: float) -> None:
        way = way + (0, 0, 0.45)
        fast = min(self.THROWS * near / mass, self.FASTEST)
        sim.knock(row, fast * way / np.linalg.norm(way), 2.0 * fast * np.array([-way[1], way[0], 0.0]))

    # ---------------------------------------------------------------- how it looks

    def now(self):
        return {"fuse": np.round(self._fuse, 2), "age": np.round(np.minimum(self._age, 60.0), 2), "at": np.round(self._at, 3)}

    def draw(self, world):
        for i, row in enumerate(self.rows):
            for k in range(JETS):
                world.attach(f"thing_{row:02d}", f"jet_{k}", _jet(k), shown=False)
            for k in range(len(RISES)):
                world.add(f"blast_{i}_{k}", _fire(k, i), shown=False)
            world.add(f"scorch_{i}", _scorch(i), shown=False)
            world.add_lamp(f"gas_{i}_flash", (0, 0, 1), 0.018, (1.0, 0.66, 0.32), 8.1e7, shown=False)  # small, or else one sees them in the flames
            world.add_lamp(f"gas_{i}_glow", (0, 0, 1), 0.018, (1.0, 0.42, 0.12), 3.4e6, shown=False)

    def dress(self, world, now):
        for i, row in enumerate(self.rows):
            fuse, age, (x, y, z) = float(now["fuse"][i]), float(now["age"][i]), map(float, now["at"][i])
            hisses, flicker = fuse >= 0 and age < 0, int(max(fuse, 0.0) / 0.05) % JETS
            for k in range(JETS):
                world.show_part(f"thing_{row:02d}", f"jet_{k}", hisses and flicker == k)
            stage = next((k for k in range(len(RISES)) if BEGINS[k] <= age < BEGINS[k + 1]), None)
            for k in range(len(RISES)):
                world.show_added(f"blast_{i}_{k}", k == stage)
            if stage is not None:
                world.move_added(f"blast_{i}_{stage}", (x, y, max(z, 0.10) + RISES[stage]))
            world.show_added(f"scorch_{i}", age > BEGINS[2])
            if age > BEGINS[2]:
                world.move_added(f"scorch_{i}", (x, y, 0.007))
            flash, glow = 0 <= age < BEGINS[4], (hisses and flicker % 2 == 0) or BEGINS[4] <= age < BEGINS[6]
            for name, lit, high in (("flash", flash, 0.75), ("glow", glow, 0.35)):
                world.show_lamp(f"gas_{i}_{name}", lit)
                if lit:
                    world._draw.place(f"{LAMPS}/gas_{i}_{name}", (x, y, z + high))

    def marks(self, now):
        found = []
        for i in range(len(self.rows)):
            fuse, age, (x, y, _) = float(now["fuse"][i]), float(now["age"][i]), now["at"][i]
            if (fuse >= 0 and age < 0 and int(fuse / 0.2) % 2 == 0) or 0 <= age < 1.2:
                far = self.FAR * (1.0 if age < 0 else min(1.0, 0.25 + age / 0.3))
                around = np.linspace(0, math.tau, 25)
                found.append(Mark(np.column_stack([x + far * np.cos(around), y + far * np.sin(around)]).tolist(), (255, 140, 40), 0.10))
        return found


# When each picture of a blast begins, in seconds after it, and when the last one is over; how far it has risen
BEGINS = (0.0, 0.05, 0.12, 0.22, 0.38, 0.62, 1.0, 1.5, 2.1, 2.8)
RISES = (0.10, 0.18, 0.28, 0.40, 0.55, 0.75, 1.00, 1.25, 1.45)
EMBER, JETS = paint("ff9440", glow=4.0), 4


def _jet(k: int) -> Model:
    """Burning gas out of a torn valve: a flame that leaves it slim and fast."""
    long = (0.62, 0.50, 0.68, 0.55)[k]
    model = []
    for mesh, colour in fire(long, 0.30, 11 * k + 2, glow=1.7):
        v = np.array(mesh[0])
        v[:, :2] *= np.clip(0.16 + 2.2 * v[:, 2:] / long, 0, 1)
        mesh = Skin(v, mesh[1], mesh.uv, mesh.normals) if isinstance(mesh, Skin) else (v, mesh[1])
        model.append(Part(moved(mesh, VALVE + 0.02 * JET, 0, 0, -math.atan2(JET[1], JET[2])), colour))
    return model


def _around(count: int, seed: int) -> np.ndarray:
    """Directions, evenly spread, fewer of them down than up."""
    way = np.random.default_rng(seed).normal(size=(count, 3))
    way /= np.linalg.norm(way, axis=1)[:, None]
    for _ in range(40):  # each one gives way to the others
        apart = way[:, None] - way[None]
        way += 0.06 * (apart / (np.sum(apart**2, axis=2, keepdims=True) + 0.02)).mean(axis=1)
        way /= np.linalg.norm(way, axis=1)[:, None]
    way[:, 2] = np.where(way[:, 2] < 0, 0.45 * way[:, 2], way[:, 2])
    return way


# How far the sparks of a blast have flown, how long the line is that each draws in a picture, and how far they have fallen
SPARKS = {0: (0.50, 0.12, 0.0), 1: (0.95, 0.10, 0.0), 2: (1.35, 0.07, 0.02), 3: (1.70, 0.05, 0.10), 4: (2.00, 0.03, 0.32)}


def _fire(k: int, seed: int = 0) -> Model:
    """A blast from its middle, as it looks at one moment after the other, with sparks that fly out of it."""
    model = blast(k, 7 * seed)
    if k in SPARKS:
        far, long, falls = SPARKS[k]
        rng, lines = np.random.default_rng(5 + seed), []
        for way in _around(90, 5 + seed):
            share, low = rng.uniform(0.45, 1.3), falls * rng.uniform(0.5, 1.2)
            at = way * far * share - (0, 0, low)
            lines.append(tube([at - way * long * share + (0, 0, 0.4 * low), at], (0.0004, rng.uniform(0.0007, 0.0016)), 5))
        model.append(Part(join(*lines), EMBER))
    return model


def _scorch(seed: int) -> Model:
    """Soot on the floor."""
    x, y = np.meshgrid((-1.0, 1.0), (-1.0, 1.0), indexing="ij")
    p, up = np.stack([1.05 * x, 1.05 * y, 0 * x], axis=2), np.broadcast_to((0.0, 0.0, 1.0), (2, 2, 3))
    return [Part(sheet(p, up, np.stack([0.5 + 0.5 * x, 0.5 + 0.5 * y], axis=2), back=True), real(f"soot_{seed % 4}", clear=0.3, lay="own"))]
