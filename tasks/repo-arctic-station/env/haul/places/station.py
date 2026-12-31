"""A research station in the polar night, after the arctic map of R.E.P.O.: few rooms, but very large
ones, full of machines and with hardly a place to hide, bottles of gas that explode, and snow that
comes in through a broken wall. The plan, the furniture, the goods' models and what walks there are our own.
"""

from __future__ import annotations

import math

import numpy as np

from haul.foes import CHEST as ROBOT, Watcher
from haul.furniture import Piece
from haul.house import OPPOSITE, ROOM, SIDES, House, Placed, Room, Style, Valuable, against, complete, connect
from haul.paint import Paint, paint
from haul.perils import LightsOut, Peril
from haul.places import Moment
from haul.places import station_halls as h
from haul.places import station_rooms as r
from haul.places.station_gas import Gas
from haul.places.station_goods import GOODS
from haul.places.station_rooms import BLACK, BLUE, ORANGE, RED, TEAL, WHITE, chunk, hull, piece, rock, spike
from haul.rules import QUOTA
from haul.scene import LAMPS, TORCHES
from haul.shapes import Mesh, Model, Part, Skin, ellipsoid, join, merged, moved, tube
from haul.stuff import real
from haul.turns import turn_z

TITLE = "Arctic Station"
DOCKS = "Dock A", "Dock B"  # its exits, as the signs call them
INTRO = [
    "A golem of ice walks through the machine hall. It comes for what it sees and for what it hears.",
    "The orange gas bottles explode when they are bumped hard.",
]
TELLS = [
    "Signs over the doorways say where they lead. They call the two extraction rooms Dock A and Dock B.",
    "A creature of ice walks a fixed round through the machine hall, the largest room. It stops at some places and looks around.",
    "It sees 9 m far and 65 degrees to each side of where it looks, and within 0.9 m in every direction, but not through anything solid that is higher than your chest.",
    "The cracks in its ice are pale blue while it has noticed nothing, orange when it comes after you, and red when it raises both arms: about 1 second later it strikes. A blow takes 35 health and opens your hand. After each blow it stands still for about 3 seconds.",
    "It is slower than you are alone, but about as fast as you are with the cart. Some seconds after it has lost sight of you it gives up.",
    "It also walks to what it hears: a light bump within 4 m, a medium one within 8 m, a heavy one or the press of a dock within 12 m, something that breaks within 15 m, your wheels within 3 m.",
    "The orange gas bottles are worth money, but a medium or heavy bump makes one hiss, and about 1.5 seconds later it explodes. The blast reaches 2.6 m: it takes up to 60 health, damages goods that are not in the cart, opens your hand, and stuns the creature for about 8 seconds.",
]
ON_MAP = {"golem": (120, 220, 255)}
LIVELY = ("gas bottle",)  # the gas drives it about
MOMENTS = {
    "chases": Moment("It has seen the robot and comes after it", 0.8, 2.5, 1.5),
    "hears": Moment("It has heard something and comes to look", 0.8, 2.5, 1.5, 2),
    "strikes": Moment("Both arms go up: in about a second it strikes", 0.5, 2.2, 1.0),
    "passes": Moment("It walks by and does not notice the robot", 1.5, 3.0, 1.5, 3),
    "behind": Moment("It looks the other way, and the robot slips by behind its back", 1.0, 3.5, 2.0, 2),
    "hisses": Moment("A gas bottle got a bump: it hisses, and in a moment it explodes", 0.4, 1.5, 1.0),
    "explodes": Moment("It explodes and throws about what is near", 0.1, 2.0, 0.8),
    "stunned": Moment("The blast has stunned it for some seconds", 0.2, 2.5, 1.5, 2),
}

# ---------------------------------------------------------------- the plan

CELLS = {
    "truck": [(0, -1)],
    "snow lock": [(0, 0)],
    "quarters": [(-1, 0)],
    "power room": [(1, 0)],
    "server room": [(2, 0)],
    "ice store": [(2, 1)],
    "laboratory": [(2, 2)],
    "garage": [(-2, 1), (-1, 1), (-2, 2), (-1, 2)],
    "radar room": [(-1, 3)],
    "machine hall": [(i, j) for j in (1, 2, 3) for i in (0, 1)],
    "snow field": [(2, 3)],
    "extraction": [(1, -1), (0, 4)],
}
DOORS = {  # which room is on the way to which, and what the signs over the door say on this side and on the other
    ((0, -1), "n"): ("POLAR 8", "YARD"),
    ((0, 0), "n"): ("HALL", "EXIT"),
    ((0, 0), "w"): ("QUARTERS", "LOCK"),
    ((0, 0), "e"): ("POWER", "LOCK"),
    ((1, 0), "s"): ("DOCK A", "POWER"),
    ((1, 0), "e"): ("SERVERS", "POWER"),
    ((2, 0), "n"): ("ICE CORES", "SERVERS"),
    ((2, 1), "n"): ("LAB", "ICE CORES"),
    ((2, 2), "w"): ("HALL", "LAB"),
    ((-1, 0), "n"): ("GARAGE", "QUARTERS"),
    ((-1, 2), "e"): ("HALL", "GARAGE"),
    ((-1, 2), "n"): ("RADAR", "GARAGE"),
    ((-1, 3), "e"): ("HALL", "RADAR"),
    ((0, 3), "n"): ("DOCK B", "HALL"),
}
OPEN = [
    ((-2, 1), "e"), ((-2, 1), "n"), ((-1, 1), "n"), ((-2, 2), "e"),
    ((0, 1), "e"), ((0, 2), "e"), ((0, 3), "e"), ((0, 1), "n"), ((0, 2), "n"), ((1, 1), "n"), ((1, 2), "n"),
    ((1, 3), "e"),
]  # fmt: skip


def _skin(name: str, code: str, **more) -> Paint:
    """What covers a wall or a ceiling, with its ribs and joints upright."""
    return real(name, code, lay="upright", **more)


def _two(name: str, codes: str, **more) -> tuple[Paint, Paint]:
    """The two shades of a floor. Every slab or plate of it is another part of the photograph."""
    a, b = (real(name, code, lay="grain", **more) for code in codes.split())
    return a, b


ROOF, FRAME, BANK = _skin("corrugated_iron_02", "2f363b"), real("worn_metal_grey", "5b6367", wide=1.3), _skin("Travertine009", "93a5af", rough=0.75, wide=2.6)
PACKED = _two("snow_02", "aab5be a6b1ba")


def _style(floor, ground, panel, wall, lamp, strength, ceiling=ROOF) -> Style:
    return Style(floor, ground, panel, wall, lamp, strength, ceiling, FRAME)


STYLES = {
    "truck": _style("concrete", PACKED, BANK, BANK, (0.80, 0.88, 1.0), 1.0, None),
    "snow lock": _style("tiles", _two("DiamondPlate009", "676f73 5c6468", rough=0.42, metal=0.5), _skin("box_profile_metal_sheet", "8c4420"), _skin("corrugated_iron", "aeb8bd", rough=0.5, metal=0.0), (0.82, 0.92, 1.0), 0.75),
    "quarters": _style("planks", (real("oak_veneer_01", "80654a", wide=1.1, rough=0.45, coat=0.15), real("wood_table_worn", "6f543a", wide=0.7, rough=0.45, coat=0.15)), _skin("oak_veneer_01", "684a33", wide=1.1, rough=0.5), _skin("painted_plaster_wall", "9ba28f"), (1.0, 0.76, 0.48), 0.75, _skin("white_planks_clean", "6f6755", rough=0.6)),
    "power room": _style("concrete", _two("concrete_floor_worn_001", "595c5b 525554"), _skin("green_metal_rust", "655d34"), _skin("concrete_wall_008", "646b6b"), (1.0, 0.72, 0.40), 0.60),
    "server room": _style("tiles", _two("linoleum_brown", "353c44 2e353d", rough=0.35), _skin("blue_metal_plate", "26323f"), _skin("box_profile_metal_sheet", "42515e", rough=0.5), (0.40, 0.60, 1.0), 0.50, _skin("corrugated_iron_02", "1c2227")),
    "ice store": _style("tiles", _two("DiamondPlate009", "a3b0b7 96a4ac", rough=0.45, metal=0.35), _skin("corrugated_iron", "93a8b2", rough=0.45, metal=0.0), _skin("corrugated_iron", "bccad0", rough=0.45, metal=0.0), (0.74, 0.90, 1.0), 0.80, _skin("polystyrene", "93a6b0")),
    "laboratory": _style("tiles", _two("linoleum_brown", "9fa8a4 8d9793", rough=0.3), _skin("container_side", "536d6a", rough=0.45), _skin("corrugated_iron", "c4ceca", rough=0.45, metal=0.0), (0.90, 1.0, 0.95), 0.85, real("ceiling_interior", "a3aeab")),
    "garage": _style("concrete", _two("garage_floor", "56554f 4e4d48"), _skin("rusty_painted_metal", "68402d"), _skin("worn_corrugated_iron", "7a807e"), (1.0, 0.84, 0.62), 0.75, _skin("corrugated_iron_02", "35322e")),
    "radar room": _style("tiles", _two("rubber_tiles", "2b3530 252e2a", rough=0.6), _skin("green_metal_rust", "2c3a31"), _skin("CorrugatedSteel005", "44564a", rough=0.55, metal=0.0), (0.50, 1.0, 0.62), 0.32, _skin("corrugated_iron_02", "161c19")),
    "machine hall": _style("concrete", _two("concrete_floor_02", "555c60 4d5458"), *h.HALL, (0.62, 0.80, 1.0), 0.50),
    "snow field": _style("concrete", PACKED, BANK, BANK, (0.62, 0.78, 1.0), 0.0, None),
    "extraction": _style("concrete", _two("garage_floor", "65686a 5c5f61"), _skin("box_profile_metal_sheet", "7c4425"), _skin("worn_corrugated_iron", "757f86"), (1.0, 0.86, 0.66), 1.0, _skin("corrugated_iron_02", "35322e")),
}


class _Plan:
    """The rooms while they are being furnished."""

    def __init__(self):
        self.rooms = {cell: Room(cell, kind, look=STYLES[kind]) for kind, cells in CELLS.items() for cell in cells}
        self.goods: list[Valuable] = []
        for cell, side in DOORS:
            connect(self.rooms, cell, side)
        for cell, side in OPEN:
            connect(self.rooms, cell, side)
            self.rooms[cell].open.add(side)
            self.rooms[self.rooms[cell].doors[side]].open.add(OPPOSITE[side])

    def put(self, thing: Piece, x: float, y: float, degrees: float = 0.0) -> Placed:
        """Somewhere in the house."""
        found = Placed(thing, (x, y), math.radians(degrees))
        self.rooms[round(x / ROOM), round(y / ROOM)].pieces.append(found)
        return found

    def wall(self, cell, side: str, along: float, thing: Piece) -> Placed:
        """At a wall, so far from its middle to the east or to the north."""
        against(self.rooms[cell], thing, side, along)
        return self.rooms[cell].pieces[-1]

    def good(self, name: str, worth: int, at, degrees: float = 0.0) -> None:
        cell = round(at[0] / ROOM), round(at[1] / ROOM)
        x, y, z = (round(float(q), 4) for q in at)
        self.goods.append(Valuable(GOODS[name], worth, (x, y, z), math.radians(degrees), cell))

    def on(self, name: str, worth: int, piece_: Placed, spot: int = 0, degrees: float = 0.0, shift=(0.0, 0.0)) -> None:
        """On a piece of furniture, turned as seen from it."""
        x, y, z = piece_.piece.spots[spot].at
        self.good(name, worth, piece_.out((x + shift[0], y + shift[1], z)), degrees + math.degrees(piece_.yaw))


def house(seed: int = 0) -> House:
    """The same rooms and goods every time. The seed is for what moves, see Golem."""
    plan = _Plan()
    for furnish in (_everywhere, _yard, _lock, _quarters, _power, _servers, _cores, _laboratory, _garage, _radar, _hall, _breach, _exits):
        furnish(plan)
    exits = CELLS["extraction"]
    goal = round(QUOTA * sum(v.worth for v in plan.goods) / len(exits), -2)
    return complete(seed, plan.rooms, plan.goods, exits, goal=int(goal), night=15.0, sky="qwantani_night_puresky")


# ---------------------------------------------------------------- the rooms


def _everywhere(plan: _Plan) -> None:
    """Steel around every door, and a sign over it on both sides."""
    for (cell, side), (here, there) in DOORS.items():
        room, way = plan.rooms[cell], np.array(SIDES[side], dtype=float)
        line = room.middle + ROOM / 2 * way
        light = r.LED_GREEN if "DOCK" in here else r.LAMP_ORANGE
        room.pieces.append(Placed(piece(r.door_frame, light), tuple(line), 0.0 if side in "ns" else math.pi / 2))
        for at, side_, text in ((cell, side, here), (room.doors[side], OPPOSITE[side], there)):
            board = r.GREEN if "DOCK" in text else ORANGE if text in ("HALL", "POLAR 8") else r.GUN
            plan.wall(at, side_, 0.0, piece(r.sign, text, 0.030, board, z=2.415, bar=WHITE if board == ORANGE else ORANGE))


def _yard(plan: _Plan) -> None:
    here = (0, -1)
    plan.put(piece(h.snow_field, 1, "n", True), 0, -6)
    plan.put(piece(h.aurora), 0, -6)
    for x in (-1.86, 1.86):
        plan.wall(here, "n", x, piece(h.cladding, 2.2))
    plan.wall(here, "n", 1.35, piece(r.beacon, z=2.05))
    plan.wall(here, "n", -1.9, piece(r.icicles, 1.9, 2))
    plan.wall(here, "n", 2.0, piece(r.icicles, 1.6, 3))
    plan.wall(here, "w", 0.0, piece(h.ice_wall, 5.7, 0.95, 2.5, 3, 6, True))
    plan.wall(here, "e", 0.0, piece(h.ice_wall, 5.7, 0.95, 2.5, 4, 6, True))
    for x, seed in ((-2.15, 5), (2.15, 6)):
        plan.wall(here, "s", x, piece(h.ice_wall, 1.45, 1.1, 2.4, seed, 2, True))
    for x in (-1.62, 1.62):
        plan.put(piece(h.flag, seed=int(x > 0)), x, -4.35, 20)


def _lock(plan: _Plan) -> None:
    here = (0, 0)
    plan.put(piece(r.strip_light, 1.4), 0, 0)
    plan.wall(here, "w", -1.85, piece(r.coat_rack))
    plan.wall(here, "e", -1.80, piece(r.lockers, 4, TEAL))
    plan.wall(here, "n", 1.85, piece(r.heater))
    plan.wall(here, "n", -1.80, piece(r.skis))
    plan.wall(here, "w", 1.70, piece(r.sign, "FIRE", 0.034, RED, WHITE, 1.30, WHITE))
    plan.wall(here, "e", 1.80, piece(r.warning, 1.55))
    plan.wall(here, "s", -1.62, piece(r.snow, 1.6, 0.85, 0.42, 3))
    plan.wall(here, "s", 1.42, piece(r.snow, 1.3, 0.75, 0.34, 4))
    for side, along, seed in (("e", 1.86, 1), ("w", -1.86, 2), ("w", 1.86, 3), ("e", -1.86, 4)):
        plan.wall(here, side, along, piece(r.pipes, 2.1, seed))
    plan.put(piece(h.blown_in, 0.55, 0.80, 2), 0.15, -2.15)
    plan.put(piece(h.meltwater, 0.40, 0.30, 6), 0.9, -0.9)
    plan.put(piece(h.meltwater, 0.28, 0.36, 7), -0.7, 0.5)
    plan.put(piece(r.on_floor, "grate", 1.5, 0.8), 0, 2.35)
    plan.good("fire extinguisher", 3600, (-2.55, 1.70, 0), -10)


def _quarters(plan: _Plan) -> None:
    here = (-1, 0)
    plan.put(piece(r.cage_lamp), -6, 0)
    plan.put(piece(r.on_floor, "rug", 2.3, 1.6), -7.0, -0.35, 4)
    plan.wall(here, "w", -1.86, piece(r.bunk))
    plan.wall(here, "s", -0.42, piece(r.bunk, BLUE, RED))
    galley = plan.wall(here, "w", 1.72, piece(r.galley))
    table = plan.wall(here, "s", 1.80, piece(r.mess_table))
    shelf = plan.wall(here, "n", 1.75, piece(r.grow_shelf))
    plan.wall(here, "e", 1.58, piece(r.lockers, 3, ORANGE))
    plan.wall(here, "n", -1.85, piece(r.skis))
    plan.wall(here, "e", -1.86, piece(r.pipes, 2.1, 5, (r.STEEL, r.GREY)))
    plan.wall(here, "s", 1.80, piece(r.sign, "HOME 2840 KM", 0.020, r.WOOD, WHITE, 1.72, RED))
    plan.on("coffee cup", 2100, galley, 0, 70)
    plan.on("keycard", 300, table, 0, 25)
    plan.on("satellite phone", 1300, table, 1, 90)
    plan.on("bonsai", 900, shelf, 0, 0)


def _power(plan: _Plan) -> None:
    here = (1, 0)
    plan.put(piece(r.cage_lamp), 6, 0)
    plan.wall(here, "n", -1.62, piece(r.generator, "1"))
    plan.wall(here, "n", 1.52, piece(r.generator, "2"))
    plan.wall(here, "s", -1.85, piece(r.switchgear, 3, 1))
    plan.wall(here, "s", 1.48, piece(r.switchgear, 2, 2))
    desk = plan.wall(here, "e", -1.88, piece(r.gauge_desk))
    plan.wall(here, "w", -1.55, piece(r.cable_drum, ORANGE))
    plan.wall(here, "w", 1.35, piece(r.warning, 1.55))
    plan.wall(here, "e", 1.40, piece(r.warning, 1.55))
    plan.wall(here, "s", 0.60, piece(r.beacon, 2.47, r.LED_GREEN, r.GREEN_LIGHT, 9000))
    plan.wall(here, "w", -1.86, piece(r.pipes, 2.1, 6, (r.YELLOW, r.STEEL, RED)))
    plan.wall(here, "e", 1.86, piece(r.pipes, 2.1, 7, (r.YELLOW, r.STEEL, RED)))
    plan.put(piece(r.duct, 5.8, 3), 6, 1.35)
    plan.put(piece(r.on_floor, "grate", 4.6, 0.7), 5.95, 1.25)
    plan.put(piece(r.on_floor, "oil", 0.34, 0.22, seed=3), 7.4, 0.55)
    plan.put(piece(r.on_floor, "line", 4.4, 0.08), 6, -2.05)
    plan.on("stapler", 500, desk, 0, 35)
    plan.good("gas bottle", 3600, (3.50, 1.30, 0), -90)


def _servers(plan: _Plan) -> None:
    here = (2, 0)
    plan.put(piece(r.strip_light, 1.8, r.LED_BLUE), 12, 0)
    plan.wall(here, "s", -1.62, piece(r.servers, 4, 0))
    plan.wall(here, "s", 1.02, piece(r.servers, 4, 1))
    plan.wall(here, "e", 1.60, piece(r.servers, 3, 2))
    desk = plan.wall(here, "n", -1.85, piece(r.terminal_desk))
    plan.wall(here, "n", 1.30, piece(r.cooler))
    plan.put(piece(h.chair), 9.50, 1.25, 215)
    plan.wall(here, "w", 1.86, piece(r.pipes, 2.1, 8, (BLUE, r.GREY, BLUE)))
    plan.wall(here, "e", -1.70, piece(r.sign, "KEEP COLD", 0.026, BLUE, WHITE, 1.75, WHITE))
    plan.put(piece(r.duct, 5.8, 3), 12, -1.2)
    plan.put(piece(r.on_floor, "grate", 4.8, 0.6), 11.7, -1.55)
    plan.put(piece(r.on_floor, "grate", 0.6, 2.2), 13.35, 1.35)
    plan.on("hard disk", 2100, desk, 0, 10)
    plan.on("laptop", 2200, desk, 1, 90)


def _cores(plan: _Plan) -> None:
    here = (2, 1)
    plan.put(piece(r.strip_light, 1.8), 12, 6)
    for i, y in enumerate((-1.93, 0.0, 1.93)):
        plan.wall(here, "e", y, piece(h.core_shelf, i))
    table = plan.wall(here, "n", -1.86, piece(h.core_table))
    chest = plan.wall(here, "s", -1.70, piece(h.freezer))
    plan.wall(here, "s", 1.55, piece(h.ice_wall, 1.5, 0.6, 0.7, 8, 3))
    plan.wall(here, "w", -1.8, piece(r.icicles, 1.6, 5))
    plan.wall(here, "w", 1.7, piece(r.icicles, 1.8, 6))
    plan.wall(here, "s", -1.8, piece(r.icicles, 1.6, 7))
    plan.wall(here, "w", 0.15, piece(r.sign, "ICE 800000 Y", 0.026, WHITE, BLUE, 1.75, BLUE))
    plan.put(piece(r.duct, 5.8, 2), 10.1, 6, 90)
    plan.put(piece(h.blown_in, 0.62, 0.45, 4, True), 11.2, 4.7)
    plan.put(piece(h.blown_in, 0.40, 0.66, 9, True), 12.7, 7.2)
    plan.good("cryo pod", 24000, (10.75, 5.95, 0), 0)
    plan.on("sample", 2100, table, 1, 20)
    plan.on("six samples", 2100, chest, 0, 8)


def _laboratory(plan: _Plan) -> None:
    here = (2, 2)
    plan.put(piece(r.strip_light, 2.0), 12, 12)
    bench = plan.wall(here, "n", -1.72, piece(h.lab_bench, 0))
    plan.wall(here, "n", 0.18, piece(h.fume_hood))
    plan.put(piece(h.specimen_tank), 14.28, 14.88, 180)
    plan.wall(here, "e", 0.98, piece(h.sample_fridge, 0))
    plan.wall(here, "e", 0.06, piece(h.sample_fridge, 1))
    other = plan.wall(here, "e", -1.62, piece(h.lab_bench, 1))
    plan.wall(here, "w", -1.86, piece(h.thaw_table))
    plan.wall(here, "s", 1.45, piece(r.sign, "NO FOOD", 0.026, r.YELLOW, BLACK, 1.70, BLACK))
    plan.wall(here, "w", 1.86, piece(r.pipes, 2.1, 9, (WHITE, TEAL, WHITE)))
    plan.put(piece(r.duct, 5.8, 3), 12, 10.4)
    plan.put(piece(h.meltwater, 0.34, 0.22, 11), 10.5, 10.9)
    plan.on("sample", 2300, bench, 1, 0)
    plan.on("uranium petri dish", 1300, bench, 3, 0)
    plan.on("uranium petri dish", 1400, other, 1, 0)


def _garage(plan: _Plan) -> None:
    for x, y in ((-12, 6), (-6, 6), (-12, 12), (-6, 12)):
        plan.put(piece(r.cage_lamp), x, y)
        plan.put(piece(r.ribs, r.enamel("4f463e", 0.6)), x, y)
    plan.wall((-2, 2), "w", 0.35, piece(r.control_panel, 4))
    plan.put(piece(h.snowcat), -9.0, 9.0, 35)
    plan.wall((-2, 1), "w", 2.95, piece(h.roller_door, 3.2, "GARAGE"))
    plan.wall((-2, 1), "w", 0.95, piece(r.beacon, 1.95))
    plan.wall((-2, 1), "w", 2.95, piece(r.snow, 2.9, 0.7, 0.22, 12, False))
    plan.put(piece(h.snowmobile), -13.15, 4.15, 18)
    bench = plan.wall((-2, 1), "s", 2.55, piece(h.tool_bench))
    plan.wall((-1, 1), "s", 1.86, piece(h.fuel_tank))
    plan.wall((-1, 1), "e", 1.35, piece(h.parts_shelf, 1))
    plan.wall((-1, 1), "e", -0.65, piece(h.parts_shelf, 2))
    plan.wall((-1, 2), "e", -2.55, piece(h.tyres))
    plan.wall((-1, 2), "n", 1.70, piece(h.gas_cage))
    plan.wall((-2, 2), "n", 1.70, piece(h.hoist))
    plan.wall((-2, 2), "n", -0.10, piece(h.crates, 0))
    plan.wall((-2, 2), "n", -2.05, piece(h.barrels, ("blue", None, "rust", "blue")))
    plan.wall((-1, 2), "n", -1.80, piece(r.lockers, 3, BLUE))
    plan.put(piece(r.on_floor, "frame", 5.0, 5.0), -9, 9)
    plan.put(piece(r.on_floor, "oil", 0.46, 0.30, seed=1), -7.6, 7.4)
    plan.put(piece(r.on_floor, "oil", 0.24, 0.30, seed=8), -10.7, 6.1)
    plan.put(piece(h.meltwater, 0.55, 0.38, 5), -13.6, 9.2)
    plan.put(piece(r.on_floor, "grate", 0.5, 5.0), -13.2, 9.0)
    plan.wall((-1, 1), "s", -1.86, piece(r.pipes, 2.1, 10, (RED, r.STEEL)))
    plan.wall((-2, 2), "w", 1.6, piece(r.pipes, 2.6, 11, (RED, r.STEEL)))
    plan.wall((-1, 2), "e", 1.86, piece(r.pipes, 2.1, 12, (RED, r.STEEL)))
    for y in (5.0, 13.6):
        plan.put(piece(r.duct, 5.8, 3), -9, y)
    plan.on("flamethrower", 4400, bench, 2, 12)
    plan.on("hard disk", 2600, bench, 0, -20)
    plan.good("gas bottle", 4000, (-5.05, 14.35, 0), 180)


def _radar(plan: _Plan) -> None:
    here = (-1, 3)
    plan.put(piece(r.strip_light, 1.0, r.LED_GREEN), -6, 18)
    console = plan.wall(here, "n", -0.35, piece(r.radar_console))
    desk = plan.wall(here, "w", 0.55, piece(r.chart_desk))
    plan.wall(here, "n", -2.35, piece(r.mast))
    plan.put(piece(r.dish), -8.10, 15.10, -20)
    plan.wall(here, "n", 1.60, piece(r.radio_rack, 1))
    plan.wall(here, "n", 2.40, piece(r.radio_rack, 2))
    plan.wall(here, "s", 1.75, piece(h.crates, 2))
    plan.put(piece(h.chair, "4a5744"), -5.10, 19.20, 25)
    plan.wall(here, "e", -1.86, piece(r.pipes, 2.1, 13, (r.STEEL, r.GREEN)))
    plan.wall(here, "s", -1.86, piece(r.pipes, 2.1, 14, (r.STEEL, r.GREEN)))
    plan.put(piece(r.on_floor, "rug", 1.9, 1.3), -6.35, 19.0)
    plan.on("coffee cup", 2500, console, 2, -60)
    plan.on("camera", 2900, console, 0, 100)
    plan.on("laptop", 2700, desk, 0, 90)


def _hall(plan: _Plan) -> None:
    for x in (0, 6):
        for y in (6, 12, 18):
            plan.put(piece(r.strip_light, 1.6), x, y)
            plan.put(piece(r.ribs), x, y)
    # In the middle, between the ways
    plan.put(piece(h.drill_rig), 3.0, 9.0)
    plan.put(piece(h.ice_block), 3.0, 15.0)
    plan.put(piece(h.crane, 11.8), 3.0, 15.0)
    # By the door to the snow lock
    plan.put(piece(h.stacked, 0), -1.86, 5.00)
    plan.put(piece(h.vessels), 2.25, 4.28, 90)
    # In the south-east
    plan.put(piece(h.stacked, 1), 3.90, 4.33)
    plan.put(piece(h.pump_station), 6.08, 4.33)
    plan.put(piece(h.container, "P3"), 7.72, 6.62)
    # Along the walls
    plan.wall((0, 1), "w", 1.60, piece(r.switchgear, 3, 3))
    plan.wall((0, 1), "w", -0.28, piece(r.control_panel, 1))
    plan.wall((1, 1), "s", 1.95, piece(r.control_panel, 2))
    plan.wall((1, 1), "s", -0.55, piece(r.control_panel, 3))
    plan.wall((1, 2), "e", -1.40, piece(r.control_panel, 5))
    plan.wall((0, 3), "w", 1.35, piece(r.control_panel, 6))
    plan.wall((0, 2), "w", -1.75, piece(r.cable_drum, ORANGE))
    plan.put(piece(h.container, "P8", True), -1.77, 16.45, 180)
    stand = plan.put(piece(h.printer_stand), -1.77, 16.36, 180)
    plan.wall((0, 3), "n", -2.05, piece(h.barrels))
    plan.wall((0, 3), "n", 2.30, piece(h.big_fan))
    freight = plan.wall((1, 3), "n", -1.25, piece(h.crates, 1))
    plan.wall((1, 3), "n", 0.35, piece(r.cable_drum, BLUE, 0.46))
    plan.wall((1, 3), "n", 2.10, piece(h.barrels, ("yellow", "red", None, "red")))
    plan.wall((1, 2), "e", 1.92, piece(h.ice_wall, 2.1, 0.95, 1.8, 9, 3))
    plan.put(piece(h.work_lamp), 1.22, 13.05, -55)
    # On the walls and under the ceiling
    plan.wall((0, 1), "w", -1.86, piece(r.pipes, 2.1, 20))
    plan.wall((0, 1), "s", -1.86, piece(r.pipes, 2.1, 21))
    plan.wall((0, 1), "s", 1.86, piece(r.pipes, 2.1, 22))
    plan.wall((1, 1), "s", 0.0, piece(r.pipes, 5.6, 23))
    plan.wall((1, 3), "n", 0.0, piece(r.pipes, 5.6, 24))
    plan.wall((0, 2), "w", -1.86, piece(r.pipes, 2.1, 25))
    plan.wall((0, 1), "w", 1.60, piece(r.sign, "MACHINE HALL", 0.034, ORANGE, WHITE, 2.25, WHITE))
    plan.wall((1, 2), "e", -1.5, piece(r.beacon, 2.35))
    plan.wall((1, 3), "n", 2.45, piece(r.beacon, 2.0))
    plan.wall((0, 1), "s", 1.05, piece(r.beacon, 2.05))
    for x in (0, 6):
        plan.put(piece(r.duct, 5.8, 3), x, 7.02)
    plan.put(piece(r.duct, 5.8, 3), 8.3, 12.0, 90)
    # On the floor
    plan.put(piece(r.on_floor, "frame", 4.1, 3.9), 3, 9)
    plan.put(piece(h.meltwater, 1.95, 1.65, 3), 3, 14.8)
    for y in (6.72, 11.28, 12.72, 17.28):
        plan.put(piece(r.on_floor, "line", 4.6, 0.07), 3, y)
    for x in (0.72, 5.28):
        for y in (9.0, 15.0):
            plan.put(piece(r.on_floor, "line", 4.6, 0.07), x, y, 90)
    plan.put(piece(r.on_floor, "arrow"), 0, 19.6, 90)
    plan.put(piece(r.on_floor, "oil", 0.42, 0.28, seed=12), 5.35, 8.3)
    plan.put(piece(r.on_floor, "oil", 0.26, 0.34, seed=13), -0.3, 9.6)
    plan.put(piece(r.on_floor, "grate", 0.7, 2.2), -1.5, 8.0)
    plan.put(piece(h.blown_in, 1.15, 1.05, 15), 8.0, 18.0)
    plan.put(piece(h.blown_in, 0.42, 0.34, 16), 6.3, 17.2)
    plan.put(piece(h.blown_in, 0.52, 0.40, 17, True), 6.9, 18.9)
    plan.on("3D printer", 7400, stand, 0, 90)
    plan.on("sample", 2900, freight, 0, 0)
    plan.good("gas bottle", 4500, (4.86, 10.20, 0), 0)
    plan.good("gas bottle", 4400, (-1.22, 19.55, 0), 180)


def _breach(plan: _Plan) -> None:
    here = (2, 3)
    plan.put(piece(h.breach), 9.0, 18.0, 90)
    plan.put(piece(h.snow_field, 2, "w"), 12, 18)
    plan.put(piece(h.mast), 14.2, 20.2)
    plan.wall(here, "n", 0.0, piece(h.ice_wall, 5.7, 0.95, 2.5, 13, 6, True))
    plan.wall(here, "e", 0.35, piece(h.ice_wall, 4.9, 1.05, 2.6, 14, 5, True))
    plan.wall(here, "s", 0.55, piece(h.ice_wall, 4.7, 0.85, 2.4, 15, 5, True))
    plan.put(piece(h.derrick), 13.0, 19.25, 200)
    box = plan.put(piece(h.buried), 13.55, 16.05, 40)
    for x, y in ((10.3, 19.2), (11.6, 19.5), (10.2, 16.8)):
        plan.put(piece(h.flag, seed=int(10 * x)), x, y, 200)
    plan.on("ice saw", 4400, box, 0, 15)


def _exits(plan: _Plan) -> None:
    for cell, back, name in (((1, -1), "s", "DOCK A"), ((0, 4), "n", "DOCK B")):
        x, y = plan.rooms[cell].middle
        plan.put(piece(r.strip_light, 1.4, r.LAMP_WARM), x, y)
        plan.put(piece(r.ribs, r.enamel("4f463e", 0.6)), x, y)
        plan.wall(cell, back, 0.0, piece(h.roller_door, 3.0, name))
        plan.wall(cell, "w", 0.35 if back == "s" else 0.20, piece(r.control_panel, 7))
        out = 1 if back == "n" else -1
        for along in (-1.95, 1.95):
            plan.wall(cell, back, along, piece(r.beacon, 2.0))
        plan.wall(cell, "w", 1.75 * out, piece(h.barrels, ("yellow", "grey", "blue", "yellow")) if back == "s" else piece(h.crates, 3))
        plan.wall(cell, "e", 1.75 * out, piece(h.crates, 4) if back == "s" else piece(h.barrels, ("red", "grey", "red", "grey")))
        plan.wall(cell, "w", -1.80 * out, piece(r.warning, 1.55))
        plan.wall(cell, "e", -1.80 * out, piece(r.cable_drum, BLUE, 0.44))
        plan.wall(cell, back, 0.0, piece(r.snow, 2.6, 0.5, 0.20, 17, False))
        plan.put(piece(r.on_floor, "frame", 2.4, 2.4), x, y)


# ---------------------------------------------------------------- what walks there

COOL, HOT, WILD, DIM = paint("52bfe8", glow=1.9), paint("ff560a", glow=1.7), paint("ff1a08", glow=2.6), real("Marble016", "3a4b52", rough=0.3)
HOLLOW, SPLINTERS, BONES = real("rock_surface", "0c1012", rough=0.9), real("Snow006", "a2b2b8", rough=0.4, coat=0.6, wide=0.5), real("Metal038", "6b6a64", rough=0.55, metal=0.3)
SKIN = [real("Travertine009", code, rough=0.26, coat=1.0, lay="own") for code in "7a878c 6b797f 5c6c73 4e5f67 41535b 35474f".split()]  # it is of darker ice than all that lies about
SHARDS = [real(name, code, rough=rough, coat=coat, bump=2.0, lay="own") for name, code, rough, coat in (("Snow006", "93abb5", 0.50, 0.5), ("Snow006", "7f9ba7", 0.38, 0.8), ("Travertine009", "648390", 0.24, 0.9), ("Travertine009", "4a6a77", 0.20, 0.9), ("Travertine009", "365361", 0.17, 0.9))]
SPLIT, DUSTED = real("Snow006", "a6b6bc", rough=0.45, coat=0.5, lay="own"), real("Snow006", "b9c6cc", rough=0.85, lay="own")  # where it has splintered, and where snow lies
CHEST = (-0.02, 0.0, 0.94)


def _limb(a, b, ra: float, rb: float, seed: int) -> Mesh:
    """A piece of ice from one joint to the next."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.cross(way, (0.2, 0.3, 0.93) if abs(way[2]) < 0.8 else (1.0, 0.1, 0.0))
    side /= np.linalg.norm(side)
    up = np.cross(way, side)
    points = [a - 0.5 * ra * way, b + 0.5 * rb * way]
    for middle, radius in ((a, ra), (0.6 * a + 0.4 * b, 1.12 * max(ra, rb)), (b, rb)):
        for t in np.arange(6) * math.tau / 6 + rng.uniform(0, 1):
            points.append(middle + radius * rng.uniform(0.85, 1.12) * (math.cos(t) * side + math.sin(t) * up))
    return hull(points)


def _on(mesh: Mesh, middle, ways, out=0.004) -> np.ndarray:
    """Where lines from the middle of a convex shape come out of it. Each has an angle to the left of x and one up."""
    v, f = mesh
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    off = np.einsum("ij,ij->i", n, v[f[:, 0]] - np.asarray(middle))
    found = []
    for a, up in ways:
        way = np.array([math.cos(up) * math.cos(a), math.cos(up) * math.sin(a), math.sin(up)])
        along = n @ way
        found.append(np.asarray(middle) + way * (np.min(off[along > 1e-6] / along[along > 1e-6]) + out))
    return np.array(found)


def _torso(much=1.0) -> Mesh:
    """Its chest, with broad shoulders and a narrow waist."""
    v = rock((0.25, 0.335, 0.37), (0, 0, 0), 11, 44)[0]
    return hull(much * v * np.column_stack([1 + 0.3 * v[:, 2], 1 + 0.7 * v[:, 2], np.ones(len(v))]) + CHEST)


def _slab(at, out, way, size, rng) -> Mesh:
    """A broken piece of ice that lies on something. It looks along `out`, and its point along `way`. `size`: half its length, width and thickness."""
    out, way = (np.asarray(d, dtype=float) / np.linalg.norm(d) for d in (out, way))
    across = np.cross(out, way)
    across /= np.linalg.norm(across)
    rim = np.array([(1.35, 0.1), (0.45, -0.8), (-0.6, -0.95), (-1.0, -0.2), (-0.75, 0.8), (0.40, 0.85)]) + rng.uniform(-0.28, 0.28, (6, 2))
    points = np.vstack([np.column_stack([rim, rng.uniform(-0.1, 0.7, 6)]), np.column_stack([0.85 * rim[::2], np.full(3, -0.9)]), np.column_stack([rng.uniform(-0.5, 0.5, (2, 2)), (1.0, 0.8)])])
    return hull(np.asarray(at) + (points * size) @ np.array([np.cross(across, out), across, out]))


def _shards(bodies, seed=0, deep=1) -> Model:
    """Broken pieces of ice: smooth and a little hollow between their sharp edges, where they have splintered here and there, with
    snow on what looks up, and paler behind, where their own light does not come. The larger `deep`, the darker."""
    rng, found = np.random.default_rng(seed), []
    for v, f in bodies:
        t, tint = v[f], max(deep + int(rng.integers(3)) - 2 * int(v[:, 0].mean() < -0.08), 0)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(n, axis=1)
        n /= area[:, None]
        pairs, which = np.unique(np.sort(np.stack([f, np.roll(f, -1, axis=1)], axis=2).reshape(-1, 2), axis=1), axis=0, return_inverse=True)
        which, corners, edges = which.reshape(-1, 3), np.zeros((len(v), 3)), np.zeros((len(pairs), 3))
        np.add.at(corners, f.ravel(), np.repeat(n, 3, axis=0)), np.add.at(edges, which.ravel(), np.repeat(n, 3, axis=0))
        sharp = np.clip((1.92 - 0.5 * (edges**2).sum(axis=1)) / 0.40, 0, 1)  # of each edge, from 23 degrees to 60
        split = sharp * rng.random(len(pairs)) > 0.45
        out = np.stack([corners[f], edges[which]], axis=2).reshape(-1, 6, 3)
        out /= np.linalg.norm(out, axis=2, keepdims=True)
        crisp = np.stack([(sharp[which] + sharp[np.roll(which, 1, axis=1)]) / 2, sharp[which]], axis=2).reshape(-1, 6, 1)
        rim = np.stack([t, (t + np.roll(t, -1, axis=1)) / 2], axis=2).reshape(-1, 6, 3)  # its corners and the middles of its edges in turn
        rim = rim + out * (0.0040 * h.humps(rim.reshape(-1, 3), 0.05, seed).reshape(-1, 6) - 0.002)[..., None]
        middle, near = rim.mean(axis=1, keepdims=True), area / np.linalg.norm(t - np.roll(t, -1, axis=1), axis=2).max(axis=1) / 3
        inner = rim + (middle - rim) * np.clip((0.0015 + 0.0075 * rng.random((len(f), 6)) ** 2) / near[:, None], 0.05, 0.5)[..., None] * np.maximum(crisp, 0.03)
        lean, bent = middle - inner, crisp.mean(axis=1, keepdims=True)
        points = np.concatenate([rim, inner, middle - 0.07 * near[:, None, None] * bent * n[:, None]], axis=1)
        normals = np.concatenate([out, crisp * (n[:, None] + 0.14 * lean / np.linalg.norm(lean, axis=2, keepdims=True)) + (1 - crisp) * out, bent * n[:, None] + (1 - bent) * out.mean(axis=1, keepdims=True)], axis=1)
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
        side = np.abs(n).argmax(axis=1)
        place = np.where((side == 0)[:, None, None], points[..., 1:], np.where((side == 1)[:, None, None], points[..., ::2], points[..., :2])) / 0.42 + rng.random(2)
        snowed = np.repeat(n[:, 2] > 0.70 + 0.16 * h.humps(middle[:, 0], 0.20, seed + 1), 18)
        k, first = np.arange(6), 13 * np.arange(len(f))[:, None, None]
        faces = np.concatenate([np.column_stack([k, (k + 1) % 6, 6 + (k + 1) % 6]), np.column_stack([k, 6 + (k + 1) % 6, 6 + k]), np.column_stack([12 + 0 * k, 6 + k, 6 + (k + 1) % 6])])
        pale = np.hstack([np.repeat(split[which], 2, axis=1)] * 2 + [np.zeros((len(f), 6), dtype=bool)]).ravel()
        for some, colour in ((snowed, DUSTED), (~snowed & pale, SPLIT), (~snowed & ~pale, SHARDS[min(tint, len(SHARDS) - 1)])):
            if some.any():
                found.append(Part(Skin(points.reshape(-1, 3), (faces + first).reshape(-1, 3)[some], place.reshape(-1, 2), normals.reshape(-1, 3)), colour))
    return found


def _slabs(a, b, ra: float, rb: float, seed: int, count=8) -> list[Mesh]:
    """Such pieces that have frozen onto a limb. They lie over each other, and their points stand off towards `a`."""
    rng, found = np.random.default_rng(seed), []
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    long = float(np.linalg.norm(b - a))
    way = (b - a) / long
    side = np.cross(way, (0.2, 0.3, 0.93) if abs(way[2]) < 0.8 else (1.0, 0.1, 0.0))
    side /= np.linalg.norm(side)
    for i in range(count):
        t, q, lean, big = 2.4 * i + rng.uniform(-0.4, 0.4), (i + rng.uniform(0.2, 0.8)) / count, rng.uniform(0.05, 0.45), rng.uniform(0.75, 1.0) + 0.5 * rng.random() ** 3
        out, r = math.cos(t) * side + math.sin(t) * np.cross(way, side), ra + (rb - ra) * q
        found.append(_slab(a + (b - a) * q + 0.84 * r * out, out + lean * way, lean * out - way + rng.uniform(-0.3, 0.3) * np.cross(way, out), (big * long * rng.uniform(0.26, 0.40), big * r * rng.uniform(0.45, 0.75), big * r * rng.uniform(0.22, 0.42)), rng))
    return found


def _golem() -> Model:
    """What came out of the block, looking along x: a hunched giant of old ice that has things of the station
    frozen into it."""
    ice, dark, sharp, slabs, rng = [], [], [], [], np.random.default_rng(8)
    for s in (1, -1):
        for a, b, ra, rb, i in (((-0.02, s * 0.15, 0.56), (0.05, s * 0.18, 0.30), 0.120, 0.100, 20 + s), ((0.05, s * 0.18, 0.30), (-0.01, s * 0.18, 0.12), 0.098, 0.110, 23 + s)):
            dark += [_limb(a, b, ra, rb, i)]
            slabs += _slabs(a, b, ra, rb, i, 7)
        dark += [chunk(-0.16, 0.06, s * 0.18 - 0.090, s * 0.18 + 0.090, 0.0, 0.12, 26 + s, 0.40)]
        for i, (y, long, wide) in enumerate(((-0.072, 0.20, 0.040), (-0.004, 0.24, 0.048), (0.068, 0.19, 0.042))):  # its toes
            back, front = np.array([-0.04, s * (0.18 + 0.7 * y)]), np.array([long, s * (0.18 + 1.35 * y)])
            ice += [hull([(*(p + (x, q)), z) for p, half, high in ((back, wide, 0.125), (0.45 * back + 0.55 * front, 1.12 * wide, 0.085), (front, 0.45 * wide, 0.030)) for q, z in ((-half, 0.0), (half, 0.0), (-0.75 * half, high * rng.uniform(0.7, 1.0)), (0.6 * half, high * rng.uniform(0.8, 1.1))) for x in [rng.uniform(-0.02, 0.02)]])]
        slabs += [_slab((x, s * (0.18 + y), 0.10), (0.3 * (x > 0), 1.6 * s * (1 if y > 0 else -1), 1), (1.0, 0.4 * y, 0.25), (0.085, 0.050, 0.030), rng) for x, y in ((-0.03, 0.065), (-0.04, -0.060), (-0.12, 0.02))]
        dark += [rock((0.19, 0.18, 0.17), (-0.04, s * 0.36, 1.22), 30 + s, 18)]
        slabs += _slabs((-0.04, s * 0.30, 1.34), (-0.02, s * 0.47, 1.10), 0.17, 0.15, 33 + s, 11)
        for i, (x, y, up, long) in enumerate(((-0.10, 0.30, 1.34, 0.30), (-0.14, 0.42, 1.28, 0.24), (0.0, 0.40, 1.36, 0.17), (-0.05, 0.47, 1.26, 0.13))):
            sharp += [spike((x, s * y, up - 0.05), (x - 0.13 - 0.02 * i, s * (y + 0.06 + 0.03 * i), up + long), (0.050, 0.044, 0.038, 0.030)[i], 40 + i + s)]
    dark += [rock((0.18, 0.24, 0.16), (0.0, 0, 0.58), 12, 22)]
    for i, (a, long) in enumerate(((1.25, 0.24), (1.75, 0.34), (2.35, 0.26), (3.10, 0.36), (3.85, 0.22), (4.45, 0.31), (5.00, 0.27))):  # shards that hang from its waist
        x, y = math.cos(a), math.sin(a)
        sharp += [spike((0.17 * x, 0.23 * y, 0.70), (0.24 * x, 0.30 * y, 0.68 - long), 0.060, 80 + i)]
    slabs += [_slab((0.17 - 0.8 * y * y, y, z), (1, 1.4 * y, -0.1), (0.12, 0.7 * y, -1), (long, wide, thick), rng) for y, z, long, wide, thick in ((-0.12, 0.57, 0.13, 0.055, 0.034), (0.09, 0.58, 0.15, 0.060, 0.040), (-0.02, 0.53, 0.17, 0.052, 0.046), (0.18, 0.59, 0.11, 0.055, 0.030), (-0.20, 0.59, 0.12, 0.055, 0.034))]
    dark += [chunk(-0.30, 0.02, -0.20, 0.22, 0.98, 1.36, 13, 0.25)]
    slabs += [_slab((x, y, z), (-1, 1.5 * y, 0.35), (-0.2, 0.8 * y, -1), (long, wide, 0.040), rng) for x, y, z, long, wide in ((-0.29, -0.10, 1.27, 0.15, 0.085), (-0.30, 0.10, 1.25, 0.17, 0.090), (-0.30, 0.0, 1.10, 0.19, 0.095), (-0.24, 0.17, 1.08, 0.14, 0.070), (-0.24, -0.17, 1.10, 0.15, 0.075), (-0.22, 0.05, 0.93, 0.16, 0.080))]
    for i, (y, z, long) in enumerate(((0.0, 1.30, 0.46), (0.13, 1.20, 0.34), (-0.12, 1.22, 0.36), (0.05, 1.02, 0.28), (-0.10, 0.96, 0.24), (0.16, 0.92, 0.20))):
        sharp += [spike((-0.17, y, z), (-0.20 - 0.55 * long, 1.5 * y, z + 0.72 * long), 0.055, 50 + i)]
    # Its chest is clear ice in front, and one sees what is in there: something dark, bones perhaps, or a frame of steel
    torso = _torso()
    ways = [(s * (0.92 + 0.40 * i) + rng.uniform(-0.14, 0.14), up + rng.uniform(-0.14, 0.14)) for s in (1, -1) for up in (0.62, 0.12, -0.42) for i in range(5)]
    ways += [(-0.62, -0.62), (0.08, -0.74), (0.66, -0.66), (-0.95, -0.95), (-0.30, -1.02), (0.36, -0.98), (1.00, -0.92), (-0.50, 0.98), (0.12, 1.06), (0.66, 0.92)]
    for p in _on(torso, CHEST, ways, 0.0):
        big = 0.75 + 0.9 * rng.random() ** 2
        slabs += [_slab(p - 0.03 * (p - CHEST), p - CHEST + (0, 0, 0.05), (0.12, 0.8 * (p[1] - CHEST[1]) + rng.uniform(-0.1, 0.1), -0.6), (big * rng.uniform(0.09, 0.12), big * rng.uniform(0.05, 0.08), big * rng.uniform(0.026, 0.042)), rng)]
    v, f = h._melted(torso, 18, 0.34, 20)
    clear = 0.34 * h.humps(v, 0.15, 19) + 4.5 * v[:, 0] - 0.28 - 3.0 * np.clip((np.abs(v[:, 2] - 0.96) - 0.15) / 0.2, 0, 1)
    chest = h._layered((v, f), clear, [*SKIN, None, None], 0.34)
    ribs = [tube([(-0.02 + 0.02 * math.cos(3 * z), 0.0, z), (-0.05, s * 0.12, z + 0.03), (0.05, s * 0.17, z + 0.01), (0.135, s * 0.10, z - 0.03)], (0.016, 0.018, 0.014, 0.007), 8) for z in (0.80, 0.88, 0.96, 1.04, 1.12) for s in (1, -1)]
    ribs += [tube([(-0.05, 0, 0.62), (-0.07, 0, 0.90), (-0.03, 0, 1.25)], 0.026, 9)]
    # The head, low between the shoulders, with a dark hollow for a face
    dark += [_limb((-0.01, 0, 1.38), (0.09, 0, 1.44), 0.120, 0.128, 14)]
    slabs += [_slab((0.215, s * 0.075, 1.505 + 0.012 * s), (0.25, 0.25 * s, 1), (0.9, 0.55 * s, 0.03), (0.135, 0.080, 0.034), rng) for s in (1, -1)] + [_slab((0.045, s * 0.065, 1.545), (-0.35, 0.55 * s, 1), (-1, 0.5 * s, 0.25), (0.105, 0.060, 0.030), rng) for s in (1, -1)]  # its brow
    slabs += [_slab((0.200, s * 0.062, 1.285 - 0.01 * s), (0.45, 0.6 * s, -0.6), (1.0, -0.35 * s, 0.14), (0.120, 0.060, 0.040), rng) for s in (1, -1)]  # its jaw
    slabs += [_slab((0.215, s * 0.128, 1.405), (0.35, s, 0.05), (0.55, -0.1 * s, -1), (0.090, 0.055, 0.028), rng) for s in (1, -1)] + [_slab((0.300, 0.003, 1.445), (1, 0.12, 0.12), (0.18, 0.02, -1), (0.052, 0.019, 0.022), rng)]  # its cheeks and its nose
    for i, (y, long) in enumerate(((-0.10, 0.17), (-0.035, 0.26), (0.05, 0.21), (0.115, 0.14))):  # a crown of splinters
        sharp += [spike((0.12, y, 1.51), (0.12 - 0.75 * long, 1.35 * y, 1.53 + 0.80 * long), 0.036, 92 + i)]
    teeth = [spike((0.262 - 1.6 * y * y + 0.004 * i, y, 1.318), (0.290 - 1.6 * y * y, y + 0.004, 1.318 + long), 0.010, i, 6) for i, (y, long) in enumerate(((-0.092, 0.050), (-0.066, 0.028), (-0.041, 0.040), (0.012, 0.030), (0.036, 0.052), (0.066, 0.024), (0.090, 0.044)))]
    teeth += [spike((0.300 - 1.6 * y * y, y, 1.485), (0.306 - 1.6 * y * y, y - 0.003, 1.485 - long), 0.009, 9 + i, 6) for i, (y, long) in enumerate(((-0.118, 0.080), (-0.085, 0.030), (-0.028, 0.026), (0.034, 0.034), (0.092, 0.040), (0.121, 0.092)))]
    v, f = ellipsoid((0.100, 0.118, 0.088), (0.255, 0, 1.402), 14, 28)
    face = v, f[(v[f][:, :, 0] < 0.262).all(axis=1)][:, ::-1]  # a bowl, into which one looks
    # What froze into it: the pole of a flag, and a cable
    pole = tube([(-0.02, 0.16, 0.62), (-0.10, 0.26, 1.10), (-0.17, 0.33, 1.52), (-0.30, 0.38, 1.80)], 0.011, 12)
    p, q = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 14), indexing="ij")
    cloth = np.array([-0.30, 0.38, 1.79]) + q[..., None] * np.array([0.045, -0.015, -0.125]) + p[..., None] * np.array([-0.13, 0.055, -0.03]) * (1 - 0.35 * q[..., None]) + np.dstack([0.012 * np.sin(7 * p + 3 * q), 0.016 * np.sin(6 * p - 2 * q) * p, -0.045 * p**2 + 0.008 * np.sin(23 * q) * p**6])
    round_it = _on(torso, CHEST, [(a, 0.62 - 0.36 * a) for a in np.linspace(-1.5, 2.2, 28)], 0.030)
    caban = real("caban", "a8481a", rough=0.95)
    return merged([
        *_shards(dark, 14, 2), *_shards(ice, 15, 1), *_shards(slabs, 16, 1), *_shards(sharp, 17, 0),
        *chest, h.glazed(_torso(0.95)), *h.old_ice([rock((0.13, 0.26, 0.30), (-0.055, 0, 0.94), 17, 40)], 21, 0.34, 0.55, -1.0, 10, 0.0, SKIN),
        Part(join(*ribs), BONES), Part(face, HOLLOW), Part(join(*teeth), SPLINTERS), Part(tube(round_it, 0.008, 10), BLACK),
        Part(pole, real("plywood", "7d6740", rough=0.6, wide=0.5)), h._surface(cloth, caban), h._surface(cloth[::-1] + (0.001, 0.0015, 0), caban),
    ])  # fmt: skip


def _cracks(light: Paint) -> Model:
    """Light that comes out of its chest: crooked cracks in the ice, and a glimmer that goes down into it from each."""
    torso, rng, lines = _torso(), np.random.default_rng(5), []
    for ways, thick in (
        ([(0.10, 0.75), (-0.06, 0.50), (0.12, 0.26), (-0.10, 0.02), (0.05, -0.22), (-0.08, -0.50)], 0.0115),
        ([(0.12, 0.26), (0.38, 0.36), (0.55, 0.20), (0.82, 0.30)], 0.0085),
        ([(-0.10, 0.02), (-0.36, 0.14), (-0.52, -0.04), (-0.86, 0.10)], 0.0095),
        ([(0.05, -0.22), (0.34, -0.26), (0.52, -0.44)], 0.0075),
        ([(-0.36, 0.14), (-0.44, 0.40), (-0.62, 0.52)], 0.0065),
        ([(0.38, 0.36), (0.42, 0.58), (0.58, 0.70)], 0.0050),
        ([(-0.06, 0.50), (-0.24, 0.62), (-0.30, 0.80)], 0.0050),
        ([(-0.52, -0.04), (-0.60, -0.26), (-0.78, -0.36)], 0.0050),
    ):
        ways = np.array([np.array(a) + (np.array(b) - a) * t for a, b in zip(ways, ways[1:]) for t in np.arange(8) / 8] + [ways[-1]])
        n = len(ways)
        ways[1:-1] += 0.022 * np.repeat(rng.uniform(-1, 1, (n // 2 + 1, 2)), 2, axis=0)[: n - 2] + 0.008 * rng.uniform(-1, 1, (n - 2, 2))
        p, t = _on(torso, CHEST, ways, 0.006), np.linspace(0, 1, n)
        along, out = np.gradient(p, axis=0), p - CHEST
        side = np.cross(along, out)
        side *= (thick * (1 - 0.85 * t) * (0.75 + 0.35 * rng.random(n)) / np.linalg.norm(side, axis=1))[:, None]
        lines.append(h._surface(np.stack([p - side - 0.02 * out, p, p + side - 0.02 * out], axis=1), light))
        if light.glow:
            lines.append(Part(h.net(np.stack([p, p - (0.30 - 0.2 * t[:, None]) * out], axis=1)), light._replace(glow=0.22 * light.glow, clear=0.72)))
    return lines


def _face(arms: str, light) -> Model:
    """Its two arms and all that shines on it."""
    ice, dark, tips, slabs, glowing = [], [], [], [], []
    inner = light._replace(glow=0.35 * light.glow)  # what is thick shines brighter than a crack of the same paint
    big = {"calm": 0.026, "angry": 0.032, "raised": 0.037}[arms]
    slant = {"calm": 0.16, "angry": 0.42, "raised": 0.50}[arms]
    looks = [moved(rock((0.009, 0.74 * big, 0.30 * big), seed=93, count=18), (0.225, s * 0.055, 1.420), 0, 0, s * slant) for s in (1, -1)]
    glowing += [rock((0.045, 0.062, 0.070), (0.09, 0.0, 0.97), 90, 30)]  # its heart
    for s in (1, -1):
        shoulder = np.array([-0.03, s * 0.42, 1.20])
        elbow, hand, claw = {
            "calm": ((0.02, s * 0.53, 0.86), (0.13, s * 0.50, 0.52), (0.05, 0.0, -0.24)),
            "angry": ((0.12, s * 0.56, 0.98), (0.44, s * 0.38, 1.10), (0.25, -s * 0.05, -0.02)),
            "raised": ((0.02, s * 0.58, 1.52), (0.18, s * 0.40, 1.87), (0.20, -s * 0.06, 0.15)),
        }[arms]
        elbow, hand, claw = np.array(elbow), np.array(hand), np.array(claw)
        dark += [_limb(shoulder, elbow, 0.105, 0.085, 60 + s)]
        ice += [_limb(elbow, hand, 0.090, 0.110, 63 + s)]
        slabs += [*_slabs(shoulder, elbow, 0.105, 0.085, 60 + s, 7), *_slabs(elbow, hand, 0.095, 0.110, 66 + s, 10)]
        across = np.cross(claw, (0, 0, 1.0) if abs(claw[2]) < 0.2 else (1.0, 0, 0))
        across /= np.linalg.norm(across)
        for i, q in enumerate((-1.0, -0.3, 0.4, 1.1)):
            tips += [spike(hand + 0.065 * q * across + 0.03 * claw, hand + 0.11 * q * across + claw * (0.95 + 0.12 * (i % 2)), 0.026, 70 + i, 7)]
        rng = np.random.default_rng(75 + s)
        line = [_on(ice[-1], elbow + (hand - elbow) * t, [(s * math.pi / 2 + rng.uniform(-0.5, 0.5), rng.uniform(-0.3, 0.3))], 0.004)[0] for t in np.linspace(0.04, 0.96, 9)]  # and a crack along each forearm
        glowing += [tube(line, 0.0085 * np.array([0.4, 0.9, 1.1, 0.8, 1.2, 1.0, 0.8, 0.7, 0.2]), 6)]
    return merged([*_shards([*dark, *ice], 18, 2), *_shards(slabs, 19, 1), *_shards(tips, 20, 0), Part(join(*looks, *glowing), inner), *_cracks(light)])


class Golem(Watcher):
    """It goes round the hall again and again, stops at some places and looks around, comes for what it
    sees and goes to what it hears. All of its numbers are our own."""

    mass, radius, high = 80.0, 0.30, 1.75
    strength = 620.0
    walks, runs = 0.45, 0.55
    FORGETS, RESTS = 4.0, 3.5  # seconds. After a blow it has to get its claws out of the floor again
    BEAT = (5.6, 17.6), (0.4, 17.6), (0.4, 12.0), (0.4, 6.4), (5.6, 6.4)
    STOPS = {0: (6.0, 0.0), 2: (4.0, math.pi), 3: (5.0, -math.pi / 2)}  # seconds, and where it looks, by the places of its beat
    COLD_LIGHT, RED_LIGHT = (0.62, 0.86, 1.0), (1.0, 0.22, 0.06)
    NEAR, BEHIND = 3.8, 6.0  # metres; that is worth a word in a film

    def __init__(self, seed: int = 0):
        """The seed says how much of its round it has behind it when a game begins."""
        super().__init__("golem", self.BEAT, math.pi)
        (x, y), look, self._goes_to = self.starts_at(seed)
        self._first = (x, y, 0.004), look
        self._look = look
        self._at = np.array([x, y])
        self._stopped_at: float | None = None
        self._near_s = self._slips_s = 0.0
        self._passed_at = self._slipped_at = -math.inf
        self._ticks = 0

    @classmethod
    def starts_at(cls, seed: int) -> tuple[tuple[float, float], float, int]:
        """Where it stands then, where it looks, and to which place of its beat it goes. Seed 0 is the first place of the
        beat. Each further seed is 0.618 of a round ahead of the one before, so that many seeds are spread evenly."""
        beat = [np.array(p) for p in cls.BEAT]
        ways = [b - a for a, b in zip(beat, beat[1:] + beat[:1])]
        left = seed * (math.sqrt(5) - 1) / 2 % 1.0 * sum(float(np.linalg.norm(way)) for way in ways)
        for number, way in enumerate(ways):
            far = float(np.linalg.norm(way))
            if left < far:
                break
            left -= far
        x, y = beat[number] + way * left / far
        return (float(x), float(y)), math.atan2(way[1], way[0]), (number + 1) % len(beat)

    def begin(self, env):
        super().begin(env)
        self._next = self._goes_to

    def looks(self) -> Model:
        return _golem()

    def faces(self):
        return {"calm": _face("calm", COOL), "angry": _face("angry", HOT), "raised": _face("raised", WILD), "stunned": _face("calm", DIM)}

    def draw(self, world):
        super().draw(world)
        at = self._lamp_at(*self._at, self._look)
        world.add_lamp("golem_cold", at, 0.10, self.COLD_LIGHT, 6000)
        world.add_lamp("golem_red", at, 0.10, self.RED_LIGHT, 7000, shown=False)

    @staticmethod
    def _lamp_at(x, y, yaw):
        """Before its chest."""
        return tuple(turn_z(yaw) @ np.array([0.62, 0.0, 1.05]) + (x, y, 0.0))

    def act(self, env, seconds):
        if self.mood in ("roams", "searches") and self.stunned <= 0:
            noise = self.hears(env)
            if noise is not None:
                self._last_seen = np.array(noise.at[:2], dtype=float)
                if self.mood == "roams":
                    if noise.what != "explodes":  # that has a word of its own
                        env.game.tell("hears", self.name)
                    self.mood = "searches"
                self._turn_to(env, "searches")
        super().act(env, seconds)
        self._at, self._look = self.place(env), self.facing(env)
        self._passes(env, seconds)

    def _passes(self, env, seconds) -> None:
        """Tells it when it goes by close to a robot that keeps still, or one drives by behind its back."""
        fast, far, time = np.linalg.norm(env.world.sim.robot.speeds()[:2]), self.far(env), env.game.time
        quiet = self.mood == "roams" and self._seen_s == 0
        self._near_s = self._near_s + seconds if quiet and far < self.NEAR and fast < 0.05 else 0.0
        if self._near_s > 0.8 and time - self._passed_at > 25:
            self._passed_at = time
            env.game.tell("passes", self.name)
        self._ticks += 1
        if self._ticks % 10 == 0:
            slips = quiet and far < self.BEHIND and fast > 0.3 and env.sight.free((*self._at, self.eye), (*env.robot[:2], ROBOT))
            self._slips_s = self._slips_s + 10 * seconds if slips else 0.0
            if self._slips_s > 1.2 and time - self._slipped_at > 40:
                self._slipped_at = time
                env.game.tell("behind", self.name)

    def walk_to(self, env, goal, speed, look=None):
        stop = self.STOPS.get(self._next) if self.mood == "roams" else None
        if stop is None or np.linalg.norm(np.asarray(goal)[:2] - self.place(env)) >= 0.20:
            self._stopped_at = None
            return super().walk_to(env, goal, speed, look)
        if self._stopped_at is None:
            self._stopped_at = env.game.time
        super().walk_to(env, goal, speed, stop[1])
        return env.game.time - self._stopped_at > stop[0]

    def now(self):
        return {**super().now(), "x": round(float(self._at[0]), 3), "y": round(float(self._at[1]), 3), "look": round(float(self._look), 3)}

    def dress(self, world, now):
        mood = self.MOODS[int(now["mood"])]
        hot = mood in ("chases", "strikes", "rests")
        face = "raised" if mood == "strikes" else "angry" if hot else "stunned" if mood == "stunned" else "calm"
        for other in ("calm", "angry", "raised", "stunned"):
            world.show_part(self.name, other, other == face)
        world.show_lamp("golem_cold", face == "calm")
        world.show_lamp("golem_red", hot)
        world._draw.place(f"{LAMPS}/golem_{'red' if hot else 'cold'}", self._lamp_at(now["x"], now["y"], now["look"]))


class Lights(LightsOut):
    """When the lamps go out, the robot switches on two of its own."""

    def draw(self, world):
        world.torches()
        for path in TORCHES:
            world._draw.show(path, False)
            world._parts[path] = False

    def dress(self, world, now):
        super().dress(world, now)
        for path in TORCHES:
            world._show(path, bool(now["out"]))


class Signals(Peril):
    """The little lamps of the control panels, of which one half and then the other is lit. They mean nothing."""

    name = "signals"
    SECONDS = 0.9

    def __init__(self, house: House):
        self._panels = [placed for room in house.rooms.values() for placed in room.pieces if placed.piece.name == "panel"]
        self._second = False

    def draw(self, world):
        rng = np.random.default_rng(0)
        lit = [[], []]
        for placed in self._panels:
            for x, z in r.PANEL_LEDS:
                colour = (r.LED_GREEN, r.LED_AMBER, r.LED_RED, r.LED_BLUE)[rng.integers(4)]
                lamp = moved(moved(r.PANEL_LENS, (x, r.PANEL_DEEP, z)), (*placed.at, 0.0), placed.yaw)
                which = rng.integers(3)  # some are always lit
                for half in (0, 1) if which == 2 else (which,):
                    lit[half].append(Part(lamp, colour))
        for half in (0, 1):
            world.add(f"signals_{half}", merged(lit[half]), shown=half == 0)

    def begin(self, env):
        self._second = False

    def judge(self, env, seconds):
        self._second = env.game.time % (2 * self.SECONDS) >= self.SECONDS
        return []

    def now(self):
        return {"second": self._second}

    def dress(self, world, now):
        for half in (0, 1):
            world.show_added(f"signals_{half}", bool(now["second"]) == (half == 1))


def perils(house: House) -> list:
    return [Golem(house.seed), Gas(house), Lights(), Signals(house)]
