"""What the golem of the arctic station will do if nothing disturbs it, and ways through its hall on which it
notices nobody. The script that shows how to win uses it. Models get no such knowledge. Needs no simulator.

    python -m haul.places.station_round        tells when the cart can cross the hall, and for how long nobody
                                               is seen next to the things that are worth something
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from haul.foes import CHEST
from haul.house import ROOM, House, solids
from haul.perils import WHEELS
from haul.places.station import Golem
from haul.robot import CLOSEST
from haul.shapes import Box, gaps
from haul.ways import Ways

TICK = 0.25  # seconds between two looks at everything
CELL = 0.5  # metres between two places. The middle of every doorway is one of them
HORIZON = 125.0  # seconds that it thinks ahead, which is more than a whole round
ALMOST = 0.9  # metres; from so close the golem notices a robot behind its back, too
STRAIGHT, ACROSS = 3, 4  # ticks from one place to the next one, at 0.7 m/s


class Now(NamedTuple):
    """Where the golem is on its round."""

    at: tuple[float, float]
    look: float
    goal: int  # the place of its beat to which it goes
    stopped: float = 0.0  # seconds that it has been standing there

    @classmethod
    def of(cls, golem: Golem, time: float) -> Now:
        return cls((float(golem._at[0]), float(golem._at[1])), float(golem._look), golem._next, 0.0 if golem._stopped_at is None else time - golem._stopped_at)


class Round:
    def __init__(self, house: House, ways: Ways):
        self.ways = ways
        boxes = [b for b in solids(house) if b.center[2] + b.half[2] > CHEST and b.center[2] - b.half[2] < Golem.eye]
        self._half, self._at = np.array([b.half for b in boxes]), np.array([b.center for b in boxes])
        yaws = np.array([b.yaw for b in boxes])
        self._cos, self._sin = np.cos(yaws), np.sin(yaws)
        rows = self.ahead(Now(Golem.BEAT[0], 0.0, 0), 300.0)
        one, least = round(100 / TICK), round(40 / TICK)  # it walks then, and has been round once
        apart = np.linalg.norm(rows[one + least :, :2] - rows[one, :2], axis=1)
        self.seconds = float((least + int(np.argmin(apart[: round(140 / TICK)]))) * TICK)  # of the whole round

    def ahead(self, now: Now, seconds: float) -> np.ndarray:
        """Where it will be if it notices nothing: x, y and where it looks, a row for every TICK from now on."""
        (x, y), look, goal, stopped = now
        beat, fine = Golem.BEAT, 0.05
        way = [beat[goal]]
        if _beside(np.array((x, y)), np.array(beat[goal - 1]), np.array(beat[goal])) > 0.35:  # it comes back from somewhere
            found = self.ways.route((x, y), beat[goal])
            way = way if found is None else [(float(p[0]), float(p[1])) for p in found[1:]]
        rows, every = [], round(TICK / fine)

        def turned(to: float) -> float:
            return look + max(-3.0, min(3.0, 4.0 * math.remainder(to - look, math.tau))) * fine

        for step in range(round(seconds / fine) + 1):
            if step % every == 0:
                rows.append((x, y, look))
            if math.hypot(beat[goal][0] - x, beat[goal][1] - y) < 0.20:
                stop = Golem.STOPS.get(goal)
                if stop:
                    look, stopped = turned(stop[1]), stopped + fine
                if not stop or stopped > stop[0]:
                    goal, stopped = (goal + 1) % len(beat), 0.0
                    way = [beat[goal]]
                continue
            while len(way) > 1 and math.hypot(way[0][0] - x, way[0][1] - y) < 0.18:
                way.pop(0)
            dx, dy = way[0][0] - x, way[0][1] - y
            far = max(math.hypot(dx, dy), 1e-9)
            share = min(min(Golem.walks, 3 * far + 0.1) * fine / far, 1.0)
            x, y, look = x + dx * share, y + dy * share, turned(math.atan2(dy, dx))
        return np.array(rows)

    def free(self, places, points) -> np.ndarray:
        """For pairs of its place and the robot's whether nothing stands between its eyes and the robot's chest."""
        places, points = np.asarray(places, dtype=float), np.asarray(points, dtype=float)
        found, down = np.ones(len(points), dtype=bool), CHEST - Golem.eye
        above = Golem.eye - self._at[:, 2]
        z = np.sort([(-self._half[:, 2] - above) / down, (self._half[:, 2] - above) / down], axis=0)
        for i in range(0, len(points), 600):
            start, way = places[i : i + 600], points[i : i + 600] - places[i : i + 600]
            x, y = start[:, :1] - self._at[:, 0], start[:, 1:] - self._at[:, 1]
            a, b = self._cos * x + self._sin * y, self._cos * y - self._sin * x
            c, d = self._cos * way[:, :1] + self._sin * way[:, 1:], self._cos * way[:, 1:] - self._sin * way[:, :1]
            c, d = np.where(np.abs(c) < 1e-9, 1e-9, c), np.where(np.abs(d) < 1e-9, 1e-9, d)
            one, two = (-self._half[:, 0] - a) / c, (self._half[:, 0] - a) / c
            first, last = np.maximum(np.minimum(one, two), z[0]), np.minimum(np.maximum(one, two), z[1])
            one, two = (-self._half[:, 1] - b) / d, (self._half[:, 1] - b) / d
            first, last = np.maximum(first, np.minimum(one, two)), np.minimum(last, np.maximum(one, two))
            found[i : i + 600] = ~np.any((first <= last) & (last > 0) & (first < 1), axis=1)
        return found

    def sees(self, rows, points, farther: float = 0.0, wider: float = 0.0) -> np.ndarray:
        """For pairs of rows of `ahead` and places of the robot, or many of one and one of the other."""
        rows, points = np.atleast_2d(np.asarray(rows, dtype=float)), np.atleast_2d(np.asarray(points, dtype=float))
        count = max(len(rows), len(points))
        rows, points = np.broadcast_to(rows, (count, 3)), np.broadcast_to(points, (count, 2))
        found = _in_view(rows, points, farther, wider)
        some = np.flatnonzero(found)
        if len(some):
            found[some] = self.free(rows[some, :2], points[some])
        return found


def _beside(point: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    """How far a point is from a line between two others."""
    share = float(np.clip(np.dot(point - a, b - a) / np.dot(b - a, b - a), 0, 1))
    return float(np.linalg.norm(a + share * (b - a) - point))


def _in_view(rows, points, farther: float, wider: float) -> np.ndarray:
    x, y = points[..., 0] - rows[..., 0], points[..., 1] - rows[..., 1]
    far = np.hypot(x, y)
    off = np.abs((np.arctan2(y, x) - rows[..., 2] + math.pi) % math.tau - math.pi)
    return (far < Golem.sees + farther) & ((off < Golem.wide + wider) | (far < ALMOST + farther))


class Care(NamedTuple):
    """How much more than it does the golem is taken to notice."""

    farther: float = 0.3  # metres
    wider: float = math.radians(8)
    hears: float = WHEELS + 0.3  # metres
    longer: int = 2  # ticks before and after


CAREFUL, BOLD = Care(), Care(0.0, 0.0, 0.0, 0)


class Leg(NamedTuple):
    starts: float  # seconds from now
    points: np.ndarray


class Plan(NamedTuple):
    legs: list[Leg]
    arrives: float  # seconds from now


class Sneak:
    """Ways on a grid of places and times. `rows` always tells where the golem will be, from now on."""

    def __init__(self, house: House, ways: Ways):
        self.house, self.ways, self.round = house, ways, Round(house, ways)
        cells = np.array(list(house.rooms), dtype=float) * ROOM
        self.low = cells.min(axis=0) - ROOM / 2
        size = np.round((cells.max(axis=0) + ROOM / 2 - self.low) / CELL).astype(int) + 1
        self.points = self.low + np.stack(np.meshgrid(*(np.arange(n) for n in size), indexing="ij"), axis=-1) * CELL
        self.shape = tuple(int(n) for n in size)
        flat = self.points.reshape(-1, 2)
        inside = np.array([house.room_at(p) is not None for p in flat])
        self._room = np.where(inside, ways.free(flat), 0.0)
        self._between = {way: ways.free(flat + CELL / 2 * np.array(way)) for way in ((1, 0), (0, 1), (1, 1), (1, -1))}
        self._open: dict[tuple[int, int], np.ndarray] = {}

    # ---------------------------------------------------------------- what the golem notices, and when

    def _open_from(self, x: float, y: float) -> np.ndarray:
        """All places to which its sight is free from there."""
        key = round(x / 0.2), round(y / 0.2)
        if key not in self._open:
            place = np.array(key) * 0.2
            flat = self.points.reshape(-1, 2)
            near = np.flatnonzero((np.hypot(*(flat - place).T) < Golem.sees + 0.7) & (self._room >= CLOSEST))
            found = np.zeros(len(flat), dtype=bool)
            found[near] = self.round.free(np.broadcast_to(place, (len(near), 2)), flat[near])
            self._open[key] = found.reshape(self.shape)
        return self._open[key]

    def danger(self, rows: np.ndarray, care: Care) -> tuple[np.ndarray, np.ndarray]:
        """For every tick and place whether it sees a robot there, and whether it would hear one drive."""
        seen, loud = np.zeros((len(rows), *self.shape), dtype=bool), np.zeros((len(rows), *self.shape), dtype=bool)
        for t, row in enumerate(rows):
            seen[t] = _in_view(row, self.points, care.farther, care.wider) & self._open_from(row[0], row[1])
            if care.hears:
                loud[t] = np.hypot(self.points[..., 0] - row[0], self.points[..., 1] - row[1]) < care.hears
        return _longer(seen, care.longer), loud

    def exposed(self, rows: np.ndarray, places, first: int = 0, care: Care = BOLD) -> float:
        """Seconds for which it would see a robot without a break that is at these places, one every tick from a tick on."""
        places = np.atleast_2d(places)
        count = min(len(places), len(rows) - first)
        if count <= 0:
            return 0.0
        most = now = 0
        for seen in self.round.sees(rows[first : first + count], places[:count], care.farther, care.wider):
            now = now + 1 if seen else 0
            most = max(most, now)
        return most * TICK

    def fits(self, rows: np.ndarray, tail: np.ndarray, care: Care, moves: bool = True) -> np.ndarray:
        """For every tick whether a robot can begin then to be at the places of `tail`, one after the other."""
        count, last = len(rows), len(tail)
        good = np.zeros(count, dtype=bool)
        if last > count:
            return good
        good[: count - last + 1] = True
        still = np.ptp(tail, axis=0).max() < 0.01

        def bad(some: np.ndarray, place) -> np.ndarray:
            noticed = self.round.sees(some, place, care.farther, care.wider)
            if care.hears and moves:
                noticed |= np.hypot(some[:, 0] - place[0], some[:, 1] - place[1]) < care.hears
            return noticed

        if still:
            sums = np.concatenate([[0], np.cumsum(_longer(bad(rows, tail[0]), care.longer))])
            starts = np.arange(count - last + 1)
            good[starts] &= sums[starts + last] == sums[starts]
        else:
            for m in range(0, last, 2):
                noticed = _longer(bad(rows[m:], tail[m]), care.longer)
                good[: count - last + 1] &= ~noticed[: count - last + 1]
        return good

    def when(self, rows: np.ndarray, tail: np.ndarray, care: Care) -> float | None:
        """Seconds until a robot that waits at the first place of `tail` can set off."""
        good = self.fits(rows, tail, care)
        waits = ~np.logical_or.accumulate(self.round.sees(rows, tail[0], care.farther, care.wider))
        good[1:] &= waits[1:]
        found = np.flatnonzero(good)
        return float(found[0] * TICK) if len(found) else None

    # ---------------------------------------------------------------- ways

    def _near(self, point, others: Sequence[Box]) -> list[tuple[tuple[int, int], int]]:
        """Places of the grid that can be reached straight from a point, and in how many ticks."""
        point = np.asarray(point, dtype=float)
        i, j = np.round((point - self.low) / CELL).astype(int)
        found = []
        for a in range(max(i - 1, 0), min(i + 2, self.shape[0])):
            for b in range(max(j - 1, 0), min(j + 2, self.shape[1])):
                other = self.points[a, b]
                far = float(np.linalg.norm(other - point))
                room = self.ways.free(np.linspace(point, other, 8), others)
                if room.min() >= min(CLOSEST, room[0]) - 0.02 and room[-1] >= CLOSEST:
                    found.append(((a, b), math.ceil(far / 0.6 / TICK) if far > 0.05 else 0))
        return found

    def _moves(self, others: Sequence[Box]) -> tuple[np.ndarray, list]:
        """Where one can stand, and for each direction the ticks that a step takes and where one can arrive by it."""
        flat = self.points.reshape(-1, 2)

        def free(room, points):
            return ((np.minimum(room, gaps(points, others)) if others else room) >= CLOSEST).reshape(self.shape)

        stand, moves = free(self._room, flat), []
        for (dx, dy), room in self._between.items():
            both = free(room, flat + CELL / 2 * np.array((dx, dy))) & stand & _moved(stand, -dx, -dy)  # by where the step begins
            ticks = ACROSS if dx and dy else STRAIGHT
            moves += [(dx, dy, ticks, _moved(both, dx, dy)), (-dx, -dy, ticks, both)]
        return stand, moves

    def hide(self, rows: np.ndarray, start, care: Care, others: Sequence[Box] = ()) -> Plan | None:
        """The way to the closest place where it is never noticed."""
        return self.plan(rows, start, None, None, care, others)

    def plan(self, rows: np.ndarray, start, goal, tail: np.ndarray | None, care: Care, others: Sequence[Box] = ()) -> Plan | None:
        """The way on which a robot gets soonest from one point to another without being noticed, and can then
        be at the places of `tail`. After that it can still get to a place where it is never seen."""
        begins, ends = self._near(start, others), [] if goal is None else self._near(goal, others)
        if not begins or not (ends or goal is None):
            return None
        count = len(rows)
        stand, moves = self._moves(others)
        seen, loud = self.danger(rows, care)
        never = ~(seen | loud).any(axis=0) & stand
        seen[:4] = False  # it takes the golem almost a second to notice what it sees
        still = ~seen & stand
        quiet = still & ~loud
        # The robot can wait where it is as long as it is not seen there
        here = self.round.sees(rows, start, care.farther, care.wider)
        stays = ~np.logical_or.accumulate(here)
        stays[:4] = True
        if care.hears:
            stays &= np.hypot(rows[:, 0] - start[0], rows[:, 1] - start[1]) >= care.hears
        came = np.zeros((count, *self.shape), dtype=bool)
        source = np.zeros((count, *self.shape), dtype=bool)
        for cell, ticks in begins:
            source[(slice(ticks, None), *cell)] = stays[: count - ticks]
        good = back = None
        if goal is not None:
            good = self.fits(rows, tail, care)
            if self.round.sees(rows, tail[-1], care.farther, care.wider).any():
                back = self._can_leave(still, quiet, moves)
        first = self._first(begins, moves)
        found = None
        for t in range(count):
            now = source[t] & still[t]
            if t:
                now = now | (came[t - 1] & still[t])
            for dx, dy, ticks, ok in moves:
                if t >= ticks and came[t - ticks].any():
                    now = now | (_moved(came[t - ticks] & quiet[t - ticks], dx, dy) & ok & quiet[t])
            came[t] = now
            if goal is None and (now & never).any():
                found = t, tuple(int(k) for k in np.argwhere(now & never)[0]), t
                break
            for cell, ticks in ends:
                then = t + ticks
                if now[cell] and then < count and good[then]:
                    after = then + len(tail) + ticks
                    if back is None or (after < count and back[(after, *cell)]):
                        found = min(found or (then, cell, t), (then, cell, t))
            if found and found[0] <= t + 1:
                break
        if found is None:
            return None
        arrives, cell, t = found
        steps = self._steps(cell, t, came, source, quiet, still, moves, first, dict(begins))
        return Plan(self._legs(steps, start, goal, dict(begins)), arrives * TICK)

    def _first(self, begins, moves) -> np.ndarray:
        """Ticks to every place if there were no golem."""
        first = np.full(self.shape, 10_000)
        waves: list[np.ndarray] = []
        for t in range(600):
            now = np.zeros(self.shape, dtype=bool)
            for cell, ticks in begins:
                if ticks == t:
                    now[cell] = True
            for dx, dy, ticks, ok in moves:
                if t >= ticks:
                    now |= _moved(waves[t - ticks], dx, dy) & ok
            now &= first > t
            first[now] = t
            waves.append(now)
            if t > 8 and not any(w.any() for w in waves[-ACROSS:]):
                break
        return first

    def _can_leave(self, still, quiet, moves) -> np.ndarray:
        """For every tick and place whether one gets from there to where one is not seen at all."""
        count = len(still)
        safe = still.all(axis=0)
        found = np.zeros_like(still)
        found[-1] = safe
        for t in range(count - 2, -1, -1):
            now = safe | (found[t + 1] & still[t])
            for dx, dy, ticks, ok in moves:
                if t + ticks < count:
                    now = now | (_moved(found[t + ticks] & quiet[t + ticks] & ok, -dx, -dy) & quiet[t])
            found[t] = now
        return found

    def _steps(self, cell, t, came, source, quiet, still, moves, first, begins) -> list[tuple[int, tuple[int, int]]]:
        """Back from the end to the start. It leaves as late as it can and takes the shortest way that there is."""
        steps = [(t, cell)]
        while True:
            if source[(t, *cell)] and first[cell] >= begins.get(cell, 10_000):
                return steps[::-1]
            best = None
            for dx, dy, ticks, ok in moves:
                other, then = (cell[0] - dx, cell[1] - dy), t - ticks
                if then < 0 or not (0 <= other[0] < self.shape[0] and 0 <= other[1] < self.shape[1]) or not ok[cell]:
                    continue
                if came[(then, *other)] and quiet[(then, *other)] and quiet[(t, *cell)]:
                    best = min(best or (10**9, 0, other), (int(first[other]) + ticks, ticks, other))
            waits = t > 0 and came[(t - 1, *cell)] and still[(t, *cell)]
            if best and (best[0] <= first[cell] or not waits):
                t, cell = t - best[1], best[2]
            elif waits:
                t -= 1
            else:
                return steps[::-1]
            steps.append((t, cell))

    def _legs(self, steps, start, goal, begins) -> list[Leg]:
        (t, cell), legs = steps[0], []
        starts, points = t - begins.get(cell, 0), [np.asarray(start, dtype=float), self.points[cell]]
        waited = 0
        for (t0, c0), (t1, c1) in zip(steps, steps[1:]):
            if c0 == c1:
                waited += t1 - t0
                continue
            if waited > 2 and len(points) > 1:
                legs.append(Leg(starts * TICK, np.array(points)))
                starts, points = t0, [self.points[c0]]
            waited = 0
            points.append(self.points[c1])
        if waited > 2 and len(points) > 1:
            legs.append(Leg(starts * TICK, np.array(points)))
            starts, points = steps[-1][0], [self.points[steps[-1][1]]]
        legs.append(Leg(starts * TICK, np.array(points if goal is None else [*points, np.asarray(goal, dtype=float)])))
        return legs


def _moved(a: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(a)
    n, m = a.shape
    out[max(dx, 0) : n + min(dx, 0), max(dy, 0) : m + min(dy, 0)] = a[max(-dx, 0) : n + min(-dx, 0), max(-dy, 0) : m + min(-dy, 0)]
    return out


def _longer(seen: np.ndarray, ticks: int) -> np.ndarray:
    """The same, but some ticks before it begins and after it ends as well."""
    found = seen.copy()
    for n in range(1, ticks + 1):
        found[n:] |= seen[:-n]
        found[:-n] |= seen[n:]
    return found


# ---------------------------------------------------------------- what it is good for


def lane(low: float, high: float, speed: float, x: float = 0.0, acceleration: float = 0.8) -> np.ndarray:
    """Where a robot is every tick that drives north from rest to rest."""
    from haul.body import glide

    gone = np.array([0.0, *(far for far, _ in glide(high - low, speed, acceleration))])[:: round(TICK / 0.01)]
    return np.column_stack([np.full(len(gone) + 1, x), low + np.append(gone, high - low)])


def main() -> None:
    from haul.places import house_of

    house = house_of()
    ways = Ways(house)
    sneak = Sneak(house, ways)
    print(f"a round takes {sneak.round.seconds:.1f} s")
    rows = sneak.round.ahead(Now(Golem.BEAT[0], 0.0, 0), sneak.round.seconds + 130)
    print("where it is:", [(round(t * TICK), *np.round(rows[t], 1).tolist()) for t in range(0, round(sneak.round.seconds / TICK), 20)])
    once = round(sneak.round.seconds / TICK)
    for from_y in (-3.1, -0.6):
        for speed in (0.50, 0.55, 0.60, 0.65, 0.70, 0.80):
            for name, care in (("careful", CAREFUL), ("bold", BOLD)):
                good = sneak.fits(rows, lane(from_y, 23.09, speed), care)[:once]
                times = np.flatnonzero(good) * TICK
                print(f"the cart from y = {from_y} at {speed} m/s, {name}: {len(times) * TICK:.1f} s of a round are good, from {times.min() if len(times) else '-'} to {times.max() if len(times) else '-'}")
    turns = np.arange(16) * math.tau / 16
    for v in house.valuables:
        if v.at[1] < 3 and v.at[0] > -3:
            continue
        spots = np.array(v.at[:2]) + 0.58 * np.column_stack([np.cos(turns), np.sin(turns)])
        spots = spots[ways.free(spots) >= CLOSEST - 0.03]
        best = 0.0
        for spot in spots:
            free = ~sneak.round.sees(rows[: 2 * once], spot)
            runs, now = 0, 0
            for good in free:
                now = now + 1 if good else 0
                runs = max(runs, now)
            best = max(best, min(runs * TICK, sneak.round.seconds))
        print(f"{v.kind.name:18s} at {np.round(v.at[:2], 1).tolist()} in {v.room}: nobody is seen there for {best:.0f} s of a round")


if __name__ == "__main__":
    main()
