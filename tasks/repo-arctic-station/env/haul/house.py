"""What a house is made of: rooms, walls, floors, valuables, the truck and the docks. In this code the whole
station is called a house.

As in the game, a level is put together from square rooms on a grid with doorways in the middle of
their sides, and it starts at the truck. The rooms here are 6 metres wide, which is our own choice.
What this level looks like is in haul.places.station.

The house stands on z = 0. The middle of cell (i, j) is at (ROOM * i, ROOM * j), and the truck is
in cell (0, -1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np

from haul import decor, furniture as f
from haul.decor import CUT, DOOR_HIGH, DOOR_WIDE, WALL, WALL_HIGH, cage_lamp
from haul.furniture import Glow, Piece
from haul.hardware import nut, pipe, put, screw
from haul.joinery import disc, tiled
from haul.paint import Paint, paint
from haul.shapes import Box, Mesh, Model, Part, block, cylinder, join, merged, moved, placed, prism, ring, rounded_block, turned, upright
from haul.stuff import real
from haul.things import Kind
from haul.turns import turn_z

ROOM = 6.0
INSIDE = ROOM / 2 - WALL / 2  # from the middle of a room to its walls
BEHIND = 1.0  # so far an outer wall goes on, unseen, behind its other side

SIDES = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}
OPPOSITE = {"n": "s", "e": "w", "s": "n", "w": "e"}
Cell = tuple[int, int]

PLATFORM = 0.80  # half the side of an extraction platform
TRUCK_HALF = np.array([1.15, 1.25])  # inside, across and along
TRUCK_AT = np.array([0.0, -1.45])  # its middle, from the middle of its room
BUTTON_RADIUS, BUTTON_DEEP = 0.05, 0.015
LAMP = 62000  # how strong the light of a room is


@dataclass(frozen=True)
class Style:
    """What a kind of room looks like."""

    floor: str  # planks, tiles or concrete
    ground: tuple[Paint, Paint]
    panel: Paint  # the lower part of its walls
    wall: Paint
    lamp: tuple[float, float, float]
    strength: float  # of its lamp
    ceiling: Paint | None  # seen by the robot, and not from outside; it keeps out the light of the sky
    frame: Paint  # around its doors


class Loose(NamedTuple):
    """Something that physics moves and that is worth nothing, such as the body of the golem. `fixed` names the ways in which it cannot move: "x y z" along the axes of the house and
    "rx ry rz" around them."""

    name: str
    mass: float  # kg
    solids: tuple
    model: Model
    at: tuple[float, float, float]
    yaw: float = 0.0
    fixed: str = ""
    surface: str = "plain"
    drag: float = 0.05
    castors: tuple = ()  # wheels that roll and swivel freely: the radius and the middle of each


class Placed(NamedTuple):
    """A piece of furniture somewhere in the house."""

    piece: Piece
    at: tuple[float, float]
    yaw: float

    def out(self, point) -> np.ndarray:
        return turn_z(self.yaw) @ np.asarray(point, dtype=float) + (*self.at, 0.0)

    def boxes(self) -> list[Box]:
        return [Box(b.half, tuple(self.out(b.center)), b.yaw + self.yaw) for b in self.piece.solids]


@dataclass
class Room:
    cell: Cell
    kind: str
    doors: dict[str, Cell] = field(default_factory=dict)  # by side
    pieces: list[Placed] = field(default_factory=list)
    open: set[str] = field(default_factory=set)  # sides without a wall, which are among the doors too
    look: Style | None = None

    @property
    def middle(self) -> np.ndarray:
        return ROOM * np.array(self.cell, dtype=float)

    @property
    def style(self) -> Style:
        return self.look


class Valuable(NamedTuple):
    kind: Kind
    worth: int  # dollars at the start
    at: tuple[float, float, float]
    yaw: float
    room: Cell


class Button(NamedTuple):
    """A big button on a post, pressed from above."""

    at: tuple[float, float, float]  # the top of its cap
    yaw: float  # of the post's screen, which looks along x


@dataclass
class House:
    seed: int
    rooms: dict[Cell, Room]
    valuables: list[Valuable]
    exits: list[Cell]  # extraction rooms
    buttons: list[Button]  # one for every extraction room, then the truck's
    cart: tuple[float, float, float]  # where it starts: x, y and turn
    robot: tuple[float, float, float]
    goal: int  # dollars to bring to each exit
    loose: list[Loose] = field(default_factory=list)
    night: float = 95.0  # how bright it is where no lamp shines
    sky: str = ""  # what is above it where there is no ceiling, a photograph of haul.stuff
    torch: float = 0.0  # how bright the lamps of the robot itself are, 1 at most

    def room_at(self, point) -> Cell | None:
        cell = (round(point[0] / ROOM), round(point[1] / ROOM))
        return cell if cell in self.rooms else None

    @property
    def truck(self) -> np.ndarray:
        """The middle of the truck."""
        return self.rooms[0, -1].middle + TRUCK_AT


# ---------------------------------------------------------------- the plan


def complete(seed: int, found: dict[Cell, Room], valuables: list[Valuable], exits: list[Cell], **more) -> House:
    """With a button for each of its exits and one in the truck, where the cart and the robot are."""
    buttons = []
    for cell in exits:
        room = found[cell]
        side = next(iter(room.doors))
        into = -np.array(SIDES[side], dtype=float)
        across = np.array([-into[1], into[0]])
        post = room.middle + (into * 0.55 + across) * 1.12
        buttons.append(Button((*post, 0.78), math.atan2(-into[1], -into[0])))
    dock = found[0, -1].middle + TRUCK_AT
    buttons.append(Button((dock[0] - 0.92, dock[1] - 0.20, 0.78), 0.0))
    return House(
        seed,
        found,
        valuables,
        exits,
        buttons,
        cart=(dock[0], dock[1] + 0.45, math.pi / 2),
        robot=(dock[0], dock[1] - 0.72, math.pi / 2),
        **more,
    )


def _beside(cell: Cell, side: str) -> Cell:
    dx, dy = SIDES[side]
    return cell[0] + dx, cell[1] + dy


def connect(found, cell: Cell, side: str) -> None:
    """A doorway between a room and the one on that side of it."""
    other = _beside(cell, side)
    found[cell].doors[side] = other
    found[other].doors[OPPOSITE[side]] = cell


# ---------------------------------------------------------------- furniture


def against(room: Room, piece: Piece, side: str, along: float) -> None:
    """Put a piece at a wall, so far along it from the middle: to the east, or to the north."""
    into = -np.array(SIDES[side], dtype=float)
    yaw = math.atan2(into[1], into[0]) - math.pi / 2
    if abs(into[0]) > 0.5:
        at = np.array([-into[0] * (INSIDE - 0.02), along])
    else:
        at = np.array([along, -into[1] * (INSIDE - 0.02)])
    room.pieces.append(Placed(piece, tuple(room.middle + at), yaw))


# ---------------------------------------------------------------- walls and floors


class Side(NamedTuple):
    """One side of a room, with its wall."""

    room: Room
    line: np.ndarray  # the middle of the wall
    yaw: float  # turns +y to the inside of the room
    door: bool
    first: bool  # not yet met from the room behind it


def _sides(house: House):
    seen = set()
    for room in house.rooms.values():
        for side, direction in SIDES.items():
            if side in room.open:
                continue
            into = -np.array(direction, dtype=float)
            line = room.middle - into * ROOM / 2
            key = tuple(np.round(line * 2).astype(int))
            yaw = math.atan2(into[1], into[0]) - math.pi / 2
            yield Side(room, line, yaw, side in room.doors, key not in seen)
            seen.add(key)


def walls(house: House) -> list[Box]:
    """What is solid of them. Physics pushes what got into a wall out of it on the nearer side. That
    must never be the outside, so an outer wall is far thicker than what is seen of it, also around
    the corners of the house, and an inner wall that ends at one goes on inside of it."""
    found = []
    for room, line, yaw, door, first in _sides(house):
        behind = 2 * line - room.middle  # the middle of the next cell
        along = ROOM * turn_z(yaw)[:2, 0]
        beyond = {s: [house.room_at(at + s * along) for at in (room.middle, behind)] for s in (-1, 1)}
        if house.room_at(behind) is None:
            x0, x1 = (s * (ROOM / 2 + (WALL / 2 if beyond[s][1] else BEHIND)) for s in (-1, 1))
            found.append(_wall_box(line, yaw, x0, x1, -BEHIND / 2, 0, WALL_HIGH, WALL + BEHIND))
        elif first:
            ends = {s * ROOM / 2: s * (ROOM / 2 + (0 if all(beyond[s]) else BEHIND)) for s in (-1, 1)}
            found += [_wall_box(line, yaw, ends.get(x0, x0), ends.get(x1, x1), 0, z0, z1, WALL) for x0, x1, z0, z1 in _spans(door)]
    return found


def shell(house: House) -> tuple[Model, Model]:
    """Floors and walls up to CUT, and the rest of the walls."""
    low: Model = []
    high: Model = []
    core = paint("2a2522", rough=0.9)
    face = WALL / 2 - 0.004
    for room in house.rooms.values():
        low += [Part(moved(mesh, (*room.middle, 0)), colour) for mesh, colour in _floor(room)]
        if room.style.ceiling:
            high.append(Part(block((ROOM / 2, ROOM / 2, 0.02), (*room.middle, WALL_HIGH + 0.02)), room.style.ceiling))
    for number, (room, line, yaw, door, first) in enumerate(_sides(house)):
        style = room.style
        for x0, x1, z0, z1 in _spans(door):
            if first:
                for a, b, bucket in ((z0, min(z1, CUT), low), (max(z0, CUT), z1, high)):
                    if b > a:  # it goes on below the floor, or light would creep through
                        bucket.append(Part(_wall_mesh(line, yaw, x0, x1, 0, a or -0.03, b, WALL - 0.02), core))
            # The skin of the wall in this room's colours.
            for a, b, colour, thick in (
                (z0, min(z1, 0.95), style.panel, 0.010),
                (max(z0, 0.95), min(z1, CUT), style.panel, 0.030),
                (max(z0, CUT), z1, style.wall, 0.006),
            ):
                if b > a:
                    skin = Part(_wall_mesh(line, yaw, x0, x1, face, a or -0.01, b, thick), colour)
                    (low if b <= CUT else high).append(skin)
            if z0 == 0:
                low.append(Part(_wall_mesh(line, yaw, x0, x1, face, 0, 0.10, 0.034), style.panel))
        if door and first:
            low += [Part(moved(m, (*line, 0), yaw), style.frame) for m in _door_frame(low=True)]
            high += [Part(moved(m, (*line, 0), yaw), style.frame) for m in _door_frame(low=False)]
    for cell, room in house.rooms.items():
        if cell in house.exits and room.style.ceiling:
            high += placed(_press_hole(), (*room.middle, 0))
        if cell in house.exits and room.style.strength > 0.2:
            for x, y in _lamp_places(house, cell):
                high += placed(cage_lamp(), (*(room.middle + (x, y)), WALL_HIGH))
    return merged(low), merged(high)


def _lamp_places(house: House, cell: Cell) -> list[tuple[float, float]]:
    """Where in a room its light comes from: the middle, but both sides of a press."""
    return [(1.50, 0.0), (-1.50, 0.0)] if cell in house.exits else [(0.0, 0.0)]


def _spans(open_side: bool) -> list[tuple[float, float, float, float]]:
    """Parts of a wall: from, to, and their heights."""
    end = ROOM / 2
    if not open_side:
        return [(-end, end, 0.0, WALL_HIGH)]
    door = DOOR_WIDE / 2
    return [(-end, -door, 0.0, WALL_HIGH), (door, end, 0.0, WALL_HIGH), (-door, door, DOOR_HIGH, WALL_HIGH)]


def _wall_box(line, yaw, x0, x1, y, z0, z1, thick) -> Box:
    at = turn_z(yaw) @ np.array([(x0 + x1) / 2, y, (z0 + z1) / 2]) + (*line, 0.0)
    return Box(((x1 - x0) / 2, thick / 2, (z1 - z0) / 2), tuple(at), yaw)


def _wall_mesh(line, yaw, x0, x1, y, z0, z1, thick) -> Mesh:
    half, at, turn = _wall_box(line, yaw, x0, x1, y, z0, z1, thick)
    return moved(block(half), at, turn)


def _door_frame(low: bool) -> list[Mesh]:
    """The lining of a doorway, with a casing of two steps on both sides of the wall."""
    x, z0, z1 = DOOR_WIDE / 2, (0.0 if low else CUT), (CUT if low else DOOR_HIGH + 0.05)
    parts, y = [], WALL / 2
    for wide, deep, off in ((0.020, y + 0.006, 0.0), (0.100, 0.0, 0.0), (0.022, 0.0, 0.092)):  # lining, casing, its outer edge
        thick = 0.012 if off == 0 else 0.017
        for t in (1, -1) if deep == 0 else (0,):
            at, half = t * (y + 0.004 + thick), deep or thick
            parts += [block((wide / 2, half, (z1 - z0) / 2), (s * (x - 0.023 + off + wide / 2), at, (z0 + z1) / 2)) for s in (1, -1)]
            if not low:
                parts.append(block((x - 0.023 + off + wide, half, wide / 2), (0, at, DOOR_HIGH - 0.020 + off + wide / 2)))
    return parts


def _floor(room: Room) -> Model:
    a, b = room.style.ground
    rng = np.random.default_rng([abs(room.cell[0]) + 7, room.cell[1] + 9])
    half = ROOM / 2
    if room.style.floor == "tiles":
        size, dark, light = 0.5, [], []
        for i in range(round(ROOM / size)):
            for j in range(round(ROOM / size)):
                at = (-half + size * (i + 0.5), -half + size * (j + 0.5), -0.02)
                (light if (i + j) % 2 else dark).append(block((size / 2 - 0.004, size / 2 - 0.004, 0.02), at))
        return [Part(join(*light), a), Part(join(*dark), b), _bed(half)]
    if room.style.floor == "planks":
        parts: list[list[Mesh]] = [[], [], []]
        nails = []
        for i in range(40):
            y, x = -half + 0.15 * (i + 0.5), -half - rng.uniform(0, 1.8)
            while x < half:
                long = rng.uniform(1.5, 2.15)
                x0, x1 = max(x, -half), min(x + long, half)
                if x1 - x0 > 0.02:  # none of them lies quite even
                    parts[rng.integers(3)].append(moved(block(((x1 - x0) / 2 - 0.001, 0.0737, 0.02)), ((x0 + x1) / 2, y, -0.0202), roll=rng.normal(0, 0.0022)))
                    nails += [(end + rng.normal(0, 0.003), y + side + rng.normal(0, 0.004)) for end in (x0 + 0.018, x1 - 0.018) for side in (0.045, -0.045)]
                x += long
        shades = [a, b, f.replace_shade(a, 0.86)]
        return [Part(join(*p), c) for p, c in zip(parts, shades)] + [Part(tiled([disc(0, 0, 0.0033, n=7)], nails, 0.0003, lying=True), NAIL), _bed(half)]
    fields, edge = [[], []], 0.997
    for i in range(3):
        for j in range(3):
            fields[(i + j) % 2].append(block((edge, edge, 0.02), (-2 + 2 * i, -2 + 2 * j, -0.02)))
    spots = [part for x, y, wide in rng.uniform((-2.4, -2.4, 0.10), (2.4, 2.4, 0.34), (3, 3)) for part in decor.stain(a, x, y, wide, wide * rng.uniform(0.6, 1.2), (-half, half, -half, half), rng)]
    spots = [Part(piece, part.colour) for part in spots for x in (-2, 0, 2) for y in (-2, 0, 2) if (piece := decor._within(part.mesh, x - edge, x + edge, y - edge, y + edge))]  # the joints stay open
    return [Part(join(*fields[0]), a), Part(join(*fields[1]), b), *placed(spots, (0, 0, -decor.FACE), roll=math.pi / 2), _bed(half)]


def floors(house: House) -> list[Box]:
    """What everything stands on."""
    return [Box((60.0, 60.0, 0.05), (0, 0, -0.05))]


ABYSS = paint("08080a", rough=1.0)  # where nothing is to be seen
GROUT, NAIL = real("concrete_floor_02", "38342f"), paint("16120e", rough=0.7, metal=0.4)  # what is between tiles and below boards, and what holds these


def _bed(half: float) -> Part:
    return Part(block((half, half, 0.02), (0, 0, -0.024)), GROUT)


# ---------------------------------------------------------------- truck, platforms and buttons


HAZARD, BLACK = real("used_metal_yellow", wide=1.6), real("Metal028", "2a2b2c", rough=0.5, metal=0.3)
RUBBER, STEEL = real("Plastic012A", "1f1f20", rough=0.8), real("Metal063", "8b8c8b", rough=0.36)
TRUCK_PAINT, TRUCK_IN = real("painted_metal_shutter", "b9b4a8", rough=0.5, lay="upright"), real("plywood", "8f7350", wide=1.2, rough=0.6)
TREAD = real("DiamondPlate009", "5c5751", rough=0.45, metal=0.6)


def truck_parts() -> tuple[Model, Model, list[Box]]:
    """The truck's open loading space, seen from its middle, with its back door towards +y. Its
    lower part, its upper part and what of it is solid."""
    x, y = TRUCK_HALF
    solids = [
        Box((0.05, y + 0.05, 1.05), (x + 0.05, 0, 1.05)),
        Box((0.05, y + 0.05, 1.05), (-x - 0.05, 0, 1.05)),
        Box((x + 0.10, 0.05, 1.05), (0, -y - 0.05, 1.05)),
    ]
    low: Model = [Part(block((x, y, 0.004), (0, 0, 0.004)), TREAD)]
    high: Model = []
    for i, (half, at, _) in enumerate(solids):
        low.append(Part(block((half[0], half[1], CUT / 2), (at[0], at[1], CUT / 2)), TRUCK_PAINT))
        low.append(Part(block((half[0] - 0.002, half[1] - 0.002, 0.001), (at[0], at[1], CUT - 0.0005 + 0.0002 * i)), STEEL))  # its edge in pictures from above
        high.append(Part(block((half[0], half[1], (2.1 - CUT) / 2), (at[0], at[1], (2.1 + CUT) / 2)), TRUCK_PAINT))
    # Sheets of plywood inside, with rails of steel to lash things to
    rows = np.linspace(-y, y + 0.047, 3)
    for bucket, z0, z1, rail in ((low, 0.03, CUT, 0.52), (high, CUT + 0.004, 2.06, 1.42)):
        sheets = [block((0.005, (b - a) / 2 - 0.002, (z1 - z0) / 2), (s * (x - 0.005), (a + b) / 2, (z0 + z1) / 2)) for s in (1, -1) for a, b in zip(rows, rows[1:])]
        sheets += [block((x / 2 - 0.001, 0.005, (z1 - z0) / 2), (s * x / 2, -y + 0.005, (z0 + z1) / 2)) for s in (1, -1)]
        rails = [block((0.004, y - 0.03, 0.055), (s * (x - 0.014), 0, rail)) for s in (1, -1)] + [block((x - 0.03, 0.004, 0.055), (0, -y + 0.014, rail))]
        slots = [block((0.0045, 0.022, 0.008), (s * (x - 0.0145), yy, rail + dz)) for s in (1, -1) for yy in np.arange(-y + 0.1, y - 0.05, 0.10) for dz in (0.028, -0.028)]
        bucket += [Part(join(*sheets), TRUCK_IN), Part(join(*rails), STEEL), Part(join(*slots), RUBBER)]
        # The frame around the back door, and rails along the other edges
        edges = [block((0.058, 0.012, (z1 - z0) / 2 + 0.015), (s * (x + 0.05), y + 0.060, (z0 + z1) / 2)) for s in (1, -1)]
        edges += [block((0.022, 0.022, (z1 - z0) / 2 + 0.015), (s * (x + 0.082), -y - 0.082, (z0 + z1) / 2)) for s in (1, -1)]
        for z, wide, tall in ((0.05, 0.004, 0.05), (0.62, 0.007, 0.022)) if bucket is low else ((2.085, 0.057, 0.022),):
            edges += [block((wide, y + 0.052, tall), (s * (x + 0.106 - wide), 0, z)) for s in (1, -1)] + [block((x + 0.106, wide, tall), (0, -y - 0.106 + wide, z))]
        bucket.append(Part(join(*edges), STEEL))
    low += _striped(-x, x, y - 0.115, y - 0.005, 0.0085)
    for s in (1, -1):
        # Its lamps: one case with three ribbed glasses
        at, down = (s * (x + 0.05), y + 0.072), -math.pi / 2
        low.append(Part(join(moved(rounded_block((0.050, 0.148, 0.011), 0.016), (*at, 0.49), roll=down), block((0.055, 0.035, 0.09), (s * (x + 0.05), y + 0.085, 0.14))), RUBBER))
        for z, colour in ((0.584, paint("430805", rough=0.14, glow=0.03, coat=1.0)), (0.490, paint("7d4505", rough=0.14, coat=1.0)), (0.396, paint("5f5e59", rough=0.14, coat=1.0))):
            glass = [moved(rounded_block((0.041, 0.043, 0.008), 0.012), (at[0], at[1] + 0.011, z), roll=down)]
            low.append(Part(join(*glass, *(block((0.036, 0.0012, 0.0016), (at[0], at[1] + 0.0194, z + dz)) for dz in np.linspace(-0.033, 0.033, 9))), colour))
        low.append(Part(join(*(put(screw(0.0045, 0.002), (at[0] + dx, at[1] + 0.0108, z), (0, 1, 0)) for dx in (0.040, -0.040) for z in (0.352, 0.628))), STEEL))
    # A tube across, from which the lamp hangs
    bow = [block((0.018, 0.018, 0.15), (s * (x + 0.05), 0, 2.24)) for s in (1, -1)] + [block((x + 0.068, 0.018, 0.018), (0, 0, 2.408))]
    high += [Part(join(*bow), STEEL), *placed(cage_lamp(), (0, 0, 2.39))]
    return merged(low), merged(high), solids


def _striped(x0, x1, y0, y1, z, wide=0.10, thick=0.0008) -> Model:
    """A band of yellow and black stripes that lies along x, with its upper side at z."""
    slant, black = y1 - y0, []
    for a in np.arange(x0 - slant, x1, 2 * wide):
        corners = [(a, y0), (a + wide, y0), (a + wide + slant, y1), (a + slant, y1)]
        inside = [(min(max(px, x0), x1), py) for px, py in corners]
        if inside[1][0] - inside[0][0] > 0.004 or inside[2][0] - inside[3][0] > 0.004:
            if inside[1][0] - inside[0][0] > 0.004 and inside[2][0] - inside[3][0] > 0.004:
                black.append(prism(inside, z - thick, z))
    return [Part(block(((x1 - x0) / 2, (y1 - y0) / 2, thick / 2), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.0004 - thick / 2)), HAZARD), Part(join(*black), RUBBER)]


def platform_model(on: Paint) -> Model:
    """An extraction platform, seen from its middle: a frame in the floor, and in it the plate that weighs what stands on it.
    `on` is the colour of the strip of light between them."""
    p, turns, lit = PLATFORM, np.arange(4) * math.pi / 2, decor.darker(on, 0.42)._replace(glow=0.22 * on.glow, rough=0.22, coat=0.8)
    frame = rounded_block((p, p, 0.0024), 0.03, (0, 0, 0.0024))
    band = [part for a in turns for part in placed(_striped(-p + 0.10, p - 0.012, p - 0.088, p - 0.012, 0.0072), yaw=a)]
    strip = [moved(block((p - 0.112, 0.005, 0.0012), (0, p - 0.106, 0.0058)), yaw=a) for a in turns]
    seat = [moved(block((p - 0.092, 0.013, 0.0004), (0, p - 0.105, 0.0051)), yaw=a) for a in turns]
    quarter = (p - 0.120) / 2
    plates = [block((quarter - 0.0015, quarter - 0.0015, 0.0010), (x, y, 0.0056)) for x in (quarter, -quarter) for y in (quarter, -quarter)]
    marks = [moved(block((0.09, 0.006, 0.0005), (0.22 - 0.09, 0.22, 0.0064)), yaw=a) for a in turns] + [moved(block((0.006, 0.084, 0.0005), (0.22, 0.226 - 0.09, 0.0064)), yaw=a) for a in turns]
    places = [(x, y) for x in (0.030, quarter, 2 * quarter - 0.030) for y in (0.030, quarter, 2 * quarter - 0.030) if x != quarter or y != quarter]
    screws = [moved(screw(0.0085, 0.0012), (x, y, 0.0062), yaw=0.7 * i) for i, (x, y) in enumerate((sx * x, sy * y) for sx in (1, -1) for sy in (1, -1) for x, y in places)]
    screws += [moved(moved(screw(0.010, 0.0010), (x, p - 0.050, 0.0069)), yaw=a) for a in turns for x in (-0.60, -0.20, 0.20, 0.60)]
    sockets = [moved(turned([(0.024, 0.0040), (0.046, 0.0040), (0.046, 0.0070), (0.043, 0.0076), (0.027, 0.0076), (0.024, 0.0066)], 40), (x, y, 0)) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    holes = [cylinder(0.0245, 0.0003, (x, y, 0.0066), 24) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    return merged([Part(join(*plates), TREAD), Part(join(frame, *seat, *holes), RUBBER), *band, Part(join(*screws, *sockets), STEEL), Part(join(*strip, *marks), lit)])


PIN = 0.56  # where the pins of a press go into its platform, from the middle
CHROME, MACHINE = real("Metal012", "bfc3c6", rough=0.14), real("blue_metal_plate", "49514f", wide=1.3, lay="upright")


def press_model() -> Model:
    """What comes down on the platform, hanging above it: a thick plate with ribs, the head of the machine, its piston and the
    four rods that guide it. These are so long that they still go through the ceiling when it is down."""
    r, low, top, far = PLATFORM + 0.05, 2.40, 2.92, 5.60
    plate = turned([(0.0, low), (r - 0.014, low), (r, low + 0.014), (r, low + 0.076), (r - 0.010, low + 0.086), (0.0, low + 0.086)], 96)
    rim = turned([(r - 0.004, low + 0.016), (r + 0.0010, low + 0.016), (r + 0.0010, low + 0.074), (r - 0.004, low + 0.074)], 96)
    a = (np.arange(36)[:, None] + np.linspace(0, 0.5, 5)) * math.tau / 36
    edges = [np.stack([(r + 0.0018) * np.cos(a + turn), (r + 0.0018) * np.sin(a + turn), np.full(a.shape, z)], axis=2) for turn, z in ((0.0, low + 0.016), (0.060, low + 0.074))]
    j = np.concatenate([np.array([(k, k + 1, k + 6), (k, k + 6, k + 5)]) for k in range(4)])
    stripes = np.stack(edges, axis=1).reshape(-1, 3), (j + 10 * np.arange(36)[:, None, None]).reshape(-1, 3)
    head = turned([(0.0, low + 0.08), (0.62, low + 0.08), (0.62, low + 0.115), (0.560, low + 0.125), (0.560, top - 0.045), (0.600, top - 0.035), (0.600, top), (0.0, top)], 80)
    ribs = [moved(upright([(0.55, low + 0.08), (r - 0.035, low + 0.08), (r - 0.035, low + 0.105), (0.600, low + 0.36), (0.55, low + 0.36)], 0.007), yaw=t) for t in (np.arange(16) + 0.5) * math.tau / 16]
    corners = [(0.42 * math.cos(t), 0.42 * math.sin(t)) for t in (np.arange(4) + 0.5) * math.pi / 2]
    flanges = [moved(turned([(0.0, top), (wide, top), (wide, top + 0.022), (wide - 0.010, top + 0.028), (0.0, top + 0.028)], 40), (*at, 0)) for wide, at in [(0.21, (0.0, 0.0)), *((0.072, at) for at in corners)]]
    bolts = [put(nut(0.017, 0.014), (0.74 * r * math.cos(t), 0.74 * r * math.sin(t), low + 0.001), (0, 0, -1)) for t in np.arange(12) * math.tau / 12]
    bolts += [moved(nut(0.013, 0.012), (0.175 * math.cos(t), 0.175 * math.sin(t), top + 0.024)) for t in np.arange(10) * math.tau / 10]
    pin = turned([(0.0, low - 0.030), (0.012, low - 0.030), (0.0195, low - 0.018), (0.0195, low - 0.004), (0.040, low - 0.002), (0.040, low + 0.001), (0.0, low + 0.001)], 28)
    pins = [moved(pin, (x, y, 0)) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    rods = [cylinder(wide, (far - top) / 2, (*at, (far + top) / 2), 40) for wide, at in [(0.115, (0.0, 0.0)), *((0.030, at) for at in corners)]]
    hoses = [pipe([(x, 0.30, top - 0.01), (x, 0.30, top + 0.10), (1.4 * x, 0.36, top + 0.30), (1.4 * x, 0.36, far)], 0.014, 0.08, 12) for x in (0.05, -0.05)]
    return [
        Part(plate, real("metal_plate_02", "5b5753", wide=1.7, rough=0.5)), Part(rim, HAZARD), Part(stripes, RUBBER), Part(join(head, *ribs), MACHINE),
        Part(join(*flanges, *bolts, *pins), STEEL), Part(join(*rods), CHROME), Part(join(*hoses), RUBBER),
    ]


def _press_hole() -> Model:
    """Where a press goes through a ceiling: a steel ring around a dark hole."""
    r = PLATFORM + 0.05
    ring_ = turned([(r + 0.012, 2.600), (r + 0.012, 2.578), (r + 0.110, 2.584), (r + 0.110, 2.600)], 96)
    bolts = [put(nut(0.012, 0.009), ((r + 0.062) * math.cos(t), (r + 0.062) * math.sin(t), 2.582), (0, 0, -1)) for t in np.arange(16) * math.tau / 16]
    return [Part(join(ring_, *bolts), STEEL), Part(cylinder(r + 0.013, 0.001, (0, 0, 2.5985), 64), ABYSS)]


def post_model(cap: Paint) -> tuple[Model, Model, list[Box]]:
    """A post for a button, seen from the floor below it with its screen along x: the post, the
    button's cap (seen from the top of the cap) and what of the post is solid."""
    high = 0.78 - 0.026 - BUTTON_DEEP - 0.002  # leaves room below the cap
    box = high - 0.135  # above this it is the yellow box of the button
    body = [rounded_block((0.075, 0.075, box / 2), 0.009, (0, 0, box / 2)), rounded_block((0.13, 0.13, 0.008), 0.010, (0, 0, 0.008))]
    body += [block((0.0014, 0.060, 0.19), (0.0762, 0, 0.27)), *(moved(upright([(0.074, 0.015), (0.118, 0.015), (0.074, 0.074)], 0.003), yaw=a) for a in np.arange(4) * math.pi / 2)]
    head = [rounded_block((0.085, 0.085, 0.066), 0.010, (0, 0, high - 0.066)), rounded_block((0.082, 0.082, 0.002), 0.010, (0, 0, box + 0.001))]
    steel = [cylinder(0.0050, 0.020, (0.0785, 0.0615, z), 14) for z in (0.13, 0.41)]  # hinges
    steel += [put(turned([(0.0, 0.0), (0.011, 0.0), (0.011, 0.003), (0.008, 0.005), (0.0, 0.005)], 24), (0.0776, -0.044, 0.27), (1, 0, 0))]
    steel += [moved(nut(0.010, 0.008), (x, y, 0.016)) for x in (0.108, -0.108) for y in (0.108, -0.108)]
    steel += [moved(screw(0.0055, 0.0022), (x, y, high - 0.0004)) for x in (0.070, -0.070) for y in (0.070, -0.070)]
    steel += [ring(BUTTON_RADIUS + 0.010, 0.006, (0, 0, high + 0.001), 48, 12)]
    slots = [block((0.0004, 0.034, 0.0022), (0.0776, 0, 0.385 + 0.011 * k)) for k in range(6)] + [block((0.0004, 0.0010, 0.004), (0.0826, -0.044, 0.27))]
    steel += [cylinder(0.0045, box / 2, (-0.0790, 0.03, box / 2), 14), *(block((0.0060, 0.0075, 0.005), (-0.0780, 0.03, z)) for z in (0.12, 0.34, 0.56))]  # the pipe for its wires, on its back
    bezel = [block((0.003, 0.060, 0.040), (0.0800, 0, 0.545))]
    lines = [block((0.0002, w / 2, 0.0022), (0.0836, 0.042 - w / 2, 0.565 - 0.011 * k)) for k, w in enumerate((0.055, 0.078, 0.040, 0.066))]
    sign = [moved(prism([(-0.022 * k, -0.013 * k), (0.022 * k, -0.013 * k), (0.0, 0.025 * k)], 0.0, 0.0004 + 0.0003 * i), (0.0774, 0.0, 0.200), 0, math.pi / 2, math.pi / 2) for i, k in enumerate((1.0, 0.80))]
    flash = moved(prism([(-0.001, 0.011), (0.004, 0.011), (0.001, 0.003), (0.005, 0.003), (-0.003, -0.008), (-0.001, 0.0005), (-0.005, 0.0005)], 0.0, 0.0010), (0.0774, 0.0, 0.200), 0, math.pi / 2, math.pi / 2)
    post = [
        Part(join(*body), MACHINE), Part(join(*head, sign[1]), real("used_metal_yellow", wide=0.9)), Part(join(*steel), STEEL), Part(join(*bezel, *slots, sign[0], flash), RUBBER),
        Part(cylinder(BUTTON_RADIUS + 0.008, 0.001, (0, 0, high + 0.001), 40), BLACK),
        Part(block((0.0004, 0.052, 0.032), (0.0831, 0, 0.545)), paint("10201f", rough=0.08, glow=0.35)), Part(join(*lines), paint("a9e6d4", rough=0.3, glow=0.9)),
    ]
    r = BUTTON_RADIUS
    mushroom = turned([(0.0, -0.032), (0.012, -0.032), (0.012, -0.026), (r - 0.004, -0.026), (r, -0.021), (r, -0.010), (r - 0.003, -0.004), (r - 0.010, -0.0006), (0.0, 0.0)], 48)
    return post, [Part(mushroom, decor.darker(cap, 0.42)._replace(glow=0.16 * cap.glow, rough=0.28, coat=0.7))], [Box((0.09, 0.09, high / 2), (0, 0, high / 2))]


BUTTON_SOLID = cylinder(BUTTON_RADIUS, 0.013, (0, 0, -0.013), 20)


def lamps(house: House) -> list[tuple[Cell, Glow]]:
    """The light of every room, and of the furniture that shines."""
    found = []
    for cell, room in house.rooms.items():
        x, y = room.middle
        if room.kind != "truck":
            power, places = LAMP * 0.16**2 * room.style.strength, _lamp_places(house, cell)
            for dx, dy in places:
                if power:
                    found.append((cell, Glow((x + dx, y + dy, 2.35), 0.16, room.style.lamp, power / len(places) / 0.16**2)))
        else:
            tx, ty = house.truck
            found.append((cell, Glow((tx, ty, 2.2), 0.14, room.style.lamp, 0.55 * LAMP)))
        for placed in room.pieces:
            for glow in placed.piece.glows:
                at = tuple(placed.out(glow.at))
                found.append((cell, glow._replace(at=at, strength=2.5 * glow.strength)))
    return found


def solids(house: House) -> list[Box]:
    """Everything that stands still and that things and the robot can run into, but the floor."""
    boxes = walls(house)
    for room in house.rooms.values():
        for placed in room.pieces:
            boxes += placed.boxes()
    for box in truck_parts()[2]:
        boxes.append(Box(box.half, tuple(np.asarray(box.center) + (*house.truck, 0)), box.yaw))
    for button in house.buttons:
        for box in post_model(BLACK)[2]:
            boxes.append(Box(box.half, (button.at[0], button.at[1], box.center[2]), button.yaw))
    return boxes
