"""The goods of the arctic station.

Kinds, values, masses and toughness are those that the arctic station of R.E.P.O. holds (see
RULES.md), but for the flamethrower, which weighs 4 kg there and 3 kg here, and the cryo
pod, which weighs 5 kg there and 30 kg here, on wheels. The models are our own.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.spatial import ConvexHull

from haul import hardware as hw
from haul import joinery
from haul.fine import humps, net
from haul.forms import blades, curve
from haul.medium_goods import dome, limb, line, shades, toned, wrapped
from haul.paint import Paint, paint
from haul.places.station_halls import _woodlouse
from haul.places.station_rooms import BLACK, BLUE, GREY, GUN, ICE, LED_AMBER, LED_BLUE, LED_GREEN, LED_RED, ORANGE, RED, RUBBER, SCREEN, SCREEN_BLUE, SNOW, STEEL, TEAL, WHITE, YELLOW, dial, disc, flat, letters, rock, sheet, writing
from haul.rules import DELICATE, GLASS, NORMAL, STRONG, STRONGEST
from haul.shapes import Box, Mesh, Model, Part, Skin, _round_rectangle, block, cylinder, ellipsoid, join, merged, moved, placed, ring, rounded_block, scaled, tube, turned, upright
from haul.small_goods import _filled, as_skin, cast, combed, laid, lumps, many, polar, ribbons, scanned, skin, spun
from haul.stuff import real, scan
from haul.things import GOLD, PAPER, SILVER, WOOD, Hold, Kind, _handle, ball, full, hollow, stack
from haul.wheels import DECK, dolly, trolley

CLEAR = paint("c4eef4", rough=0.03, clear=0.74)
LIQUID, AMBER = paint("39d8c4", rough=0.1, glow=0.7), paint("ffae3a", rough=0.1, glow=0.6)
GLOWING = paint("9be24b", rough=0.12, glow=0.8)
FLAME = paint("49a6ff", glow=7.0)
LEAVES, LEAVES_DARK = paint("5c9a48", rough=0.8), paint("3d7236", rough=0.8)


def plastic(colour: str, rough=0.46, name="Plastic012A", **more) -> Paint:
    """Moulded, with the grain that its mould had."""
    return real(name, colour, rough=rough, **{"wide": 0.16, "lay": "grain", "bump": 0.6, **more})


# What cameras see is made of
SHELL, SOFT, PIT = plastic("1f1f21"), plastic("1b1b1c", 0.88, "Plastic006", wide=0.08), paint("08090a", rough=0.9)
POLISHED, SATIN, CASTING = real("Metal012", "c3c6c8", rough=0.12, wide=0.25, lay="grain"), real("Metal009", "9da0a2", rough=0.33, wide=0.10, lay="grain"), real("Metal038", "84878a", rough=0.46, wide=0.10, lay="grain")
BRASSY, COPPER, PLATED = real("Metal007", "b08a4c", rough=0.28, wide=0.15, lay="grain"), real("Metal035", "b06c48", rough=0.30, wide=0.15, lay="grain"), real("Metal042A", "d0a040", rough=0.22, wide=0.10, lay="grain")
ENAMEL, PALE = real("used_lacquer", "651914", rough=0.33, wide=0.26, lay="grain", coat=0.35, bump=1.2), plastic("b9b8b0", 0.42)
GLASSY, CHINA = paint("eef4f4", rough=0.02, clear=0.92), real("used_lacquer", "bfbbb0", rough=0.14, wide=0.40, coat=0.8, bump=0.5)
LABEL, PRINT, CREAM = real("Paper001", "c6c3b7", rough=0.6, wide=0.2, lay="grain"), paint("222326", rough=0.6), paint("c4c1b4", rough=0.55)


# ---------------------------------------------------------------- tools for what cameras see


def _dense(rows, step: float) -> np.ndarray:
    """Closed outlines with more points along their long sides, the same number in each."""
    p = np.asarray(rows, dtype=float)
    after = np.roll(p, -1, axis=1)
    count = np.ceil(np.linalg.norm(after - p, axis=2).max(axis=0) / step).astype(int)
    return np.concatenate([np.linspace(p[:, i], after[:, i], max(n, 1), endpoint=False, axis=1) for i, n in enumerate(count)], axis=1)


def _on(mesh: Mesh, at, out, up=(0.0, 0.0, 1.0)) -> Mesh:
    """What lies on z = 0 and is read from above, brought to a surface that looks along `out`, with its y along `up`."""
    turn = np.stack([np.cross(up, out), up, out]).astype(float)
    v = np.asarray(mesh[0], dtype=float) @ turn + np.asarray(at, dtype=float)
    return Skin(v, mesh[1], mesh.uv, mesh.normals @ turn) if isinstance(mesh, Skin) else (v, mesh[1])


def _words(text: str, high: float, at=(0.0, 0.0), thick=0.17) -> Mesh:
    """Printed letters that lie on z = 0, with their middle at a place."""
    v, f = letters(text, high / 5, thick=thick)
    return np.column_stack([at[0] - v[:, 0], at[1] + v[:, 2], 0 * v[:, 0]]), f


def _print(x0, x1, y, high, seed=0, full=1.0) -> Mesh:
    """A line of small print that lies on z = 0. It goes from x0 as far as `full` says."""
    v, f = writing(-x1, -x0, y, high, seed, full)
    return np.column_stack([-v[:, 0], v[:, 2], 0 * v[:, 0]]), f


def _field(x0, x1, y0, y1, n=1) -> Mesh:
    """A flat field on z = 0, in so many strips that something round can wear it."""
    x, y = np.meshgrid(np.linspace(x0, x1, n + 1), np.linspace(y0, y1, max(n // 3, 1) + 1))
    return net(np.stack([x, y, 0 * x], axis=2))


def _bars(x0, x1, y0, y1, seed=0) -> Mesh:
    """A bar code."""
    wide = np.random.default_rng(seed).choice((1, 1, 1, 2, 3), 61)
    edge = x0 + (x1 - x0) * np.concatenate([[0], np.cumsum(wide)]) / wide.sum()
    return join(*(_field(a, b, y0, y1) for a, b in zip(edge[::2], edge[1::2])))


def _lines(lines, wide: float) -> Mesh:
    """Drawn lines on z = 0, each through places (x, y)."""
    return join(*(ribbons(np.asarray(p, dtype=float)[None], wide, lambda x, y: 0 * x) for p in lines))


def _case(half, at=(0, 0, 0), corner=0.006, edge=0.0015, slim=0.0, steps=5) -> Mesh:
    """Something moulded: its corners are round, seen from above, and its edges a little. It is `slim`mer above than below."""
    x, y, z = half
    a = np.linspace(0, math.pi / 2, 4)
    levels = [(edge * (1 - math.sin(t)), edge * (1 - math.cos(t)) - z) for t in a] + [(edge * (1 - math.sin(t)), z - edge * (1 - math.cos(t))) for t in a[::-1]]
    rows = []
    for inset, h in levels:
        inset += slim * (h + z) / (2 * z)
        rows.append(np.column_stack([_round_rectangle(x - inset, y - inset, max(corner - inset, 2e-4), steps), np.full(4 * steps + 4, h)]) + at)
    return joinery.loft(rows)


def _along(model: Model, at=(0, 0, 0)) -> Model:
    """What was turned around z, laid along x with its foot there."""
    return placed(model, at, 0, math.pi / 2)


def _sleeve(half: float, at, radius=0.0078, colour=SOFT) -> Part:
    """A ribbed grip of rubber around a bar along x."""
    count = round(2 * half / 0.0036)
    x = np.linspace(-half, half, count + 1)
    points = [(radius - 0.0024, -half - 0.0012), (radius + 0.0008, -half - 0.0012)]
    for a, b in zip(x, x[1:]):
        points += [(radius - 0.0001, a + 0.0004), (radius, (a + b) / 2), (radius - 0.0001, b - 0.0004), (radius - 0.0007, b)]
    return _along([spun([*points, (radius + 0.0008, half + 0.0012), (radius - 0.0024, half + 0.0012)], colour, 24)], at)[0]


def _carrier(long: float, foot: float, top: float, steel: Paint, grip=0.034, thick=0.0050, sleeve=SOFT) -> Model:
    """A bent bar with a grip of rubber where `things._handle` has its plain one."""
    bar = hw.pipe([(-long, 0, foot), (-long, 0, top), (long, 0, top), (long, 0, foot)], thick, 0.012, 18, 7)
    return [Part(bar, steel), _sleeve(grip, (0, 0, top), colour=sleeve)]


def _heads(places, out, radius=0.0022, high=0.0012) -> Mesh:
    """Heads of screws on a surface that looks along `out`."""
    return many(hw.screw(radius, high, 14), np.asarray(places, dtype=float), out)


def _stuck(model: Model, outline, turn: float, high: float) -> Model:
    """A label that lies on z = 0, stuck around something turned."""
    return [Part(wrapped(mesh, outline, turn, high), colour) for mesh, colour in model]


def _raised(*layers, step=0.00012) -> Model:
    """Layers of print over each other: paints, each followed by what is printed in it."""
    return [Part(moved(join(*meshes), (0, 0, step * (i + 1))), colour) for i, (colour, *meshes) in enumerate(layers)]


def hard_disk():
    """Without its lid, so that one sees the mirror inside."""
    body = rounded_block((0.077, 0.0345, 0.013), 0.005, (0, 0, 0.013))
    well = block((0.071, 0.0305, 0.0006), (0, 0, 0.0262))
    arm = moved(upright([(-0.004, -0.006), (0.044, -0.0022), (0.044, 0.0022), (-0.004, 0.006)], 0.0012), (0, 0, 0), 0, 0, math.pi / 2)
    model = [
        Part(join(body, block((0.012, 0.026, 0.005), (-0.076, 0, 0.012))), GUN),
        Part(well, BLACK),
        Part(cylinder(0.0295, 0.0016, (0.034, 0, 0.0285), 36), SILVER),
        Part(join(cylinder(0.0085, 0.0022, (0.034, 0, 0.0312), 20), moved(arm, (-0.044, -0.017, 0.0315), 0.34), cylinder(0.008, 0.004, (-0.044, -0.017, 0.030), 16)), STEEL),
        Part(join(*(block((0.0015, 0.0016, 0.004), (-0.0885, y, 0.012)) for y in np.linspace(-0.020, 0.020, 8))), GOLD),
        Part(join(block((0.014, 0.008, 0.0008), (-0.052, 0.016, 0.0272)), block((0.006, 0.006, 0.0008), (-0.062, -0.004, 0.0272))), TEAL),
        Part(block((0.004, 0.002, 0.0012), (-0.068, 0.027, 0.0270)), LED_GREEN),
    ]
    return model, [Box((0.077, 0.0345, 0.0145), (0, 0, 0.0145))], Hold((0, 0, 0.0155), 0.069, math.pi / 2), _disk_seen()


def _disk_seen() -> Model:
    """A casting with two mirrors in it, over which an arm of stamped metal carries the heads."""
    a = np.linspace(0, math.tau, 481)[:-1]
    way = np.column_stack([np.cos(a), np.sin(a)])

    def around(x, y, sharp):
        return ((np.abs(way[:, 0]) / x) ** sharp + (np.abs(way[:, 1]) / y) ** sharp) ** (-1 / sharp)

    outer, inner = around(0.0770, 0.0345, 26), around(0.0742, 0.0316, 18)
    for corner in ((0.0712, 0.0288), (-0.0712, 0.0288), (-0.0712, -0.0288), (0.0712, -0.0288), (0.0, 0.0325), (0.0, -0.0325)):  # where the lid is screwed on
        near, off = way @ corner, way @ (-corner[1], corner[0])
        inner = np.where((np.abs(off) < 0.0040) & (near > 0), np.minimum(inner, near - np.sqrt(np.maximum(0.0040**2 - off**2, 0))), inner)
    top = 0.0268
    rows = [polar(r, a, z) for r, z in ((outer - 0.0012, 0.0032), (outer, 0.0044), (outer, 0.0100), (outer - 0.0008, 0.0106), (outer - 0.0008, 0.0116), (outer, 0.0122), (outer, top - 0.0008), (outer - 0.0008, top), (inner + 0.0005, top), (inner, top - 0.0005), (inner, 0.0070), (inner * 0, 0.0070))]
    model = [skin(np.array(rows), CASTING)]
    gasket = np.array([polar(inner + q, a, top + z) for q, z in ((0.0016, 0.0), (0.0015, 0.0005), (0.0008, 0.0005), (0.0007, 0.0))])
    model.append(Part(net(gasket, True), SOFT))
    # A step around the mirrors, milled into the casting
    some = np.abs((a + math.pi) % math.tau - math.pi) < 1.15
    order = np.argsort((a[some] + math.pi) % math.tau)
    rim = (way * inner[:, None])[some][order]
    arc = np.linspace(-1.95, 1.95, 90)[::-1]
    bay = np.column_stack([0.034 + 0.0312 * np.cos(arc), 0.0312 * np.sin(arc)])
    flat_ = np.vstack([rim, bay])
    model.append(Part((np.column_stack([flat_, np.full(len(flat_), 0.0205)]), _filled(flat_)), SATIN))
    model.append(Part(net(np.array([np.column_stack([bay[::-1], np.full(90, z)]) for z in (0.0205, 0.0070)])), SATIN))
    mirror = paint("a9adb0", rough=0.03, metal=1.0)
    for z in (0.0232, 0.0178):
        model.append(Part(moved(spun([(0.0080, z - 0.0006), (0.0294, z - 0.0006), (0.0297, z), (0.0294, z + 0.0006), (0.0080, z + 0.0006)], mirror, 120).mesh, (0.034, 0, 0)), mirror._replace(lay="own")))
    hub = spun(line([(0.0104, 0.0236), (0.0104, 0.0252), (0.0097, 0.0260), (0.0048, 0.0260), (0.0044, 0.0254), (0.0044, 0.0238), (0.0, 0.0238)], 0.002, 0.0003), SATIN, 64)
    model += placed([hub, Part(_heads(polar(0.0073, np.arange(6) * math.tau / 6 + 0.2, 0.0259), (0, 0, 1.0), 0.0013, 0.0007), POLISHED)], (0.034, 0, 0))
    # The arm turns about its pivot. A coil between two magnets moves it
    pivot, turn = np.array([-0.0370, -0.0105]), 0.375
    arm = np.array([(-0.006, -0.0072), (0.004, -0.0078), (0.038, -0.0026), (0.047, -0.0020), (0.047, 0.0020), (0.038, 0.0026), (0.004, 0.0078), (-0.006, 0.0072)])
    hole = np.array([(0.012, -0.0026), (0.027, -0.0012), (0.027, 0.0012), (0.012, 0.0026)])
    for z in (0.0247, 0.0207):
        model.append(Part(moved(joinery.loft([np.column_stack([arm, np.full(8, h)]) for h in (z - 0.0005, z + 0.0005)]), (*pivot, 0), turn), SATIN))
        model.append(Part(moved(join(block((0.0085, 0.0014, 0.00012), (0.054, 0, z - 0.0002)), block((0.0021, 0.0008, 0.0003), (0.0610, 0, z - 0.0006))), (*pivot, 0), turn), POLISHED))
    model.append(Part(moved(joinery.loft([np.column_stack([hole, np.full(4, h)]) for h in (0.0252, 0.02525)]), (*pivot, 0), turn), PIT))
    model.append(Part(moved(spun(line([(0.0078, 0.0070), (0.0078, 0.0258), (0.0071, 0.0265), (0.0040, 0.0265), (0.0038, 0.0256), (0.0, 0.0256)], 0.003, 0.0003), SATIN, 48).mesh, (*pivot, 0)), SATIN._replace(lay="own")))
    model.append(Part(_heads([(*pivot, 0.0255)], (0, 0, 1.0), 0.0032, 0.0010), POLISHED))
    c = np.linspace(2.42, 4.25, 30)
    for z0, z1, r0, r1, colour in ((0.0070, 0.0120, 0.0105, 0.0290, SATIN), (0.0190, 0.0215, 0.0105, 0.0290, SATIN), (0.0150, 0.0175, 0.0120, 0.0275, COPPER)):
        p = np.vstack([polar(r1, c if colour is SATIN else c[4:-4], 0.0)[:, :2], polar(r0, (c if colour is SATIN else c[4:-4])[::-1], 0.0)[:, :2]]) + pivot
        p = np.column_stack([np.clip(p[:, 0], -0.0705, None), np.clip(p[:, 1], -0.0280, 0.0280)])
        f = _filled(p)
        model += [Part((np.column_stack([p, np.full(len(p), z1)]), f), colour), Part(net(np.array([np.column_stack([p, np.full(len(p), z)]) for z in (z0, z1)]), True), colour)]
    model.append(Part(_heads([(-0.0625, 0.0010, 0.0214), (-0.0560, -0.0255, 0.0214)], (0, 0, 1.0), 0.0022, 0.0009), POLISHED))
    # A ribbon of copper in yellow film from the arm to its plug
    s = np.linspace(0, 1, 40)
    path = curve([(-0.0310, -0.0040), (-0.0290, 0.0045), (-0.0330, 0.0125), (-0.0430, 0.0150), (-0.0520, 0.0165)], 40)
    model.append(Part(hw.sheet(np.stack([np.column_stack([path, np.full(40, z) + 0.0008 * np.sin(3 * s)]) for z in (0.0135, 0.0215)]), 0.0002), paint("a5601c", rough=0.22, metal=0.2)))
    model += [Part(_case((0.0085, 0.0070, 0.0040), (-0.0590, 0.0190, 0.0120), 0.001, 0.0004), SHELL), Part(_heads([(-0.0640, 0.0190, 0.0159), (-0.0540, 0.0190, 0.0159)], (0, 0, 1.0), 0.0019, 0.0009), POLISHED)]
    model.append(Part(_case((0.0055, 0.0042, 0.0050), (0.0655, 0.0235, 0.0235 - 0.0050), 0.0012, 0.0004), PALE))
    corners = [(sx * 0.0712, sy * 0.0288, top + 0.0001) for sx in (1, -1) for sy in (1, -1)] + [(0.0, s * 0.0325, top + 0.0001) for s in (1, -1)]
    model.append(Part(many(cylinder(0.0014, 0.0001, sides=16), corners), PIT))
    # Below: a green board with its plugs. On the sides: threads, and a label
    board = real("Plastic018A", "1f4a35", rough=0.35, wide=0.1, lay="grain")
    model += [Part(_case((0.0745, 0.0325, 0.0008), (0, 0, 0.0022), 0.001, 0.0002), board), Part(join(*(block((0.004, 0.003, 0.0007), (x, y, 0.0007)) for x, y in ((0.03, 0.01), (-0.02, -0.012), (0.045, -0.015), (-0.045, 0.012)))), SHELL)]
    model.append(Part(many(cylinder(0.0017, 0.0001, sides=16), [(x, s * 0.03455, 0.0075) for x in (-0.055, 0.0, 0.055) for s in (1, -1)], [(0, s, 0) for _ in range(3) for s in (1, -1)]), PIT))
    plug = [block((0.0070, 0.0245, 0.0008), (-0.0800, 0, z)) for z in (0.0040, 0.0142)] + [block((0.0070, 0.0008, 0.0056), (-0.0800, y, 0.0091)) for y in (-0.0245, 0.0085, 0.0110, 0.0245)] + [block((0.0008, 0.0245, 0.0056), (-0.0738, 0, 0.0091))]
    model.append(Part(join(*plug), SHELL))
    pins = [(-0.0792, y, z) for y in np.arange(-0.0222, 0.0070, 0.00218) for z in (0.0076, 0.0106)]
    model.append(Part(many(block((0.0048, 0.0003, 0.0003)), pins), PLATED))
    model.append(Part(many(_along([Part(cylinder(0.0010, 0.0050, sides=10), PLATED)])[0].mesh, [(-0.0790, y, 0.0091) for y in (0.0135, 0.0163, 0.0191, 0.0219)]), PLATED))
    tag = _raised((LABEL, _field(-0.040, 0.040, -0.0062, 0.0062)), (PRINT, _words("KAPPA 9 GB", 0.0032, (-0.0180, 0.0020)), *(_print(-0.0375, 0.004, y, 0.0011, 3, q) for y, q in ((-0.0012, 0.9), (-0.0030, 0.7), (-0.0048, 0.8))), _bars(0.0085, 0.0375, -0.0040, 0.0045, 4)))
    return model + [Part(_on(mesh, (0, s * 0.0345, 0.0190), (0, s, 0)), colour) for s in (1, -1) for mesh, colour in tag]


def laptop():
    """Made for the cold: with thick corners. It is held by the upper edge of its screen."""
    shell, soft = paint("4a5560", rough=0.45), ORANGE
    x0, lean = -0.018, -0.10  # the hinge, and how far the screen leans back
    base = rounded_block((0.092, 0.132, 0.010), 0.006, (x0 + 0.092, 0, 0.012))
    keys = [block((0.0065, 0.0085, 0.0014), (x0 + 0.030 + 0.0175 * i, -0.105 + 0.0191 * j, 0.0232)) for i in range(5) for j in range(12)]
    pad = block((0.022, 0.030, 0.0008), (x0 + 0.146, 0, 0.0226))

    def up(mesh):
        return moved(mesh, (x0, 0, 0.020), 0, lean)

    screen = up(rounded_block((0.0070, 0.132, 0.090), 0.004, (0, 0, 0.092)))
    face = up(block((0.0008, 0.120, 0.078), (0.0072, 0, 0.094)))
    rng = np.random.default_rng(1)
    lines = [up(block((0.0006, w, 0.0022), (0.0084, 0.108 - w - 0.012 * (i % 3), 0.160 - 0.0125 * i))) for i, w in enumerate(rng.uniform(0.02, 0.085, 10))]
    plot = up(moved(tube([(0.0088, 0.02 - 0.012 * i, z) for i, z in enumerate((0.030, 0.045, 0.038, 0.066, 0.058, 0.082, 0.070, 0.100, 0.092))], 0.0012, 4)))
    corners = [ellipsoid((0.013, 0.013, 0.013), (x0 + 0.092 + sx * 0.082, sy * 0.122, 0.0135), 6, 10) for sx in (1, -1) for sy in (1, -1)]
    corners += [up(ellipsoid((0.011, 0.012, 0.012), (0, sy * 0.122, 0.172), 6, 10)) for sy in (1, -1)]
    model = [
        Part(join(base, screen), shell), Part(join(*keys, pad), BLACK), Part(face, paint("0b2436", rough=0.05, glow=0.7)), Part(join(*lines), SCREEN_BLUE), Part(plot, LED_AMBER),
        Part(join(*corners), soft), Part(block((0.002, 0.003, 0.001), (x0 + 0.176, 0.10, 0.0225)), LED_GREEN),
    ]
    top = up((np.array([[0.0, 0.0, 0.166]]), np.zeros((0, 3))))[0][0]
    # The screen counts for more than the keys, as its battery is in there.
    plate = up(block((0.0078, 0.130, 0.080), (0, 0, 0.100)))
    return model, [Box((0.090, 0.130, 0.0065), (x0 + 0.092, 0, 0.0085)), plate], Hold((float(top[0]), 0, float(top[2])), 0.0150, 0.0), _laptop_seen()


def _laptop_seen() -> Model:
    """A case of magnesium with rubber at its corners. It is still busy with a hole in the ice."""
    x0, lean = -0.018, -0.10
    metal, rubber = real("used_lacquer", "3b4043", rough=0.50, wide=0.30, lay="grain", bump=1.2), plastic("33302d", 0.85, "Plastic018A", wide=0.08, bump=1.5)
    top = lambda mesh, x, y, z=0.0217: _on(mesh, (x0 + x, y, z), (0, 0, 1.0), (-1.0, 0, 0))  # noqa: E731  as whoever types sees it: to the right and away from him
    model = [Part(_case((0.0920, 0.1320, 0.0046), (x0 + 0.092, 0, 0.0070), 0.010, 0.0022), metal), Part(_case((0.0920, 0.1320, 0.0046), (x0 + 0.092, 0, 0.0170), 0.010, 0.0014), metal), Part(_case((0.0910, 0.1310, 0.0050), (x0 + 0.092, 0, 0.0120), 0.010, 0.0004), PIT)]
    model.append(Part(join(*(_case((0.0070, 0.0240, 0.0013), (x0 + x, y, 0.0013), 0.003, 0.0005) for x in (0.020, 0.165) for y in (0.095, -0.095))), SOFT))
    # Keys, each with a gap around it and its letter on it
    model.append(Part(top(_case((0.1165, 0.0435, 0.0003), (0, 0, 0), 0.003, 0.0002), 0.0612, 0), PIT))
    caps, legends, unit = [], [], 0.2300 / 15
    for x, deep, signs, wides in ((0.0240, 0.0095, "", (1,) * 15), (0.0375, 0.0142, " 1234567890-  ", (*(1,) * 13, 2)), (0.0525, 0.0142, " QWERTYUIOP   ", (1.5, *(1,) * 12, 1.5)), (0.0675, 0.0142, " ASDFGHJKL   ", (1.75, *(1,) * 11, 2.25)), (0.0825, 0.0142, " ZXCVBNM    ", (2.25, *(1,) * 10, 2.75)), (0.0975, 0.0142, "", (1.5, 1.25, 1.25, 6.5, 1.25, 1.0, 1.0, 1.25))):
        y = -0.1150
        for i, wide in enumerate(wides):
            half = (wide * unit - 0.0018) / 2
            ring_ = [np.column_stack([_round_rectangle(half - q, deep / 2 - q, max(0.0014 - q, 0.0006), 2), np.full(12, z)]) for q, z in ((0.0, 0.0), (0.0002, 0.0012), (0.0009, 0.0019), (0.0016, 0.0018))]
            caps.append(top(joinery.loft(ring_), x, y + half + 0.0009))
            if signs[i : i + 1].strip():
                legends.append(top(_words(signs[i], 0.0034, (-0.0020, 0.0014), 0.16), x, y + half + 0.0009, 0.0237))
            y += wide * unit
    model += [Part(join(*caps), plastic("202124", 0.55, wide=0.05)), Part(join(*legends), paint("a9aaa5", rough=0.6))]
    pad = plastic("191a1c", 0.35, "Plastic018A")
    model += [Part(top(_case((0.0290, 0.0190, 0.0003), (0, 0, 0), 0.003, 0.0002), 0.1325, 0), pad), *(Part(top(_case((0.0138, 0.0045, 0.0008), (0, 0, 0), 0.0015, 0.0004), 0.1590, s * 0.0148), pad) for s in (1, -1))]
    model.append(Part(top(_case((0.0300, 0.0276, 0.0002), (0, 0, 0), 0.003, 0.0001), 0.1395, 0, 0.0216), PIT))
    for y, words, seed in ((-0.0850, "ARKTIKA 8", 4), (0.0880, "ICE CORE", 6)):
        tag = _raised((LABEL, _case((0.0230, 0.0130, 0.00005), (0, 0, 0), 0.002, 0.00004)), (PRINT, _words(words, 0.0054, (0, 0.0062)), _bars(-0.0190, 0.0190, -0.0098, -0.0030, seed), _print(-0.0190, 0.0190, 0.0005, 0.0014, seed, 0.9)))
        model += [Part(top(moved(mesh, (0, 0, 0), 0.03 * (seed - 5)), 0.1450, y, 0.0216), colour) for mesh, colour in tag]
    model += [Part(top(moved(dome(0.0010, 0.0005, 10)), 0.1130, 0.1000 + 0.0060 * i), paint(("2c5a35", "2c5a35", "5a3a1c")[i], rough=0.2, glow=(0.5, 0.0, 0.3)[i])) for i in range(3)]
    # What is plugged in there, below flaps of rubber, and where it breathes
    model.append(Part(join(*(_on(_case((w, 0.0034, 0.0006), (0, 0, 0), 0.0015, 0.0004), (x0 + x, 0.1321, 0.0165), (0, 1.0, 0)) for x, w in ((0.045, 0.011), (0.075, 0.014), (0.108, 0.009)))), SOFT))
    model.append(Part(join(*(block((0.0010, 0.0003, 0.0040), (x0 + 0.040 + 0.0042 * i, -0.1320, 0.0168)) for i in range(14))), PIT))
    model.append(Part(join(*(_on(_case((0.0110, 0.0085, 0.0009), (0, 0, 0), 0.002, 0.0005), (x0 + 0.1838, y, 0.0120), (1.0, 0, 0)) for y in (-0.045, 0.045))), SHELL))
    corners = [_case((0.0125, 0.0125, 0.0101), (x0 + 0.092 + sx * 0.0808, sy * 0.1208, 0.0124), 0.0095, 0.0030) for sx in (1, -1) for sy in (1, -1)]
    model.append(Part(join(*corners), rubber))
    model += [Part(join(*(moved(cylinder(0.0064, 0.0230, sides=28), (x0 - 0.0010, s * 0.0800, 0.0215), 0, 0, math.pi / 2) for s in (1, -1))), SHELL), Part(join(*(moved(cylinder(0.0048, 0.0236, sides=28), (x0 - 0.0010, s * 0.0800, 0.0215), 0, 0, math.pi / 2) for s in (1, -1))), SATIN)]
    # Its lid
    face = lambda mesh, y=0.0, z=0.092, x=0.0: _on(mesh, (x, y, z), (1.0, 0, 0))  # noqa: E731
    back = lambda mesh, y=0.0, z=0.092, x=0.0: _on(mesh, (x, y, z), (-1.0, 0, 0))  # noqa: E731
    lid = [Part(face(_case((0.1320, 0.0900, 0.0033), (0, 0, 0), 0.0080, 0.0016), x=-0.0037), metal), Part(face(_case((0.1320, 0.0900, 0.0031), (0, 0, 0), 0.0080, 0.0014), x=0.0033), metal), Part(face(_case((0.1312, 0.0892, 0.0030), (0, 0, 0), 0.0080, 0.0004)), PIT)]
    rim = np.array([np.column_stack([_round_rectangle(0.1130 - q, 0.0750 - q, max(0.0050 - q, 0.0012), 5), np.full(24, h)]) for q, h in ((-0.0008, 0.0062), (0.0, 0.0072), (0.0010, 0.0076), (0.0050, 0.0074), (0.0068, 0.0060))])
    lid.append(Part(face(net(rim, True)), SHELL))
    screen = [(paint("0a1822", rough=0.45, glow=0.10), _field(-0.1070, 0.1070, -0.0690, 0.0690)), (paint("1c4256", rough=0.12, glow=0.18), _field(-0.1070, 0.1070, 0.0600, 0.0690), _field(-0.1030, -0.0420, -0.0640, 0.0560), _field(-0.0380, 0.1030, -0.0640, -0.0520))]
    screen += [(paint("06101a", rough=0.12, glow=0.05), _field(-0.1022, -0.0428, -0.0632, 0.0552)), (paint("22506a", rough=0.12, glow=0.20), _lines([*([(-0.0300, z), (0.1000, z)] for z in np.linspace(-0.040, 0.050, 7)), *([(y, -0.040), (y, 0.050)] for y in np.linspace(-0.0300, 0.1000, 9))], 0.0003))]
    rng = np.random.default_rng(2)
    y = np.linspace(-0.030, 0.100, 90)
    walk = lambda seed, a, b: np.column_stack([y, np.clip(np.linspace(a, b, 90) + 0.010 * np.interp(np.arange(90), np.arange(0, 90, 6), np.random.default_rng(seed).normal(0, 0.55, 15)) + 0.0009 * np.random.default_rng(seed + 9).normal(0, 1, 90), -0.039, 0.049)])  # noqa: E731
    screen += [(paint("8fc4dc", rough=0.12, glow=0.34), _words("CORE 7  DEPTH 1840 M", 0.0044, (-0.0560, 0.0645), 0.15), *(_print(-0.1005, -0.0445, 0.0490 - 0.0056 * i, 0.0029, 40 + i, rng.uniform(0.45, 1.0)) for i in range(20)), _print(-0.0350, 0.0980, -0.0600, 0.0034, 77, 0.8), _lines([[(-0.0300, 0.050), (-0.0300, -0.040), (0.1000, -0.040)]], 0.0006), _lines([walk(3, -0.030, 0.020)], 0.0009))]
    screen += [(paint("d8953a", rough=0.12, glow=0.34), _lines([walk(5, 0.030, -0.012)], 0.0009), _words("-41", 0.0085, (0.0850, 0.0400), 0.15)), (paint("3f9a68", rough=0.12, glow=0.30), _lines([walk(8, -0.010, -0.022)], 0.0009), _field(0.0940, 0.1030, 0.0625, 0.0665))]
    lid += [Part(face(mesh, x=0.0066), colour) for mesh, colour in _raised(*screen)]
    lid.append(Part(face(_words("KAPPA", 0.0036), z=0.0128, x=0.0077), paint("8b8d8e", rough=0.4)))
    lid += [Part(back(_case((0.0920, 0.0560, 0.0007), (0, 0, 0), 0.006, 0.0006), x=-0.0070), metal), Part(back(moved(_words("ARKTIKA", 0.0130, thick=0.15), (0, 0, 0.0009)), z=0.112, x=-0.0070), SATIN), Part(join(*(back(_case((0.0800, 0.0016, 0.0005), (0, 0, 0), 0.0014, 0.0004), z=0.0560 + 0.0085 * i, x=-0.0078) for i in range(3))), metal)]
    lid.append(Part(join(*(face(_case((0.0120, 0.0120, 0.0082), (0, 0, 0), 0.0090, 0.0028), sy * 0.1212, 0.092 + sz * 0.0792) for sy in (1, -1) for sz in (1, -1))), rubber))
    lid.append(Part(_heads([(-0.0070, sy * 0.1050, 0.092 + sz * 0.0640) for sy in (1, -1) for sz in (1, -1)], (-1.0, 0, 0), 0.0019, 0.0007), SATIN))
    return model + placed(lid, (x0, 0, 0.020), 0, lean)


def sample():
    """Something from below the ice, in a glass between two lids."""
    lids = [(0.030, 0.0), (0.033, 0.003), (0.033, 0.018), (0.030, 0.021)]
    thing = join(
        ellipsoid((0.010, 0.012, 0.026), (0, 0, 0.066), 8, 12),
        *(tube([(0.004 * math.cos(a), 0.004 * math.sin(a), 0.058), (0.016 * math.cos(a), 0.016 * math.sin(a), 0.048), (0.013 * math.cos(a + 0.5), 0.013 * math.sin(a + 0.5), 0.034)], 0.0022, 5) for a in np.arange(6) * math.tau / 6),
        *(ball(0.0035, (0.0085, s * 0.006, 0.080), 8) for s in (1, -1)),
    )
    model = [
        Part(join(full(lids, False, 32), moved(full(lids, False, 32), (0, 0, 0.114))), STEEL),
        Part(join(*(moved(cylinder(0.0022, 0.048, sides=6), (0.0305 * math.cos(a), 0.0305 * math.sin(a), 0.067)) for a in np.arange(3) * math.tau / 3)), GUN),
        Part(thing, paint("1c5a55", rough=0.3)),
        Part(cylinder(0.024, 0.0015, (0, 0, 0.0225), 24), LIQUID),
        Part(cylinder(0.024, 0.0015, (0, 0, 0.1125), 24), LIQUID),
        Part(turned([(0.0262, 0.021), (0.0278, 0.021), (0.0278, 0.114), (0.0262, 0.114)], 32), CLEAR),
        Part(moved(block((0.0008, 0.013, 0.010)), (0.0332, 0, 0.1245)), ORANGE),
    ]
    return model, [cylinder(0.033, 0.0675, (0, 0, 0.0675), 18)], Hold((0, 0, 0.122), 0.0655), _sample_seen()


def _beast(long: float) -> Model:
    """Something with many legs from below the ice, its head at +x."""
    tones = {"43392f": "b5a38a", "352d25": "8c7863", "4a3e33": "a38f77"}
    return [Part(mesh, real("brown_leather", tones[c], rough=0.38, coat=0.4, wide=0.035) if (c := next((k for k in tones if paint(k)[:3] == colour[:3]), None)) else colour) for mesh, colour in _woodlouse(long)]


def _sample_seen() -> Model:
    """A glass between two knurled lids of steel, which three rods hold together, and what was caught at 1840 metres."""
    knurl = lambda z0, z1: lambda a, r, z: -0.0005 * np.abs(np.sin(36 * a)) * ((z > z0) & (z < z1) & (r > 0.0318))  # noqa: E731
    foot = line([(0.0, 0.0008), (0.0280, 0.0008), (0.0290, 0.0), (0.0312, 0.0), (0.0328, 0.0014), (0.0328, 0.0040), (0.0316, 0.0048), (0.0316, 0.0056), (0.0328, 0.0062), (0.0328, 0.0168), (0.0322, 0.0182), (0.0295, 0.0186), (0.0295, 0.0208), (0.0, 0.0208)], 0.012, 0.0004)
    head = line([(0.0, 0.1142), (0.0295, 0.1142), (0.0295, 0.1164), (0.0322, 0.1168), (0.0328, 0.1180), (0.0328, 0.1288), (0.0316, 0.1296), (0.0316, 0.1304), (0.0328, 0.1312), (0.0328, 0.1330), (0.0316, 0.1346), (0.0200, 0.1348), (0.0190, 0.1338), (0.0, 0.1338)], 0.012, 0.0004)
    steel = SATIN._replace(wide=0.06)
    model = [spun(foot, steel, 144, knurl(0.0066, 0.0164)), spun(head, steel, 144, knurl(0.1184, 0.1284))]
    model += [Part(ring(0.0284, 0.0011, (0, 0, z), 72, 10), SOFT) for z in (0.0212, 0.1138)]
    at = [(0.0301 * math.cos(b), 0.0301 * math.sin(b)) for b in np.arange(3) * math.tau / 3 + 0.5]
    model += [Part(join(*(cylinder(0.0017, 0.0490, (x, y, 0.0675), 14) for x, y in at)), POLISHED), Part(join(*(moved(hw.nut(0.0034, 0.0022), (x, y, 0.1345)) for x, y in at)), SATIN)]
    # A cap in the middle of the upper lid, to let the pressure out
    model += [spun(line([(0.0085, 0.1336), (0.0085, 0.1352), (0.0078, 0.1360), (0.0060, 0.1362), (0.0, 0.1362)], 0.002, 0.0004), BRASSY, 48, lambda a, r, z: -0.0004 * (np.cos(20 * a) > 0) * (r > 0.0080))]
    high = 0.1050
    shell = lambda low, top: [(0.0258, low), (0.0276, low), (0.0276, top), (0.0258, top), (0.0258, low)]  # noqa: E731
    model += [spun(shell(high, 0.1142), GLASSY, 96), spun(shell(0.0210, high), paint("b4d2c6", rough=0.02, clear=0.88), 96)]
    # A ring of light under the lid. What is behind glass gets none from outside, and of the water only the edge of its surface is there
    model += [spun(line([(0.0180, 0.1142), (0.0180, 0.1118), (0.0190, 0.1108), (0.0240, 0.1108), (0.0250, 0.1118), (0.0250, 0.1142)], 0.003, 0.0003)[::-1], SATIN, 64), Part(ring(0.0215, 0.0012, (0, 0, 0.1106), 64, 10), paint("dcf2ea", rough=0.2, glow=8.0))]
    model.append(spun([(0.0225, high - 0.0003), (0.0257, high - 0.0003), (0.0257, high + 0.0014), (0.0247, high + 0.0002), (0.0225, high - 0.0003)], paint("b4d2c6", rough=0.02, clear=0.88), 80))
    r, a = np.linspace(0.0250, 0.0, 12)[:, None], np.arange(48) * math.tau / 48
    silt = polar(r, a, 0.0265 + 0.0016 * humps(polar(r, a, 0 * r).reshape(-1, 3), 0.014, 4).reshape(12, 48) - 0.0010 * (r > 0.0245))
    model.append(skin(np.concatenate([polar(np.array([[0.0255]]), a, 0.0212), silt]), real("coral_gravel", "5a5242", rough=0.95, wide=0.06)))
    model += placed(placed(_beast(0.0640), (0, 0, 0), 0, -math.pi / 2), (0.0040, 0.0, 0.0635), math.pi + 0.35)
    rng = np.random.default_rng(3)
    bubbles = polar(0.0250 * np.ones(34), rng.uniform(0, math.tau, 34), rng.uniform(0.030, high, 34) ** 1.0)
    model.append(Part(many(ball(1.0, sides=10), bubbles, size=rng.uniform(0.0002, 0.0007, 34)), GLASSY))
    # What it is, and since when
    tag = _raised((LABEL, _field(-0.0210, 0.0210, -0.0095, 0.0095, 24)), (paint("8a4a24", rough=0.6), _field(-0.0210, 0.0210, 0.0070, 0.0095, 24)), (PRINT, _words("NO 7", 0.0055, (-0.0130, 0.0012), 0.14), _words("-1840 M", 0.0040, (0.0085, 0.0014), 0.13), _lines([[(-0.0190, -0.0030), (0.0190, -0.0030)], [(-0.0190, -0.0078), (0.0190, -0.0078)]], 0.0002), _print(-0.0180, 0.0180, -0.0068, 0.0026, 8, 0.8)))
    return model + _stuck(tag, [(0.0277, 0.0200), (0.0277, 0.1150)], 0.0, 0.0345)


def six_samples():
    """Six of them in a carrier."""
    tray = rounded_block((0.092, 0.060, 0.012), 0.008, (0, 0, 0.012))
    deck = rounded_block((0.090, 0.058, 0.003), 0.006, (0, 0, 0.066))
    bar, bars = _handle(0.052, 0.020, 0.182)
    glasses, inside, caps = [], [[], []], []
    for i, x in enumerate((-0.058, 0.0, 0.058)):
        for j, y in enumerate((-0.030, 0.030)):
            glasses.append(turned([(0.0195, 0.022), (0.0210, 0.022), (0.0210, 0.118), (0.0195, 0.118)], 20))
            glasses[-1] = moved(glasses[-1], (x, y, 0))
            inside[(i + j) % 2].append(cylinder(0.0175, 0.034 + 0.004 * ((i + 2 * j) % 3), (x, y, 0.026 + 0.034 + 0.004 * ((i + 2 * j) % 3)), 16))
            caps.append(cylinder(0.0225, 0.008, (x, y, 0.124), 18, 0.020))
    model = [
        Part(join(tray, deck), WHITE), Part(join(bar, *(block((0.004, 0.058, 0.026), (s * 0.090, 0, 0.040)) for s in (1, -1))), ORANGE),
        Part(join(*inside[0]), LIQUID), Part(join(*inside[1]), AMBER), Part(join(*caps), GUN), Part(join(*glasses), CLEAR),
    ]
    return model, [Box((0.092, 0.060, 0.034), (0, 0, 0.034)), Box((0.080, 0.052, 0.032), (0, 0, 0.100)), *bars], Hold((0, 0, 0.182), 0.016, math.pi / 2), _six_seen()


def _six_seen() -> Model:
    """A rack of white plastic with six tubes in it, no two of which hold the same."""
    rng, white = np.random.default_rng(4), plastic("b4b3aa", 0.5, "Plastic010", wide=0.2)
    model = [Part(_case((0.0920, 0.0600, 0.0095), (0, 0, 0.0125), 0.0090, 0.0022, -0.0008), white), Part(_case((0.0905, 0.0585, 0.0034), (0, 0, 0.0655), 0.0080, 0.0014), white)]
    model.append(Part(join(*(_case((0.0110, 0.0060, 0.0016), (sx * 0.070, sy * 0.045, 0.0016), 0.003, 0.0006) for sx in (1, -1) for sy in (1, -1))), SOFT))
    model.append(Part(join(*(_case((0.0045, 0.0060, 0.0215), (sx * 0.0840, sy * 0.0490, 0.0425), 0.0030, 0.0008) for sx in (1, -1) for sy in (1, -1))), white))
    wide = np.array([[p + (0, 0, h) for p in np.column_stack([_round_rectangle(0.0905 - q, 0.0585 - q, 0.0080 - q, 5), np.zeros(24)])] for q, h in ((0.0002, 0.0225), (0.0006, 0.0232), (0.0030, 0.0232), (0.0036, 0.0222), (0.0040, 0.0190))])
    model.append(Part(net(wide, True), white))
    cap = line([(0.0196, 0.1080), (0.0226, 0.1080), (0.0228, 0.1088), (0.0226, 0.1290), (0.0214, 0.1312), (0.0190, 0.1320), (0.0172, 0.1320), (0.0166, 0.1312), (0.0, 0.1312)], 0.004, 0.0005)
    foot = np.array([(0.0, 0.0215), (0.0060, 0.0220), (0.0130, 0.0245), (0.0182, 0.0300), (0.0206, 0.0380), (0.0210, 0.0440)])
    glasses, caps = [], {}
    for i, x in enumerate((-0.058, 0.0, 0.058)):
        for j, y in enumerate((-0.030, 0.030)):
            n = 3 * j + i
            at, turn = (x, y, 0), rng.uniform(-0.25, 0.25)
            high, colour = (0.0960, 0.0890, 0.1010, 0.0930, 0.0780, 0.0985)[n], ("4f665e", "664e25", "8f9b98", "525736", "435d65", "56362a")[n]
            # What is in a glass seems to reach its outer wall, and shines as glass does. The glass itself begins above it
            glasses += placed([spun([(0.0196, high + 0.0012), (0.0210, high + 0.0012), (0.0210, 0.1165), (0.0196, 0.1165), (0.0196, high + 0.0012)], GLASSY, 56)], at)
            deep = (0.0480, 0.0560, 0.0360, 0.0620, 0.0430, 0.0540)[n]  # what has settled, in layers
            bed = line([*foot, (0.0210, deep), (0.0, deep + 0.0012)], 0.0016, 0.0003)
            mud = spun(bed, real("coral_gravel", "6a5c48", rough=0.95, wide=0.05), 44)
            p = mud.mesh[0]
            layer = (p[:, 2] - 0.0236) / 0.0110 + 0.35 * humps(p * (1, 1, 0.2), 0.012, n + 20, 2)
            model += placed(toned(mud, np.clip(layer / 4, 0, 1), [real("coral_gravel", c, rough=0.9, wide=0.05, bump=0.3, coat=0.9) for c in np.roll(["4b4335", "7d6a4c", "3a3f3b", "8a7a5e", "5a4632", "6d6f63"], n)]), at)
            water = spun(line([(0.0, deep), (0.0210, deep), (0.0210, high + 0.0012), (0.0190, high + 0.0010), (0.0184, high + 0.0002), (0.0, high)], 0.0040, 0.0003), paint(colour, rough=0.03), 44)
            p = water.mesh[0]
            dark, light = (np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)]) for c in (("24382f", "3b2a12", "5c6664", "2e3218", "1f343b", "33201a")[n], colour))
            model += placed(toned(water, np.clip((p[:, 2] - deep) / 0.030 + 0.25 * humps(p, 0.014, n + 3), 0, 1), [paint("%02x%02x%02x" % tuple(np.round(dark + (light - dark) * q).astype(int)), rough=0.05, coat=0.8) for q in np.linspace(0, 1, 5)]), at)
            shade = ("23405c", "23405c", "80431f", "80431f", "23405c", "2a2b2d")[n]
            caps.setdefault(shade, []).extend(placed([spun(cap, plastic(shade, 0.5, "Plastic018A"), 80, lambda a, r, z: -0.0009 * (np.cos(40 * a) > 0.1) * ((r > 0.0220) & (z > 0.1105) & (z < 0.1285)))], at, turn))
            top = _raised((LABEL, moved(cylinder(0.0105, 0.00004, sides=40))), (PRINT, _words("123456"[n], 0.0100, thick=0.16)))
            model += [Part(_on(mesh, (x, y, 0.1312), (0, 0, 1.0), (-1.0, 0, 0)), colour_) for mesh, colour_ in top]
            tag = _raised((LABEL, _field(-0.0150, 0.0150, -0.0110, 0.0110, 20)), (PRINT, _words(("S-1", "S-2", "S-3", "S-4", "S-5", "S-6")[n], 0.0058, (-0.0050, 0.0048), 0.15), _print(-0.0130, 0.0130, -0.0010, 0.0020, n, 0.9), _print(-0.0130, 0.0130, -0.0042, 0.0020, n + 9, 0.6), _bars(-0.0125, 0.0050, -0.0095, -0.0060, n)))
            model += placed(_stuck(tag, [(0.0211, 0.0440), (0.0211, 0.1165)], 0.0, 0.0905), at, turn + (0.25 if j else -0.25))
            model.append(Part(moved(ring(0.0216, 0.0007, sides=48, around=8), (x, y, 0.0690)), PIT))
    model += glasses + [part for some in caps.values() for part in some]
    # Its handle goes through both decks
    model += _carrier(0.0290 + 0.0230, 0.0200, 0.182, SATIN, 0.0330)
    model.append(Part(join(*(moved(hw.nut(0.0085, 0.0040), (s * 0.052, 0, 0.0688)) for s in (1, -1))), SATIN))
    front = _raised((LABEL, _field(-0.0300, 0.0300, -0.0062, 0.0062)), (PRINT, _words("CORE 7  1840 M", 0.0050)))
    return model + [Part(_on(mesh, (s * 0.0926, 0, 0.0125), (s, 0, 0)), colour) for s in (1, -1) for mesh, colour in front]


def printer():
    """It has got as far as the ears of a small bear."""
    base = rounded_block((0.125, 0.125, 0.026), 0.010, (0, 0, 0.026))
    posts = [block((0.008, 0.008, 0.110), (sx * 0.110, sy * 0.110, 0.158)) for sx in (1, -1) for sy in (1, -1)]
    frame = [block((0.118, 0.008, 0.009), (0, s * 0.110, 0.262)) for s in (1, -1)] + [block((0.008, 0.118, 0.009), (s * 0.110, 0, 0.262)) for s in (1, -1)]
    beam = [block((0.110, 0.005, 0.005), (0, y, 0.206)) for y in (-0.014, 0.014)]
    head = [rounded_block((0.022, 0.026, 0.020), 0.004, (0.012, 0, 0.206)), moved(cylinder(0.002, 0.010, sides=10, top_radius=0.009), (0.012, 0, 0.177))]
    bed = block((0.080, 0.080, 0.003), (0, 0, 0.060))
    bear = [ellipsoid((0.026, 0.030, 0.028), (0, 0, 0.088), 10, 16), ellipsoid((0.021, 0.024, 0.021), (0.004, 0, 0.128), 10, 16)]
    bear += [ellipsoid((0.013, 0.010, 0.010), (0.018, s * 0.018, 0.070), 6, 10) for s in (1, -1)] + [ellipsoid((0.008, 0.007, 0.012), (0.018, s * 0.026, 0.096), 6, 10) for s in (1, -1)]
    bear += [ellipsoid((0.007, 0.009, 0.007), (0, s * 0.018, 0.146), 6, 10) for s in (1, -1)]
    reel = [moved(ring(0.040, 0.013, sides=22, around=8), (0, 0.128, 0.200), 0, 0, math.pi / 2)]
    bar, bars = _handle(0.050, 0.264, 0.306)
    bars[0] = Box((0.050, 0.008, 0.008), (0, 0, 0.306))
    cross = block((0.110, 0.010, 0.006), (0, 0, 0.264))
    model = [
        Part(join(base, *posts, *frame, cross), GUN), Part(join(*beam), SILVER), Part(join(*head, bar), ORANGE), Part(bed, STEEL), Part(join(*bear, *reel), TEAL),
        Part(moved(block((0.0008, 0.034, 0.013)), (0.1255, 0.030, 0.028)), SCREEN), Part(moved(cylinder(0.011, 0.004, sides=16), (0.126, -0.060, 0.028), 0, math.pi / 2), GREY),
        Part(tube([(0.012, 0, 0.226), (0.020, 0.06, 0.262), (0.004, 0.128, 0.240)], 0.0022, 5), TEAL),
    ]
    solids = [Box((0.125, 0.125, 0.026), (0, 0, 0.026)), *(Box((0.009, 0.009, 0.110), (sx * 0.110, sy * 0.110, 0.158)) for sx in (1, -1) for sy in (1, -1))]
    solids += [Box((0.118, 0.118, 0.009), (0, 0, 0.262)), Box((0.028, 0.032, 0.046), (0.002, 0, 0.104)), *bars]
    return model, solids, Hold((0, 0, 0.306), 0.016, math.pi / 2), _printer_seen()


def _layered(mesh: Skin, colour: str) -> Model:
    """Something printed of plastic: one thread lies on the other."""
    paint_ = real("CorrugatedSteel005", colour, rough=0.42, metal=0.0, wide=0.026, bump=0.8, lay="own")
    v, f = mesh
    way = np.abs(mesh.normals[f].sum(axis=1)).argmax(axis=1)
    found = []
    for k in range(3):
        used, faces = np.unique(f[way == k], return_inverse=True)
        if len(used):
            p = v[used]
            uv = np.column_stack([p[:, 2] if k < 2 else p[:, 0] + p[:, 1], p[:, 1 - k] if k < 2 else p[:, 0] - p[:, 1]]) / 0.026
            found.append(Skin(p, faces.reshape(-1, 3), uv, mesh.normals[used]))
    return [Part(join(*found), paint_)]


def _printer_seen() -> Model:
    """Black profiles, polished rods, a hot nozzle, and half of a small bear. It thinks that it needs another hour."""
    black, orange, dark = real("Metal038", "484c50", rough=0.42, wide=0.12, lay="grain", metal=0.6), plastic("8a451c", 0.5, "Plastic018A"), real("Plastic010", "3b3f43", rough=0.6, wide=0.2, lay="grain")
    model = [Part(_case((0.1245, 0.1245, 0.0222), (0, 0, 0.0288), 0.0080, 0.0020), dark), Part(_case((0.1225, 0.1225, 0.0010), (0, 0, 0.0505), 0.0070, 0.0004), PIT), Part(_case((0.1195, 0.1195, 0.0008), (0, 0, 0.0514), 0.0060, 0.0004), dark)]
    model.append(Part(join(*(cylinder(0.0120, 0.0033, (sx * 0.100, sy * 0.100, 0.0033), 28, 0.0135) for sx in (1, -1) for sy in (1, -1))), SOFT))
    outline = hw.slotted(0.0080, (0.0,), 0.0045, 0.0036, 0.0008)

    def profile(start, end) -> Mesh:
        a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
        long = float(np.linalg.norm(b - a))
        return hw.put(joinery.loft([np.column_stack([outline, np.full(len(outline), z)]) for z in (0.0, long)]), a, b - a)

    bars = [profile((sx * 0.110, sy * 0.110, 0.0500), (sx * 0.110, sy * 0.110, 0.2700)) for sx in (1, -1) for sy in (1, -1)]
    bars += [profile((-0.102, y, 0.2620), (0.102, y, 0.2620)) for y in (-0.110, 0.0, 0.110)] + [profile((x, -0.102, 0.2620), (x, 0.102, 0.2620)) for x in (-0.110, 0.110)]
    model.append(Part(join(*bars), black))
    model.append(Part(join(*(_case((0.0095, 0.0095, 0.0018), (sx * 0.110, sy * 0.110, 0.2715), 0.002, 0.0008) for sx in (1, -1) for sy in (1, -1))), SHELL))
    angles = [hw.sheet([[(sx * (0.0945 + 0.0), sy * y, z) for y in (0.0995, 0.1015)] for z in (0.2540, 0.2700)], 0.002) for sx in (1, -1) for sy in (1, -1)]
    model += [Part(join(*angles), SATIN), Part(_heads([(sx * x, sy * 0.1181, z) for sx in (1, -1) for x, z in ((0.0880, 0.2620), (0.1100, 0.0640), (0.1100, 0.2620)) for sy in (1, -1)], [(0, sy, 0) for _ in range(6) for sy in (1, -1)], 0.0030, 0.0016), SATIN)]
    model.append(Part(_heads([(sx * 0.1181, sy * y, z) for sx in (1, -1) for y, z in ((0.0880, 0.2620), (0.1100, 0.0640)) for sy in (1, -1)], [(sx, 0, 0) for sx in (1, -1) for _ in range(4)], 0.0030, 0.0016), SATIN))
    # What moves: rods on both sides, a bridge of two more, a belt, and a motor in one corner
    rod = lambda a, b, r: hw.put(cylinder(r, float(np.linalg.norm(np.subtract(b, a))) / 2, (0, 0, float(np.linalg.norm(np.subtract(b, a))) / 2), 20), a, np.subtract(b, a))  # noqa: E731
    model.append(Part(join(*(rod((-0.100, y, 0.206), (0.100, y, 0.206), 0.0040) for y in (-0.014, 0.014)), *(rod((x, -0.104, 0.206), (x, 0.104, 0.206), 0.0040) for x in (-0.110, 0.110))), POLISHED))
    model.append(Part(join(*(_case((0.0105, 0.0240, 0.0120), (x, 0, 0.206), 0.0030, 0.0014) for x in (-0.1080, 0.1080)), *(_case((0.0115, 0.0115, 0.0100), (sx * 0.110, sy * 0.110, 0.206), 0.0025, 0.0012) for sx in (1, -1) for sy in (1, -1))), orange))
    model.append(Part(join(*(block((0.0980, 0.0030, 0.0006), (0, 0, z)) for z in (0.2135, 0.2010)), many(block((0.0006, 0.0030, 0.0005)), [(x, 0, 0.2127) for x in np.arange(-0.096, 0.097, 0.0024)])), SOFT))
    motor = [Part(_case((0.0165, 0.0165, 0.0110), (0, 0, 0), 0.0035, 0.0006), black), Part(join(_case((0.0165, 0.0165, 0.0028), (0, 0, 0.0136), 0.0035, 0.0008), _case((0.0165, 0.0165, 0.0028), (0, 0, -0.0136), 0.0035, 0.0008)), CASTING), Part(_heads([(sx * 0.0125, sy * 0.0125, 0.0163) for sx in (1, -1) for sy in (1, -1)], (0, 0, 1.0), 0.0020, 0.0010), SATIN)]
    model += placed(motor, (-0.0850, -0.0850, 0.2400)) + placed(motor, (0.0850, -0.0850, 0.2400))
    # The head: a fan before cooling fins, a block that is hot, and a nozzle of brass
    model.append(Part(_case((0.0165, 0.0230, 0.0175), (0.0090, 0, 0.2060), 0.0035, 0.0016), orange))
    a = np.linspace(0, math.tau, 41)[:-1] + math.pi / 40
    square = np.column_stack([np.cos(a), np.sin(a)])
    square = square / np.abs(square).max(axis=1, keepdims=True)
    loops = [np.column_stack([q, np.full(40, z)]) for q, z in ((square * 0.0152, 0.0), (square * 0.0152, 0.0085), (square * 0.0146, 0.0092), (np.column_stack([np.cos(a), np.sin(a)]) * 0.0142, 0.0092), (np.column_stack([np.cos(a), np.sin(a)]) * 0.0138, 0.0086), (np.column_stack([np.cos(a), np.sin(a)]) * 0.0138, 0.0004))]
    fan = [Part(net(np.array(loops), True), SHELL), Part(cylinder(0.0137, 0.0002, (0, 0, 0.0006), 32), PIT), Part(cylinder(0.0058, 0.0035, (0, 0, 0.0048), 28), SHELL), Part(cylinder(0.0046, 0.0001, (0, 0, 0.0085), 28), SATIN)]
    blade = lambda b: net(np.array([[(r * math.cos(b + q), r * math.sin(b + q), 0.0022 + 0.0052 * t) for r in (0.0050, 0.0090, 0.0131)] for t, q in ((0.0, 0.62), (0.5, 0.28), (1.0, 0.0))]))  # noqa: E731
    leaves = [blade(b) for b in np.arange(7) * math.tau / 7]
    fan += [Part(join(*leaves, *((v, f[:, ::-1]) for v, f in leaves)), SHELL), Part(_heads([(sx * 0.0122, sy * 0.0122, 0.0092) for sx in (1, -1) for sy in (1, -1)], (0, 0, 1.0), 0.0015, 0.0007), SATIN)]
    model += placed(fan, (0.0255, 0, 0.2060), 0, math.pi / 2)
    fins = [(0.0045, 0.1890)]
    for i in range(6):
        fins += [(0.0100, 0.1880 - 0.0026 * i), (0.0100, 0.1870 - 0.0026 * i), (0.0045, 0.1868 - 0.0026 * i), (0.0045, 0.1856 - 0.0026 * i)]
    model += placed([spun(fins[::-1], SATIN, 40), Part(_case((0.0085, 0.0105, 0.0048), (0.0020, 0, 0.1665), 0.001, 0.0005), CASTING), spun(line([(0.0, 0.1530), (0.0007, 0.1530), (0.0036, 0.1568), (0.0036, 0.1580), (0.0044, 0.1580), (0.0044, 0.1615), (0.0, 0.1615)], 0.002, 0.0002), BRASSY, 32)], (0.0120, 0, 0))
    model.append(Part(tube(hw.hanging([(0.0040, 0.0100, 0.1665), (-0.0080, 0.0130, 0.1700), (-0.0110, 0.0120, 0.1880), (-0.0090, 0.0100, 0.2050)], 6), 0.0010, 8), paint("7a2a20", rough=0.5)))
    model.append(Part(tube(hw.hanging([(-0.0050, 0.0080, 0.2230), (-0.0180, 0.0240, 0.2520), (-0.0500, 0.0600, 0.2480), (-0.0850, 0.0930, 0.2450), (-0.1000, 0.0990, 0.2300), (-0.1000, 0.0990, 0.0520)], 10), 0.0036 + 0.0004 * np.sin(np.arange(51) * 2.1), 14), SOFT))
    # The bed on its springs, and what is growing on it
    model += [Part(_case((0.0820, 0.0820, 0.0014), (0, 0, 0.0585), 0.0040, 0.0006), SATIN), Part(_case((0.0800, 0.0800, 0.0012), (0, 0, 0.0616), 0.0040, 0.0005), plastic("1c1c1d", 0.7, "Plastic006", wide=0.12, bump=1.2))]
    model.append(Part(join(*(ring(0.0042, 0.0006, (sx * 0.0740, sy * 0.0740, 0.0530 + 0.0014 * i), 20, 6) for sx in (1, -1) for sy in (1, -1) for i in range(4))), POLISHED))
    model.append(Part(join(_lines([[(-0.0700, y), (0.0700, y)] for y in np.linspace(-0.070, 0.070, 5)], 0.0004), _lines([[(x, -0.0700), (x, 0.0700)] for x in np.linspace(-0.070, 0.070, 5)], 0.0004)), paint("5b5d5e", rough=0.7)))
    model[-1] = Part(moved(model[-1].mesh, (0, 0, 0.0629)), model[-1].colour)

    def bear(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        balls = [((0, 0, 87), (23.5, 26, 25)), ((3, 0, 126), (20.5, 23, 20.5)), ((20, 0, 120.5), (9, 8.5, 7.2)), ((-1, 17, 145), (5.5, 8, 8.5)), ((-22, 0, 73), (6, 6, 6))]
        return lumps(q, balls, [((6, 20, 101), (24, 16, 87), 8.2, 7.0), ((6, 14, 72), (27, 19, 70), 10.5, 9.0)], 2.2)

    toy = cast(bear, (-32, -40, 62.8), (40, 40, 147.6), 1.7)
    model += _layered(toy, "4a8c86")
    model.append(Part(join(*(moved(cylinder(0.0022, 0.0009, sides=16), (0.0218, s * 0.0085, 0.1305), 0, 1.25) for s in (1, -1)), _on(_lines([[(-0.0030, 0.0), (0, -0.0014), (0.0030, 0.0)]], 0.0007), (0.0288, 0, 0.1185), (1.0, 0, 0))), paint("16302f", rough=0.5)))
    b = np.linspace(0, math.tau, 80)
    edge = 0.0385 * (1 + 0.10 * np.cos(2 * b)) + 0.0012 * np.sin(5 * b)
    model.append(Part(tube(polar(edge, b, 0.0630), 0.0004, 5), real("Plastic018A", "2f5f5e", rough=0.4, wide=0.1, lay="grain")))
    # The reel beside it, and the hose through which the thread goes to the head
    wraps = [(0.0150, -0.0105)]
    for i in range(12):
        z = -0.0105 + 0.0210 * (i + 0.5) / 12
        wraps += [(0.0428, z - 0.00075), (0.0436, z - 0.0004), (0.0438, z), (0.0436, z + 0.0004)]
    side = lambda s: [(0.0150, s * 0.0106), (0.0520, s * 0.0106), (0.0530, s * 0.0112), (0.0530, s * 0.0124), (0.0520, s * 0.0130), (0.0150, s * 0.0130)][:: int(s)]  # noqa: E731
    reel = [spun([*wraps, (0.0150, 0.0105)], plastic("2f5f5e", 0.35, "Plastic018A"), 72), *(spun(side(s), SHELL, 72) for s in (1, -1)), spun(line([(0.0085, -0.0150), (0.0150, -0.0150), (0.0150, 0.0150), (0.0085, 0.0150)], 0.004, 0.0004), SHELL, 40)]
    reel += [Part(many(cylinder(0.0070, 0.0001, sides=24), polar(0.0290, np.arange(6) * math.tau / 6, s * 0.0131), (0, 0, s)), PIT) for s in (1, -1)]
    tag = _raised((LABEL, _field(-0.0140, 0.0140, -0.0060, 0.0060)), (PRINT, _words("PLA TEAL", 0.0036, (0, 0.0012)), _print(-0.0120, 0.0120, -0.0042, 0.0014, 4, 0.8)))
    reel += [Part(moved(mesh, (0, 0.0445, 0.0131)), colour) for mesh, colour in tag]
    model += placed(reel, (0, 0.128, 0.200), 0, 0, -math.pi / 2)
    model += [Part(rod((0, 0.1060, 0.2000), (0, 0.1450, 0.2000), 0.0075), SATIN), Part(upright([(-0.0110, 0.1900), (0.0110, 0.1900), (0.0110, 0.2660), (-0.0110, 0.2660)], 0.0016), orange)]
    model[-1] = Part(moved(model[-1].mesh, (0, 0.1125, 0)), orange)
    way = hw.hanging([(0.0120, 0.0000, 0.2240), (0.0125, 0.0080, 0.2500), (0.0110, 0.0450, 0.2790), (0.0050, 0.0920, 0.2760), (0.0010, 0.1270, 0.2460)], 9)
    model += [Part(tube(way, 0.0021, 14), paint("c9cfcc", rough=0.25, clear=0.55)), Part(tube(way, 0.0009, 8), real("Plastic018A", "2f5f5e", rough=0.4, wide=0.1, lay="grain"))]
    # In front: a display, a knob, a slot
    ahead = lambda mesh, y, z, x=0.1248: _on(mesh, (x, y, z), (1.0, 0, 0))  # noqa: E731
    model += [Part(ahead(_case((0.0400, 0.0165, 0.0012), (0, 0, 0), 0.003, 0.0008), 0.0300, 0.0290), SHELL), Part(ahead(_case((0.0365, 0.0135, 0.0002), (0, 0, 0), 0.001, 0.0001), 0.0300, 0.0290, 0.1258), paint("07090c", rough=0.06, coat=0.6))]
    shown = _raised((paint("0f2c3c", rough=0.12, glow=0.16), _field(-0.0345, 0.0345, -0.0118, 0.0118)), (paint("2c6076", rough=0.12, glow=0.26), _field(-0.0310, 0.0310, -0.0088, -0.0052)), (paint("9cc8d6", rough=0.12, glow=0.34), _words("BEAR", 0.0050, (-0.0230, 0.0062)), _words("61 OF 94 MM", 0.0032, (0.0110, 0.0062)), _words("205 C", 0.0036, (-0.0225, -0.0008)), _words("60 C", 0.0036, (0.0000, -0.0008)), _words("1 H 04", 0.0036, (0.0225, -0.0008)), _field(-0.0304, 0.0080, -0.0083, -0.0057)))
    model += [Part(ahead(mesh, 0.0300, 0.0290, 0.1260), colour) for mesh, colour in shown]
    model += placed([spun(line([(0.0125, 0.0), (0.0125, 0.0008), (0.0112, 0.0012), (0.0112, 0.0095), (0.0104, 0.0106), (0.0, 0.0106)], 0.002, 0.0004), SATIN, 80, lambda a, r, z: -0.0004 * np.abs(np.sin(30 * a)) * ((r > 0.0108) & (z > 0.0014) & (z < 0.0094)))], (0.1245, -0.0600, 0.0290), 0, math.pi / 2)
    model += [Part(ahead(_case((0.0100, 0.0018, 0.0004), (0, 0, 0), 0.001, 0.0002), -0.0950, 0.0290), PIT), Part(ahead(_words("KUBUS 3", 0.0062, thick=0.2), -0.0820, 0.0420), CREAM), Part(ahead(_words("SD", 0.0028), -0.0950, 0.0235), CREAM)]
    model.append(Part(join(*(_on(_case((0.0280, 0.0013, 0.0004), (0, 0, 0), 0.0012, 0.0002), (x, s * 0.1245, 0.0200 + 0.0055 * i), (0, s, 0)) for i in range(4) for x in (-0.055, 0.055) for s in (1, -1))), PIT))
    warn = _raised((real("Paper003", "b98a22", rough=0.45, wide=0.1, lay="grain"), (np.array([(-0.0105, -0.0060, 0), (0.0105, -0.0060, 0), (0, 0.0122, 0)]), np.array([[0, 1, 2]]))), (PRINT, _lines([[(-0.0105, -0.0060), (0.0105, -0.0060), (0.0, 0.0122), (-0.0105, -0.0060)]], 0.0012), *(_lines([[(x + 0.0007 * math.sin(q), -0.0025 + 0.0075 * q / 6) for q in np.linspace(0, 6, 12)]], 0.0008) for x in (-0.0030, 0.0, 0.0030)), _lines([[(-0.0050, -0.0035), (0.0050, -0.0035)]], 0.0009)))
    model += [Part(_on(mesh, (0.0985, 0.0, 0.0523), (0, 0, 1.0), (-1.0, 0, 0)), colour) for mesh, colour in warn]
    return model + _carrier(0.0500, 0.2660, 0.3060, orange, 0.0330)


def camera():
    """For films about penguins."""
    body = rounded_block((0.078, 0.036, 0.046), 0.007, (-0.012, 0, 0.048))
    lens = moved(full([(0.030, 0.0), (0.030, 0.018), (0.026, 0.020), (0.026, 0.040), (0.033, 0.046), (0.033, 0.062)], False, 28), (0.064, 0, 0.050), 0, math.pi / 2)
    glass = moved(ellipsoid((0.028, 0.028, 0.006), rings=6, sides=22), (0.125, 0, 0.050), 0, math.pi / 2)
    bar, bars = _handle(0.044, 0.092, 0.140)
    finder = moved(cylinder(0.015, 0.024, sides=16, top_radius=0.019), (-0.104, 0.012, 0.074), 0, -math.pi / 2 - 0.15)
    fur = moved(scaled(rock((0.016, 0.016, 0.045), seed=5, count=60), 1), (0.050, 0.026, 0.112), 0, math.pi / 2)
    screen = [block((0.034, 0.003, 0.023), (-0.010, 0.0405, 0.055)), block((0.030, 0.0006, 0.019), (-0.010, 0.0440, 0.055))]
    model = [
        Part(join(body, bar, finder), GUN), Part(lens, BLACK), Part(glass, paint("28506e", rough=0.03)), Part(fur, GREY), Part(screen[0], BLACK), Part(screen[1], SCREEN_BLUE),
        Part(join(moved(ring(0.031, 0.0026, sides=24, around=6), (0.108, 0, 0.050), 0, math.pi / 2), block((0.030, 0.0366, 0.004), (-0.050, 0, 0.026))), ORANGE),
        Part(ball(0.005, (0.066, -0.026, 0.088), 8), LED_RED), Part(join(*(cylinder(0.005, 0.003, (-0.060 + 0.014 * i, -0.020, 0.095), 10) for i in range(3))), SILVER),
        Part(moved(letters("P8", 0.0036), (0.020, -0.0366, 0.060), math.pi), WHITE),
    ]
    solids = [Box((0.078, 0.036, 0.047), (-0.012, 0, 0.047)), Box((0.031, 0.030, 0.031), (0.096, 0, 0.050)), *bars]
    return model, solids, Hold((0, 0, 0.140), 0.016, math.pi / 2), _camera_seen()


def _camera_seen() -> Model:
    """A camera for television of the nineties, with fur over its microphone and penguins on its display."""
    left = lambda mesh, x=0.0, z=0.0, y=0.0345: _on(mesh, (x, y, z), (0, 1.0, 0))  # noqa: E731  the side with the display
    right = lambda mesh, x=0.0, z=0.0, y=-0.0345: _on(mesh, (x, y, z), (0, -1.0, 0))  # noqa: E731
    dark, trim = plastic("242527", 0.50), plastic("3b3d40", 0.45, "Plastic018A")
    model = [Part(_case((0.0665, 0.0170, 0.0445), (-0.0035, 0.0173, 0.0470), 0.0080, 0.0035), dark), Part(_case((0.0665, 0.0170, 0.0445), (-0.0035, -0.0173, 0.0470), 0.0080, 0.0035), dark), Part(_case((0.0655, 0.0330, 0.0438), (-0.0035, 0, 0.0470), 0.0080, 0.0030), PIT)]
    model.append(Part(join(*(_case((0.0085, 0.0050, 0.0015), (x, s * 0.0230, 0.0015), 0.003, 0.0005) for x in (-0.055, 0.050) for s in (1, -1))), SOFT))
    # The battery behind, with ribs to grip and a catch
    model += [Part(_case((0.0098, 0.0300, 0.0330), (-0.0800, 0, 0.0400), 0.0050, 0.0024), trim), Part(join(*(block((0.0004, 0.0240, 0.0010), (-0.0899, 0, 0.0220 + 0.0040 * i)) for i in range(6))), PIT)]
    model += [Part(_case((0.0050, 0.0080, 0.0020), (-0.0790, 0, 0.0745), 0.0015, 0.0008), plastic("7a3b1c", 0.5, "Plastic018A")), Part(_case((0.0060, 0.0325, 0.0420), (-0.0705, 0, 0.0470), 0.003, 0.0015), SHELL)]
    # The left side: a door that is folded out, buttons beside it
    model += [Part(left(_case((0.0375, 0.0265, 0.0011), (0, 0, 0), 0.0040, 0.0008), -0.0100, 0.0550, 0.0345), trim), Part(left(_case((0.0360, 0.0250, 0.0032), (0, 0, 0), 0.0045, 0.0014), -0.0100, 0.0550, 0.0398), SHELL)]
    model.append(Part(left(_case((0.0325, 0.0215, 0.0002), (0, 0, 0), 0.002, 0.0001), -0.0100, 0.0550, 0.0431), paint("050607", rough=0.06, coat=0.6)))
    model.append(Part(left(_field(-0.0300, 0.0300, -0.0190, 0.0190), -0.0100, 0.0550, 0.0434), real("winter_valley", rough=0.12, glow=0.32, lay="fit")))
    bird = np.array([(-0.30, 0.0), (0.28, 0.0), (0.36, 0.22), (0.38, 0.52), (0.30, 0.76), (0.20, 0.86), (0.22, 0.98), (0.42, 1.00), (0.22, 1.08), (0.10, 1.14), (-0.04, 1.12), (-0.14, 1.02), (-0.16, 0.88), (-0.30, 0.72), (-0.40, 0.44), (-0.38, 0.18)])
    front = np.array([(-0.08, 0.05), (0.24, 0.06), (0.30, 0.26), (0.31, 0.50), (0.22, 0.72), (0.08, 0.78), (-0.06, 0.62), (-0.12, 0.30)])
    flock = [(-0.0150, -0.0165, 0.0165, 1), (-0.0040, -0.0150, 0.0125, -1), (0.0110, -0.0170, 0.0195, -1), (0.0200, -0.0120, 0.0075, 1), (0.0245, -0.0118, 0.0070, -1), (0.0050, -0.0110, 0.0062, 1)]
    shapes = lambda p: join(*((np.column_stack([x + side * h * p[:, 0], z + h * p[:, 1], 0 * p[:, 0]]), _filled(p)[:, :: int(side)]) for x, z, h, side in flock))  # noqa: E731
    picture = _raised((paint("0c0e12", rough=0.12, glow=0.05), shapes(bird)), (paint("b4b8ba", rough=0.12, glow=0.28), shapes(front), _words("SP  47 MIN", 0.0028, (0.0170, 0.0155), 0.15), _words("REC", 0.0032, (-0.0200, 0.0152), 0.17)), (paint("b8281c", rough=0.12, glow=0.36), moved(cylinder(0.0012, 0.00002, sides=20), (-0.0262, 0.0152, 0))))
    model += [Part(left(mesh, -0.0100, 0.0550, 0.0434), colour) for mesh, colour in picture]
    model += [Part(left(_case((0.0034, 0.0017, 0.0010), (0, 0, 0), 0.0012, 0.0005), 0.0360 + 0.0085 * (i % 3), 0.0750 - 0.0065 * (i // 3), 0.0346), trim) for i in range(9)]
    model += [Part(left(_words(w, 0.0019), 0.0445, z, 0.03455), CREAM) for w, z in (("IRIS  GAIN  WB", 0.0795), ("AUDIO", 0.0540))]
    for x in (0.0370, 0.0510):
        model += placed([spun(line([(0.0058, 0.0), (0.0058, 0.0040), (0.0050, 0.0050), (0.0, 0.0050)], 0.002, 0.0004), SHELL, 48, lambda a, r, z: -0.0004 * (np.cos(20 * a) > 0) * ((r > 0.0055) & (z > 0.0005))), Part(block((0.0003, 0.0022, 0.0001), (0, 0.0030, 0.0051)), CREAM)], (x, 0.0345, 0.0460), 0, 0, -math.pi / 2)
    model.append(Part(_heads([(x, s * 0.0345, z) for x, z in ((-0.0580, 0.0110), (0.0540, 0.0110), (0.0555, 0.0840)) for s in (1, -1)], [(0, s, 0) for _ in range(3) for s in (1, -1)], 0.0018, 0.0006), SATIN))
    # The right side: the door for the tape, and a band for the hand
    model += [Part(right(_case((0.0420, 0.0290, 0.0014), (0, 0, 0), 0.0050, 0.0010), 0.0000, 0.0500), dark), Part(right(_words("P8", 0.0150, thick=0.2), 0.0330, 0.0700, -0.0361), CREAM), Part(right(_words("PRO VIDEO", 0.0034), -0.0170, 0.0745, -0.0361), CREAM), Part(right(_lines([[(-0.0400, 0.0), (0.0400, 0.0)]], 0.0005), 0.0000, 0.0655, -0.0360), PIT)]
    way = curve([(-0.0600, -0.0345, 0.0440), (-0.0500, -0.0395, 0.0440), (-0.0200, -0.0432, 0.0440), (0.0100, -0.0432, 0.0440), (0.0400, -0.0398, 0.0440), (0.0500, -0.0345, 0.0440)], 40)
    band = np.stack([way + (0, 0.0004 * abs(q) ** 3, 0.0125 * q) for q in np.linspace(-1, 1, 9)], axis=1)
    model += [Part(hw.sheet(band, 0.0016), real("Fabric028", "26282a", rough=0.9, wide=0.05, lay="grain")), Part(hw.sheet(np.stack([way[9:31] + (0, -0.0014 + 0.0008 * abs(q) ** 3, 0.0155 * q) for q in np.linspace(-1, 1, 9)], axis=1), 0.0020), real("Leather026", "242325", rough=0.55, wide=0.12, lay="grain"))]
    model.append(Part(_lines([[(-0.0300, z), (0.0250, z)] for z in (-0.0125, 0.0125)], 0.0006), CREAM))
    model[-1] = Part(right(model[-1].mesh, 0.0, 0.0440, -0.0456), paint("8d8a7c", rough=0.9))
    # The lens: rings with ribs, a scale, and glass that goes deep
    out = line([(0.0315, 0.0), (0.0330, 0.0004), (0.0330, 0.0060), (0.0300, 0.0070), (0.0300, 0.0100), (0.0312, 0.0104), (0.0312, 0.0250), (0.0300, 0.0254), (0.0294, 0.0262), (0.0294, 0.0352), (0.0302, 0.0360), (0.0326, 0.0395), (0.0330, 0.0410), (0.0330, 0.0606), (0.0322, 0.0618), (0.0310, 0.0618), (0.0304, 0.0610), (0.0300, 0.0560)], 0.0018, 0.0004)
    lens = [spun(out, SHELL, 96, lambda a, r, z: -0.0008 * (np.cos(32 * a) > 0.1) * ((z > 0.0112) & (z < 0.0244)))]
    ridge = [(0.0302, 0.0600)]
    for i in range(7):
        ridge += [(0.0298 - 0.0008 * i, 0.0580 - 0.0024 * i), (0.0290 - 0.0008 * i, 0.0578 - 0.0024 * i)]
    lens.append(spun([*ridge, (0.0236, 0.0412), (0.0, 0.0412)][::-1], paint("0c0c0d", rough=0.7), 72))
    bulge = lambda r, z, high, n=12: [(r * math.sin(b), z + high * math.cos(b)) for b in np.linspace(math.pi / 2, 0, n)]  # noqa: E731
    lens += [spun(bulge(0.0238, 0.0425, 0.0060), paint("5b4f9a", rough=0.02, clear=0.80), 72), spun(bulge(0.0165, 0.0415, 0.0035), paint("1d4a46", rough=0.03, metal=0.5, coat=1.0), 56), spun(bulge(0.0085, 0.0435, 0.0022), paint("0a0a14", rough=0.02, coat=1.0), 40)]
    lens.append(spun([(0.0300, 0.0258), (0.0304, 0.0260), (0.0304, 0.0272), (0.0300, 0.0274)], paint("8e2f26", rough=0.35), 96))
    model += placed(lens, (0.0640, 0, 0.0500), 0, math.pi / 2)
    marks = [_lines([[(0.0042 * i, 0.0), (0.0042 * i, 0.0016 if i % 3 else 0.0028)] for i in range(-9, 10)], 0.00035), *(_words(w, 0.0024, (x, 0.0046)) for w, x in (("8", -0.034), ("12", -0.021), ("20", -0.008), ("40", 0.0075), ("80", 0.022)))]
    model += placed(_stuck([Part(moved(join(*marks), (0, 0, 0.0002)), CREAM)], [(0.0294, 0.0270), (0.0294, 0.0360)], math.pi, 0.0280), (0.0640, 0, 0.0500), 0, math.pi / 2)
    # A handle with a button for the thumb, and rubber where it is held
    grip = hw.bent([(-0.0440, 0, 0.0880), (-0.0440, 0, 0.1400), (0.0440, 0, 0.1400), (0.0440, 0, 0.0880)], 0.0110, 8)
    model.append(limb(hw.finer(grip, 0.006), 0.0068, 0.0080, dark, 28))
    model.append(_sleeve(0.0250, (0, 0, 0.140)))
    model += [Part(_case((0.0075, 0.0100, 0.0022), (x, 0, 0.0918), 0.003, 0.0010), SHELL) for x in (-0.0440, 0.0440)]
    model += [Part(moved(cylinder(0.0042, 0.0014, sides=28), (0.0345, 0, 0.1474)), plastic("84241c", 0.4, "Plastic018A")), Part(moved(ring(0.0050, 0.0010, sides=36, around=8), (0.0345, 0, 0.1468)), SATIN)]
    model += [Part(moved(cylinder(0.0045, 0.0022, sides=24), (-0.0600 + 0.0130 * i, -0.0190, 0.0930)), trim) for i in range(3)]
    # The eyepiece
    eye = [spun(line([(0.0, -0.0300), (0.0135, -0.0300), (0.0140, -0.0290), (0.0140, 0.0010), (0.0150, 0.0014), (0.0150, 0.0060), (0.0136, 0.0066), (0.0146, 0.0090), (0.0138, 0.0110), (0.0156, 0.0140), (0.0148, 0.0160), (0.0186, 0.0240), (0.0190, 0.0250), (0.0184, 0.0256), (0.0174, 0.0248), (0.0120, 0.0150), (0.0110, 0.0100), (0.0, 0.0100)], 0.0020, 0.0005), SOFT, 56), spun(bulge(0.0108, 0.0104, 0.0020, 8), paint("20304a", rough=0.02, coat=1.0), 40)]
    model += placed(eye, (-0.0990, 0.0120, 0.0740), 0, -math.pi / 2 - 0.15)
    model.append(Part(_case((0.0150, 0.0110, 0.0060), (-0.0590, 0.0120, 0.0935), 0.0040, 0.0020), dark))
    # The microphone: a clamp, and fur against the wind
    core = as_skin(net(polar(np.array([0.0, 0.0050, 0.0080, 0.0098, *[0.0105] * 11, 0.0098, 0.0080, 0.0050, 0.0])[:, None], np.arange(28) * math.tau / 28, np.concatenate([[-0.0440, -0.0436, -0.0420, -0.0390], np.linspace(-0.0340, 0.0340, 11), [0.0390, 0.0420, 0.0436, 0.0440]])[:, None]), True))
    core = moved(core, (0.0500, 0.0260, 0.1120), 0, math.pi / 2)
    fur = lambda count, seed, long: combed(core, lambda at: np.column_stack([-0.9 + 0.5 * humps(at, 0.012, seed), 0.6 * humps(at, 0.010, seed + 1), 0.5 * humps(at, 0.010, seed + 2) - 0.3]), count, long, seed, 0.00028)  # noqa: E731
    model += [Part(core, paint("4e4c47", rough=1.0)), Part(fur(3000, 1, 0.0070), paint("625f58", rough=1.0)), Part(fur(1700, 5, 0.0080), paint("8b887f", rough=1.0)), Part(fur(1200, 9, 0.0068), paint("3f3d39", rough=1.0))]
    model += [Part(_case((0.0060, 0.0050, 0.0080), (0.0470, 0.0170, 0.1010), 0.002, 0.0008), SHELL), Part(tube(hw.hanging([(0.0060, 0.0260, 0.1110), (-0.0050, 0.0230, 0.1020), (0.0040, 0.0200, 0.0940), (0.0160, 0.0220, 0.0900)], 7), 0.0018, 10), SOFT)]
    return model + [Part(moved(dome(0.0036, 0.0024, 20), (0.0600, -0.0240, 0.0910)), paint("c0281c", rough=0.15, glow=0.9)), Part(ring(0.0040, 0.0007, (0.0600, -0.0240, 0.0913), 28, 8), SHELL)]


def petri_dish():
    """What grows in it shines by itself."""
    dots = [ball((r, r, 0.0016), (x, y, 0.0092), 10) for x, y, r in ((0.010, 0.006, 0.0060), (-0.012, 0.010, 0.0042), (-0.004, -0.014, 0.0050), (0.016, -0.010, 0.0032), (-0.018, -0.006, 0.0028), (0.002, 0.020, 0.0030))]
    model = [
        Part(cylinder(0.0315, 0.0032, (0, 0, 0.0052), 36), GLOWING), Part(join(*dots), paint("e8ffb0", glow=1.4)),
        Part(join(ring(0.0340, 0.0011, (0, 0, 0.0158), 36, 6), ring(0.0335, 0.0011, (0, 0, 0.0014), 36, 6)), WHITE),
        Part(join(turned([(0.0326, 0.001), (0.0342, 0.001), (0.0342, 0.016), (0.0326, 0.016)], 36), cylinder(0.0330, 0.0005, (0, 0, 0.0150), 36)), CLEAR),
        Part(moved(block((0.0006, 0.010, 0.0045)), (0.0345, 0, 0.0085)), YELLOW),
    ]
    return model, [cylinder(0.0342, 0.0083, (0, 0, 0.0083), 24)], Hold((0, 0, 0.0115), 0.0684), _petri_seen()


def _petri_seen() -> Model:
    """A dish of uranium glass under a clear lid: jelly, a streak that was drawn with a needle, and what came of it."""
    rng, green = np.random.default_rng(12), paint("a5c863", rough=0.02, clear=0.86, glow=0.03)
    dish = line([(0.0, 0.0010), (0.0300, 0.0010), (0.0312, 0.0), (0.0322, 0.0003), (0.0328, 0.0014), (0.0328, 0.0138), (0.0322, 0.0143), (0.0315, 0.0138), (0.0315, 0.0034), (0.0305, 0.0026), (0.0, 0.0026)], 0.006, 0.0004)
    lid = line([(0.0333, 0.0070), (0.0342, 0.0068), (0.0342, 0.0156), (0.0338, 0.0166), (0.0330, 0.0168), (0.0300, 0.0164), (0.0, 0.0164), (0.0, 0.0151), (0.0328, 0.0151), (0.0333, 0.0146), (0.0333, 0.0070)], 0.006, 0.0004)
    high = 0.0072
    jelly = spun([(0.0, 0.0027), (0.0314, 0.0027), (0.0314, high + 0.0006), (0.0306, high), (0.0, high)], paint("b9b452", rough=0.10, clear=0.35, glow=0.03), 96)
    model = [jelly, spun(dish, green, 96), spun(lid, GLASSY, 96)]
    # A zigzag that thins out into single dots, and four that grew by themselves
    path = hw.bent([(-0.024, 0.012), (-0.010, 0.026), (-0.020, 0.006), (0.000, 0.027), (-0.012, 0.000), (0.010, 0.024), (-0.002, -0.004), (0.019, 0.017), (0.008, -0.008), (0.026, 0.006)], 0.0012, 4)
    path = hw.finer(path, 0.0004)
    t = np.linspace(0, 1, len(path))
    keep = rng.random(len(path)) < np.interp(t, (0, 0.45, 1), (1.0, 0.65, 0.07))
    at = np.column_stack([path + rng.normal(0, 0.0003, path.shape), np.full(len(path), high)])[keep]
    model.append(Part(many(dome(1.0, 0.55, 8), at, size=np.interp(t[keep], (0, 0.5, 1), (0.0006, 0.0008, 0.0012)) * rng.uniform(0.7, 1.25, len(at))), paint("d3cf9a", rough=0.22, glow=0.02)))
    for x, y, r, inside, outside, soft in ((0.0045, -0.0195, 0.0072, "4e6a34", "c9c8b2", 1), (-0.0175, -0.0125, 0.0058, "a4702a", "c8a75c", 0), (0.0185, -0.0150, 0.0040, "8a3324", "b8684c", 0), (-0.0060, -0.0245, 0.0026, "c9b64a", "d9d28a", 0), (0.0255, -0.0045, 0.0022, "8a3324", "b8684c", 0)):
        a, s = np.arange(56) * math.tau / 56, np.linspace(1, 0, 15)[:, None]
        edge = r * (1 + 0.07 * np.sin(3 * a + 40 * x) + (0.02 if soft else 0.05) * np.sin(11 * a) + 0.03 * np.sin(7 * a + 1))
        z = high + r * 0.16 * (1 - s**4) * (1 + 0.20 * np.cos(9 * math.pi * s)) + (0.00025 * humps(polar(edge * s, a, 0 * s).reshape(-1, 3), 0.0012, 5).reshape(15, -1) if soft else 0)
        grown = skin(polar(edge * s, a, z) + (x, y, 0), paint(outside, rough=0.8))
        model += toned(grown, np.repeat(1.05 - s[:, 0], 57), shades("grey_plaster", outside, inside, 5, (0.75, 0.55) if soft else (0.3, 0.25), wide=0.03, bump=0.8 if soft else 0.2))
    # Its breath has settled below the lid
    r, a = 0.032 * np.sqrt(rng.uniform(0.02, 0.98, 170)), rng.uniform(0, math.tau, 170)
    model.append(Part(many(dome(1.0, 0.5, 8), polar(r, a, 0.0151), (0, 0, -1.0), size=rng.uniform(0.0002, 0.0007, 170) * (0.6 + r / 0.032)), GLASSY))
    # Tape around half of it, and a sign on the lid
    tape = _raised((real("Paper003", "b9a978", rough=0.7, wide=0.1, lay="grain"), _field(-0.030, 0.030, -0.0036, 0.0036, 24)), (PRINT, _words("U-235  NO 4", 0.0036, (-0.004, 0), 0.13), _lines([[(0.0195, -0.0010), (0.0215, 0.0012), (0.0230, -0.0014), (0.0250, 0.0010), (0.0275, -0.0004)]], 0.0004)))
    model += _stuck(tape, [(0.0342, 0.0060), (0.0342, 0.0160)], 0.0, 0.0112)
    leaf = [np.vstack([polar(0.0056, b + np.linspace(-0.52, 0.52, 9), 0.0), polar(0.0017, b + np.linspace(0.52, -0.52, 5), 0.0)]) for b in np.arange(3) * math.tau / 3 + math.pi / 2]
    sign = _raised((real("Paper003", "c79a22", rough=0.45, wide=0.1, lay="grain"), moved(cylinder(0.0070, 0.00005, sides=40))), (PRINT, moved(cylinder(0.0011, 0.00004, sides=20)), *((p + (0, 0, 0.00005), np.array([[0, i, i + 1] for i in range(1, 13)])) for p in leaf)))
    return model + placed(sign, (0.0165, 0.0170, 0.0168), 0.6)


def coffee_cup():
    """The last whole one of the station."""
    body = [(0.028, 0.0), (0.033, 0.005), (0.0345, 0.020), (0.0345, 0.088)]
    ear = tube([(0.033, 0, 0.074), (0.052, 0, 0.076), (0.060, 0, 0.056), (0.055, 0, 0.034), (0.033, 0, 0.026)], 0.0048)
    flake = [moved(block((0.0006, 0.0014, 0.013)), (-0.0349, 0, 0.050), 0, 0, a) for a in np.arange(3) * math.pi / 3]
    model = [
        Part(join(hollow(body, 0.0035), ear), paint("f3efe4", rough=0.18)), Part(join(ring(0.0330, 0.0022, (0, 0, 0.088), 36, 8), cylinder(0.0349, 0.005, (0, 0, 0.016), 36)), BLUE),
        Part(cylinder(0.0305, 0.0012, (0, 0, 0.076), 28), paint("3a1f10", rough=0.08)), Part(join(*flake), BLUE), Part(ellipsoid((0.009, 0.006, 0.001), (0.006, 0.008, 0.0775), 4, 10), paint("d9b48a")),
    ]
    return model, [*stack([(0.029, 0.0), (0.0345, 0.012), (0.0345, 0.089)]), Box((0.012, 0.0048, 0.026), (0.047, 0, 0.054))], Hold((0, 0, 0.068), 0.0690, math.pi / 2), _cup_seen()


def _cup_seen() -> Model:
    """Thick china with bands that were painted by hand. Nobody has washed it since."""
    rng = np.random.default_rng(8)
    body = line([(0.0, 0.0024), (0.0232, 0.0024), (0.0246, 0.0006), (0.0262, 0.0), (0.0280, 0.0008), (0.0314, 0.0034), (0.0336, 0.0080), (0.0344, 0.0140), (0.0345, 0.0200), (0.0345, 0.0850), (0.0342, 0.0878), (0.0330, 0.0892), (0.0316, 0.0882), (0.0310, 0.0850), (0.0308, 0.0130), (0.0290, 0.0080), (0.0250, 0.0060), (0.0, 0.0056)], 0.0021, 0.0008)
    wall = [(0.0345, 0.0200), (0.0345, 0.0850)]
    china = spun(body, CHINA, 104, lambda a, r, z: 0.00012 * humps(polar(r, a, z).reshape(-1, 3), 0.020, 3, 2).reshape(np.broadcast(a, z).shape))
    p = china.mesh[0]
    r, z = np.hypot(p[:, 0], p[:, 1]), p[:, 2]
    wave = 0.00035 * humps(p * (1, 1, 0.3), 0.012, 9)
    outside = r > 0.0326
    band = np.maximum(np.where(outside, 0.0048 - np.abs(z - 0.0160), -1), np.maximum(np.where(outside, 0.0006 - np.abs(z - 0.0232), -1), z - 0.0868)) + wave
    blue = shades("used_lacquer", "2c4a70", "203a5e", 3, (0.13, 0.13), wide=0.40, bump=0.5, coat=0.8)
    model = toned(china, 0.25 + np.clip(band / 0.004, -0.24, 0.30) + np.where(band > 0.0003, 0.14 * humps(p, 0.010, 4), 0), (CHINA, *blue))
    ear = curve([(0.0325, 0, 0.0745), (0.0400, 0, 0.0768), (0.0500, 0, 0.0752), (0.0585, 0, 0.0660), (0.0600, 0, 0.0545), (0.0560, 0, 0.0400), (0.0465, 0, 0.0300), (0.0380, 0, 0.0262), (0.0325, 0, 0.0256)], 54)
    t = np.linspace(-1, 1, 54)
    model.append(limb(ear, 0.0036 + 0.0030 * np.abs(t) ** 7, 0.0056 + 0.0032 * np.abs(t) ** 7, CHINA, 28))
    # A flake of snow on both sides, and the name of the station
    arms = []
    for b in np.arange(6) * math.tau / 6 + math.pi / 2:
        c, s = math.cos(b), math.sin(b)
        spin = np.array([[c, s], [-s, c]])
        arms += [np.array(q) @ spin for q in ([(0.0012, 0), (0.0125, 0)], [(0.0052, 0), (0.0078, 0.0028)], [(0.0052, 0), (0.0078, -0.0028)], [(0.0085, 0), (0.0112, 0.0026)], [(0.0085, 0), (0.0112, -0.0026)])]
    flake = [Part(moved(join(_lines([hw.finer(q, 0.0015) for q in arms], 0.0010), _words("ARKTIKA", 0.0042, (0, -0.0225))), (0, 0, 0.0001)), blue[1])]
    model += [part for s in (1, -1) for part in _stuck(flake, wall, s * math.pi / 2, 0.0550)]
    coffee = 0.0735
    model.append(spun([(0.0312, coffee + 0.0008), (0.0304, coffee + 0.0001), (0.0, coffee)], paint("170b05", rough=0.05), 72))
    a = rng.uniform(0, 1.6, 34) ** 1.3 + 0.7
    model.append(Part(many(dome(1.0, 0.7, 12), np.vstack([polar(0.0300 - 0.0016 * rng.random(34) ** 2, a, coffee), [(0.004, -0.009, coffee), (0.0055, -0.0085, coffee), (0.0046, -0.0072, coffee)]]), size=np.append(rng.uniform(0.0004, 0.0011, 34), (0.0009, 0.0006, 0.0005))), paint("7a5230", rough=0.05, clear=0.45)))
    # Where it has dried: a rim above it, and a drop that ran down outside
    dried = paint("4a2c16", rough=0.35, clear=0.45)
    edge = np.linspace(0, math.tau, 145)
    model.append(Part(net(np.array([polar(0.0308 - 0.00015, edge[::-1], coffee + q) for q in (0.0006, 0.0030 + 0.0011 * np.sin(3 * edge) + 0.0006 * np.sin(8 * edge + 1))])), dried))
    s = np.linspace(0, 1, 20)
    half = 0.0009 + 0.0004 * np.sin(5 * s) + 0.0012 * np.exp(-(((s - 0.95) / 0.06) ** 2)) + 0.0012 * np.exp(-((s / 0.10) ** 2))
    run = np.stack([np.column_stack([q * half * np.where(s > 0.985, 0.3, 1) + 0.0006 * np.sin(4 * s), -0.0270 * s, 0.0002 + 0.0005 * (1 - q * q) * (0.4 + (s > 0.88))]) for q in np.linspace(1, -1, 7)], axis=1)
    return model + _stuck([Part(net(run), dried)], wall, 0.72, 0.0845)


def phone():
    """It talks to a satellite. It stands in its charger."""
    lean = -0.10

    def up(mesh):
        return moved(mesh, (0.004, 0, 0.018), 0, lean)

    foot = rounded_block((0.044, 0.040, 0.014), 0.008, (0, 0, 0.014))
    rest = block((0.010, 0.032, 0.022), (-0.026, 0, 0.036))
    body = up(rounded_block((0.0135, 0.027, 0.074), 0.006, (0, 0, 0.082)))
    face = up(block((0.0006, 0.0205, 0.018), (0.0138, 0, 0.126)))
    keys = [up(block((0.0014, 0.0050, 0.0032), (0.0142, -0.0135 + 0.0135 * i, 0.094 - 0.0125 * j))) for i in range(3) for j in range(4)]
    call = [up(block((0.0014, 0.0070, 0.0030), (0.0142, s * 0.0105, 0.1035))) for s in (1, -1)]
    aerial = up(tube([(-0.004, 0.017, 0.150), (-0.004, 0.017, 0.186)], (0.0085, 0.0070), 12))
    model = [
        Part(join(foot, rest), GUN), Part(join(body, aerial), YELLOW), Part(face, SCREEN), Part(join(*keys), BLACK), Part(call[0], LED_GREEN), Part(call[1], LED_RED),
        Part(up(rounded_block((0.0145, 0.0285, 0.010), 0.006, (0, 0, 0.020))), RUBBER), Part(block((0.002, 0.004, 0.001), (0.036, 0.022, 0.0285)), LED_AMBER),
    ]
    plate = up(block((0.0135, 0.027, 0.074), (0, 0, 0.082)))
    at = up((np.array([[0.0, 0.0, 0.138]]), np.zeros((0, 3))))[0][0]
    return model, [Box((0.044, 0.040, 0.014), (0, 0, 0.014)), Box((0.010, 0.032, 0.022), (-0.026, 0, 0.036)), plate], Hold((float(at[0]), 0, float(at[2])), 0.0270, 0.0), _phone_seen()


def _phone_seen() -> Model:
    """A yellow shell with rubber around its edges, a display that is on, and keys that are worn. Its cradle has a socket for a cable."""
    lean = -0.10
    foot = np.array([0.004, 0, 0.018])

    def up(model: Model) -> Model:
        return placed(model, foot, 0, lean)

    def front(mesh: Mesh, y=0.0, z=0.0, x=0.0138) -> Mesh:  # its places as they are seen: to the right and up
        return _on(mesh, (x, y, z), (1.0, 0, 0))

    shell = real("used_lacquer", "80611f", rough=0.46, wide=0.14, lay="grain", bump=1.4)
    half = lambda x0, x1, grow=0.0, low=0.008, high=0.156: moved(_case(((high - low) / 2, 0.0270 + grow, (x1 - x0) / 2), (0, 0, 0), 0.0075, 0.0016), ((x0 + x1) / 2, 0, (low + high) / 2), 0, math.pi / 2)  # noqa: E731
    body = [Part(half(0.0002, 0.0133), shell), Part(half(-0.0133, -0.0004), shell), Part(half(-0.002, 0.002, -0.0005), PIT)]
    for sign in (1, -1):  # rubber over both long edges, with ribs
        body.append(Part(moved(_case((0.0088, 0.0016, 0.0560), (0, 0, 0), 0.0015, 0.0010), (0, sign * 0.0268, 0.078)), SOFT))
        body.append(Part(many(block((0.0062, 0.0004, 0.0008)), [(0, sign * 0.0286, z) for z in np.arange(0.050, 0.108, 0.0045)]), SOFT))
    # Its face: a pane, the display behind it, where it speaks and where it listens
    lcd = paint("70806a", rough=0.25, glow=0.22)
    body += [Part(front(_case((0.0218, 0.0205, 0.0006), (0, 0, 0), 0.0035, 0.0003), 0, 0.1250, 0.0134), paint("0a0b0c", rough=0.08, coat=0.6)), Part(front(_field(-0.0165, 0.0165, -0.0118, 0.0118), 0, 0.1230, 0.0142), lcd)]
    ink = [_words("IRIS NET", 0.0030, (-0.0055, 0.0072)), _words("78 14 N", 0.0043, (-0.0035, 0.0002)), _words("16 02 E", 0.0043, (-0.0035, -0.0064)), *(_field(0.0085 + 0.0016 * i, 0.0095 + 0.0016 * i, 0.0062, 0.0074 + 0.0008 * i) for i in range(5)), _lines([[(0.0095, -0.0068), (0.0150, -0.0068), (0.0150, -0.0032), (0.0095, -0.0032), (0.0095, -0.0068)]], 0.0004), _field(0.0100, 0.0134, -0.0063, -0.0037)]
    body.append(Part(front(join(*ink), 0, 0.1230, 0.01435), paint("141a14", rough=0.5)))
    body += [Part(join(*(front(_field(-w, w, -0.0004, 0.0004), 0, 0.1518 - 0.0016 * i, 0.0134) for i, w in enumerate((0.0050, 0.0062, 0.0050)))), PIT), Part(front(moved(cylinder(0.0007, 0.0001, sides=12)), 0, 0.0400, 0.0134), PIT)]
    body.append(Part(front(_words("POLARIS", 0.0026), 0, 0.1009, 0.01345), PRINT))
    legends, signs = [], [("1", ""), ("2", "ABC"), ("3", "DEF"), ("4", "GHI"), ("5", "JKL"), ("6", "MNO"), ("7", "PQRS"), ("8", "TUV"), ("9", "WXYZ"), ("-", ""), ("0", ""), ("X", "")]
    caps = [_case((0.0056, 0.0036, 0.0011), (0, 0, 0), 0.0030, 0.0006, 0.0004)]
    keys = [front(caps[0], 0.0142 * (i % 3 - 1), 0.0835 - 0.0112 * (i // 3), 0.0141) for i in range(12)]
    for i, (big, small) in enumerate(signs):
        y, z = 0.0142 * (i % 3 - 1), 0.0835 - 0.0112 * (i // 3)
        legends.append(front(_words(big, 0.0030, (-0.0021 if small else 0.0, 0.0), 0.2), y, z, 0.01525))
        if small:
            legends.append(front(_words(small, 0.0014, (0.0018, -0.0004), 0.2), y, z, 0.01525))
    body += [Part(join(*keys), SOFT), Part(join(*legends), CREAM)]
    for y, colour, sign in ((-0.0128, "2f6a3c", 1), (0.0128, "84241c", -1)):
        body.append(Part(front(_case((0.0070, 0.0036, 0.0011), (0, 0, 0), 0.0030, 0.0006, 0.0004), y, 0.0950, 0.0141), plastic(colour, 0.5)))
        body.append(Part(front(_lines([[(-0.0030, 0.0010 * sign), (-0.0018, -0.0010 * sign), (0.0018, -0.0010 * sign), (0.0030, 0.0010 * sign)]], 0.0010), y, 0.0950, 0.01525), CREAM))
    # Behind: the battery with its catch, a label, screws
    back = lambda mesh, y, z, x=-0.0134: _on(mesh, (x, y, z), (-1.0, 0, 0))  # noqa: E731
    body += [Part(back(_case((0.0225, 0.0370, 0.0014), (0, 0, 0), 0.004, 0.0009), 0, 0.0620), SHELL), Part(back(_case((0.0060, 0.0022, 0.0010), (0, 0, 0.0012), 0.001, 0.0005), 0, 0.0940), SHELL)]
    body += [Part(back(mesh, 0, 0.0600, -0.0149), colour) for mesh, colour in _raised((LABEL, _field(-0.0170, 0.0170, -0.0190, 0.0190)), (PRINT, _words("LI-ION 7 V", 0.0032, (0, 0.0140)), *(_print(-0.0150, 0.0150, y, 0.0012, 5, 0.9) for y in (0.0085, 0.0062, 0.0039, 0.0016)), _bars(-0.0140, 0.0140, -0.0150, -0.0050, 6)))]
    body.append(Part(_heads([(-0.0133, sy * 0.0215, z) for sy in (1, -1) for z in (0.0165, 0.1480)], (-1.0, 0, 0), 0.0017, 0.0006), SATIN))
    # The aerial
    rod = line([(0.0086, 0.1520), (0.0090, 0.1545), (0.0090, 0.1580), (0.0076, 0.1592), (0.0074, 0.1640), (0.0068, 0.1840), (0.0056, 0.1866), (0.0030, 0.1880), (0.0, 0.1882)], 0.0018, 0.0005)
    body += placed([spun(rod, SOFT, 40, lambda a, r, z: -0.0005 * (np.sin(z * 2600) > 0.55) * ((z > 0.1645) & (z < 0.1835)))], (-0.0040, 0.0170, 0))
    model = up(body)
    # The cradle, which grips its foot
    model += [Part(_case((0.0440, 0.0400, 0.0118), (0, 0, 0.0136), 0.0100, 0.0030, 0.0030), SHELL), Part(_case((0.0425, 0.0385, 0.0006), (0, 0, 0.0018), 0.0095, 0.0002), PIT)]
    model.append(Part(join(*(cylinder(0.0050, 0.0008, (sx * 0.034, sy * 0.030, 0.0008), 20) for sx in (1, -1) for sy in (1, -1))), SOFT))
    cheeks = [_case((0.0130, 0.0032, 0.0120), (0.0030, sy * 0.0322, 0.0340), 0.0028, 0.0014, 0.0010) for sy in (1, -1)]
    model += placed([Part(join(_case((0.0075, 0.0352, 0.0200), (-0.0220, 0, 0.0400), 0.0045, 0.0018, 0.0010), *cheeks), SHELL)], (0, 0, 0), 0, 0.0)
    model.append(Part(_case((0.0170, 0.0300, 0.0007), (0.0040, 0, 0.0256), 0.004, 0.0003), PIT))
    model += [Part(_on(_words("CHARGE", 0.0028), (0.0345, 0.0065, 0.0257), (0, 0, 1.0), (-1.0, 0, 0)), CREAM), Part(moved(dome(0.0016, 0.0008, 14), (0.0345, 0.0215, 0.0254)), paint("c98a2a", rough=0.2, glow=0.8))]
    socket = _on(moved(cylinder(0.0038, 0.0004, sides=28)), (-0.0425, 0.0120, 0.0100), (-1.0, 0, 0)), _on(ring(0.0040, 0.0006, sides=28, around=8), (-0.0427, 0.0120, 0.0100), (-1.0, 0, 0)), _on(cylinder(0.0007, 0.0012, sides=12), (-0.0425, 0.0120, 0.0100), (-1.0, 0, 0))
    return model + [Part(mesh, colour) for mesh, colour in zip(socket, (PIT, SATIN, POLISHED))]


def keycard():
    """It opens doors that are open now."""
    body = rounded_block((0.045, 0.028, 0.0070), 0.005, (0, 0, 0.0070))
    face = [block((0.0105, 0.0110, 0.0005), (-0.026, 0.006, 0.0144)), ball((0.0055, 0.0055, 0.0010), (-0.0225, 0.006, 0.0150), 12), block((0.0040, 0.0075, 0.0007), (-0.0320, 0.006, 0.0149))]
    lines = [block((w, 0.0016, 0.0005), (0.008 + w - 0.014, y, 0.0143)) for y, w in ((0.012, 0.020), (0.006, 0.014), (0.000, 0.017))]
    band = tube([(0.044, 0.004, 0.0040), (0.080, 0.020, 0.0030), (0.125, 0.030, 0.0026), (0.150, 0.000, 0.0026), (0.120, -0.034, 0.0026), (0.075, -0.018, 0.0030), (0.044, -0.004, 0.0040)], 0.0026, 6)
    model = [
        Part(body, WHITE), Part(block((0.0452, 0.0060, 0.0050), (0, -0.0215, 0.0085)), RED), Part(face[0], BLUE), Part(join(*face[1:]), PAPER), Part(join(*lines), GUN),
        Part(block((0.0055, 0.0045, 0.0006), (0.030, -0.008, 0.0144)), GOLD), Part(band, ORANGE), Part(block((0.004, 0.010, 0.0045), (0.046, 0, 0.0065)), STEEL),
    ]
    return model, [Box((0.046, 0.028, 0.0070), (0, 0, 0.0070))], Hold((0, 0, 0.0112), 0.0560, math.pi / 2), _keycard_seen()


def _keycard_seen() -> Model:
    """A card behind a pane in a case that keeps it from breaking, on a woven band with a hook."""
    model = [Part(_case((0.0450, 0.0280, 0.0058), (0, 0, 0.0066), 0.0052, 0.0018), SHELL), Part(_case((0.0446, 0.0276, 0.0006), (0, 0, 0.0006), 0.0050, 0.0003), SOFT)]
    rim = np.array([np.column_stack([_round_rectangle(0.0450 - q, 0.0280 - q, max(0.0052 - q, 0.0012), 5), np.full(24, z)]) for q, z in ((0.0014, 0.0118), (0.0016, 0.0136), (0.0024, 0.0142), (0.0032, 0.0140), (0.0036, 0.0126))])
    model.append(Part(net(rim, True), SHELL))
    card = _round_rectangle(0.0415, 0.0245, 0.0020, 4)
    face = real("Plastic010", "c1beb3", rough=0.22, wide=0.3, lay="grain", coat=0.6)
    model.append(Part((np.column_stack([card, np.full(len(card), 0.0126)]), _filled(card)), face))
    red, grey = paint("7f2620", rough=0.25, coat=0.5), paint("50616e", rough=0.25, coat=0.5)

    def person(x, y, size):  # whoever it belonged to, as people look on photographs from here: a hood, goggles and a scarf
        a = np.arange(68) * math.tau / 68
        egg = lambda wide, high, up, torn=0.0: np.column_stack([wide * np.cos(a), high * np.sin(a)]) * (1 + torn * np.sin(17 * a) + torn * np.sin(29 * a + 1))[:, None] + (0, up)  # noqa: E731
        layers = [(np.array([(-0.95, -1.0), (0.95, -1.0), (0.90, -0.55), (0.62, -0.26), (0.0, -0.20), (-0.62, -0.26), (-0.90, -0.55)]), "6a3a20"), (egg(0.55, 0.63, 0.24), "54301c"), (egg(0.46, 0.53, 0.22, 0.035), "857a68"), (egg(0.36, 0.44, 0.21), "1b1816"), (egg(0.28, 0.38, 0.20), "96705a"),
                  (np.array([(-0.31, 0.11), (-0.31, -0.22), (0.0, -0.36), (0.31, -0.22), (0.31, 0.11), (0.0, 0.05)]), "2e3940"), (_round_rectangle(0.31, 0.14, 0.09, 6) + (0, 0.30), "141517"), (_round_rectangle(0.26, 0.10, 0.07, 6) + (0, 0.30), "3a4c5c"), (np.array([(-0.17, 0.21), (-0.09, 0.21), (0.0, 0.39), (-0.08, 0.39)]), "8ea2ae")]
        return [Part((np.column_stack([x + size * p[:, 0], y + size * p[:, 1], np.full(len(p), 0.00010 + 0.00003 * i)]), _filled(p)), paint(c, rough=0.4, coat=0.5)) for i, (p, c) in enumerate(layers)]

    flat_ = [Part(_field(-0.0395, -0.0175, -0.0120, 0.0140), grey), *person(-0.0285, 0.0010, 0.0108)]
    flat_ += [Part(moved(_field(-0.0415, 0.0415, 0.0165, 0.0225), (0, 0, 0.0001)), red), Part(moved(_words("ARKTIKA STATION", 0.0032, (-0.0100, 0.0195)), (0, 0, 0.0002)), CREAM)]
    flat_.append(Part(moved(join(_words("LEVEL 3", 0.0060, (0.0010, 0.0090)), *(_print(-0.0135, 0.0170, y, h, 31, q) for y, h, q in ((0.0015, 0.0024, 0.85), (-0.0025, 0.0019, 0.6), (-0.0060, 0.0019, 0.75))), _bars(-0.0390, 0.0030, -0.0215, -0.0150, 9)), (0, 0, 0.0001)), PRINT))
    chip = [_case((0.0062, 0.0052, 0.0002), (0.0290, 0.0010, 0.0001), 0.0014, 0.0001)]
    cuts = _lines([[(0.0228, 0.0027), (0.0265, 0.0027), (0.0280, 0.0045), (0.0280, 0.0062)], [(0.0228, -0.0007), (0.0265, -0.0007), (0.0280, -0.0025), (0.0280, -0.0042)], [(0.0352, 0.0027), (0.0315, 0.0027), (0.0300, 0.0045), (0.0300, 0.0062)], [(0.0352, -0.0007), (0.0315, -0.0007), (0.0300, -0.0025), (0.0300, -0.0042)]], 0.0003)
    flat_ += [Part(chip[0], PLATED), Part(moved(cuts, (0, 0, 0.0004)), PIT)]
    model += placed(flat_, (0, 0, 0.0127))
    model.append(Part(_heads([(sx * 0.0420, sy * 0.0250, 0.0137) for sx in (1, -1) for sy in (1, -1)], (0, 0, 1.0), 0.0012, 0.0005), SATIN))
    # A hook that turns, and the band through its eye
    model += [Part(_case((0.0060, 0.0095, 0.0009), (0.0455, 0, 0.0060), 0.002, 0.0004), POLISHED), Part(hw.pipe([(0.0470, -0.0075, 0.0060), (0.0560, -0.0075, 0.0056), (0.0560, 0.0075, 0.0056), (0.0470, 0.0075, 0.0060)], 0.0011, 0.003, 10, 5), POLISHED)]
    clip = placed([spun(line([(0.0, 0.0), (0.0034, 0.0), (0.0036, 0.0010), (0.0030, 0.0040), (0.0040, 0.0060), (0.0040, 0.0085), (0.0, 0.0090)], 0.001, 0.0004), POLISHED, 28)], (0.0560, 0, 0.0052), 0, math.pi / 2)
    model += [*clip, Part(hw.pipe([(0.0640, -0.0058, 0.0040), (0.0700, -0.0058, 0.0036), (0.0700, 0.0058, 0.0036), (0.0640, 0.0058, 0.0040), (0.0640, -0.0058, 0.0040)], 0.0010, 0.002, 10, 4), POLISHED)]
    way = curve([(0.0700, 0.0008, 0.0036), (0.0780, 0.0065, 0.0022), (0.0980, 0.0195, 0.0014), (0.1240, 0.0280, 0.0020), (0.1430, 0.0190, 0.0034), (0.1465, 0.0010, 0.0016), (0.1350, -0.0190, 0.0012), (0.1120, -0.0290, 0.0026), (0.0920, -0.0200, 0.0034), (0.0780, -0.0070, 0.0024), (0.0700, -0.0008, 0.0042)], 90)
    tilt = 0.28 * np.sin(np.linspace(0, 9, 90))
    side = np.cross(np.gradient(way, axis=0), (0, 0, 1.0))
    side = side / np.linalg.norm(side, axis=1, keepdims=True) * np.cos(tilt)[:, None] + np.column_stack([0 * tilt, 0 * tilt, np.sin(tilt)])
    half = np.interp(np.arange(90), (0, 5, 84, 89), (0.0030, 0.0046, 0.0046, 0.0030))[:, None]
    band = np.stack([way + q * half * side + (0, 0, 0.0002 - 0.0004 * abs(q)) for q in np.linspace(-1, 1, 7)], axis=1)
    band[..., 2] = np.maximum(band[..., 2], 0.0006)
    cloth = real("hessian_230", "7d3a1b", rough=0.92, metal=0.0, wide=0.045, bump=1.5)
    model += [skin(band + (0, 0, 0.0005), cloth, False), Part(hw.sheet(band, 0.0009), cloth._replace(lay="grain"))]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    v, f = join(*(_words("ARKTIKA", 0.0042, (x, 0.0)) for x in np.arange(0.030, far[-1] - 0.02, 0.040)), _lines([np.column_stack([np.linspace(0.008, far[-1] - 0.008, 70), np.full(70, q)]) for q in (-0.0036, 0.0036)], 0.0003))
    at = np.column_stack([np.interp(v[:, 0], far, band[:, 3, k]) for k in range(3)])
    off = np.column_stack([np.interp(v[:, 0], far, (half * side)[:, k]) for k in range(3)]) / 0.0046
    model.append(Part((at - v[:, 1:2] * off + (0, 0, 0.0008), f), paint("b3ab98", rough=0.9)))
    return model


def stapler():
    top = upright([(-0.066, 0.030), (-0.056, 0.020), (0.070, 0.026), (0.074, 0.034), (0.066, 0.046), (-0.040, 0.060), (-0.062, 0.050)], 0.0160)
    foot = upright([(-0.070, 0.0), (0.078, 0.0), (0.078, 0.008), (-0.070, 0.010)], 0.0180)
    model = [
        Part(top, RED), Part(foot, GUN), Part(join(upright([(-0.052, 0.014), (0.066, 0.020), (0.070, 0.027), (-0.052, 0.022)], 0.0105), block((0.010, 0.010, 0.0010), (0.064, 0, 0.0085))), SILVER),
        Part(join(moved(cylinder(0.0075, 0.0185, sides=14), (-0.055, 0, 0.026), 0, 0, math.pi / 2), block((0.012, 0.0125, 0.0016), (0.040, 0, 0.0535))), BLACK),
        Part(moved(letters("8", 0.0034), (0.0, 0.0163, 0.040)), WHITE),
    ]
    return model, [Box((0.074, 0.0180, 0.0050), (0.004, 0, 0.0050)), Box((0.068, 0.0165, 0.0200), (0.002, 0, 0.0330))], Hold((-0.004, 0, 0.036), 0.0330, math.pi / 2), _stapler_seen()


def _stapler_seen() -> Model:
    """Cast metal under red enamel that is worn at its nose, over a polished magazine."""
    x = np.concatenate([[-0.0662, -0.0658, -0.0648], np.linspace(-0.0630, 0.0735, 72), [0.0752, 0.0764, 0.0770]])
    high = np.interp(x, *curve([(-0.0662, 0.0400), (-0.0635, 0.0495), (-0.0560, 0.0560), (-0.0400, 0.0595), (-0.0100, 0.0578), (0.0300, 0.0530), (0.0600, 0.0482), (0.0720, 0.0440), (0.0770, 0.0360)], 90).T)
    low = np.interp(x, (-0.0662, -0.0600, -0.0540, 0.0700, 0.0770), (0.0350, 0.0245, 0.0215, 0.0275, 0.0310))
    half = 0.0163 * (1 - 0.42 * np.clip((x - 0.052) / 0.025, 0, 1) ** 3 - 0.34 * np.clip((-0.052 - x) / 0.0142, 0, 1) ** 3)
    a = np.arange(56) * math.tau / 56
    c, s = np.cos(a), np.sin(a)
    middle = low + 0.40 * (high - low)
    y = half[:, None] * np.sign(c) * np.abs(c) ** 0.32
    z = middle[:, None] + np.where(s > 0, (high - middle)[:, None] * np.maximum(s, 0) ** 0.62, (middle - low)[:, None] * -np.maximum(-s, 0) ** 0.25)
    rows = np.stack([np.repeat(x[:, None], 56, axis=1), y, z], axis=2)
    top = skin(np.concatenate([rows[:1] * (1, 0, 0) + (0, 0, middle[0]), rows, rows[-1:] * (1, 0, 0) + (0, 0, middle[-1])]), ENAMEL)
    p = top.mesh[0]
    edge = np.clip((np.abs(p[:, 1]) - 0.0105) / 0.005, 0, 1) * np.clip((p[:, 2] - np.interp(p[:, 0], x, high) + 0.010) / 0.006, 0, 1)
    wear = 0.13 + 0.17 * humps(p, 0.0060, 5) + 0.18 * edge + 0.20 * np.clip((p[:, 0] - 0.060) / 0.012, 0, 1)
    model = toned(top, wear, (ENAMEL, real("Metal038", "4a4d50", rough=0.5, wide=0.1)))
    channel = [(-0.0540, 0.0140), (0.0690, 0.0195), (0.0712, 0.0205), (0.0712, 0.0285), (-0.0540, 0.0240)]
    model += [Part(upright(channel, 0.0106), POLISHED), Part(upright([(-0.0500, 0.0172), (0.0660, 0.0222), (0.0660, 0.0229), (-0.0500, 0.0179)], 0.01065), PIT)]
    model.append(Part(join(*(_heads([(q, s * 0.0106, 0.0205 + 0.042 * (q + 0.01))], (0, s, 0), 0.0016, 0.0008) for q in (-0.030, 0.050) for s in (1, -1))), SATIN))
    model.append(Part(hw.folded([(-0.0065, 0.0095), (-0.0065, 0.0100), (0.0065, 0.0100), (0.0065, 0.0095)], -0.0450, -0.0300, 0.0006), SATIN))
    # The foot: cast, with a plate that bends the staples, on a mat of rubber
    foot = plastic("26272a", 0.40, "Plastic018A", coat=0.2)
    model += [Part(_case((0.0740, 0.0176, 0.0032), (0.004, 0, 0.0052), 0.0125, 0.0012, 0.0010), foot), Part(_case((0.0742, 0.0180, 0.0013), (0.004, 0, 0.0013), 0.0128, 0.0004), SOFT)]
    model.append(Part(_case((0.0098, 0.0092, 0.0005), (0.0640, 0, 0.0088), 0.0025, 0.0003), POLISHED))
    model.append(Part(join(*(block((0.0011, 0.0024, 0.00005), (q, s * 0.0030, 0.00935)) for q in (0.0615, 0.0662) for s in (1, -1))), PIT))
    cheek = [(-0.0665, 0.0080), (-0.0430, 0.0080), (-0.0450, 0.0200), (-0.0500, 0.0310), (-0.0560, 0.0335), (-0.0620, 0.0310), (-0.0655, 0.0220)]
    model.append(Part(join(*(moved(upright([tuple(q) for q in hw.bent([*cheek, cheek[0]], 0.0035, 4)[:-1]], 0.0009), (0, s * 0.0152, 0)) for s in (1, -1))), foot))
    model.append(Part(many(dome(0.0040, 0.0016, 20), [(-0.0555, s * 0.0161, 0.0260) for s in (1, -1)], [(0, s, 0) for s in (1, -1)]), POLISHED))
    # A plate with its maker's name on each side
    plate = [Part(_case((0.0165, 0.0046, 0.0004), (0, 0, 0.0), 0.0020, 0.0002), SATIN), Part(moved(_words("TITAN 8", 0.0050), (0, 0, 0.00045)), PRINT)]
    return model + [Part(_on(mesh, (0.0020, s * 0.01635, 0.0385), (0, s, 0)), colour) for s in (1, -1) for mesh, colour in plate]


def bonsai():
    """Older than the station."""
    pot, soil = paint("2f6d8f", rough=0.18), paint("3a2a1e", rough=1.0)
    bowl = [rounded_block((0.066, 0.046, 0.018), 0.012, (0, 0, 0.026)), rounded_block((0.072, 0.052, 0.004), 0.012, (0, 0, 0.045)), *(block((0.008, 0.008, 0.005), (sx * 0.048, sy * 0.030, 0.005)) for sx in (1, -1) for sy in (1, -1))]
    trunk = tube([(-0.012, 0, 0.044), (0.010, 0.004, 0.074), (-0.010, -0.002, 0.108), (0.002, 0, 0.142), (0, 0, 0.170)], (0.0125, 0.0105, 0.0085, 0.0065, 0.004), 10)
    limbs = [tube([(0.008, 0.003, 0.080), (0.038, 0.020, 0.098), (0.052, 0.026, 0.104)], (0.006, 0.0045, 0.003), 7), tube([(-0.009, 0, 0.106), (-0.036, -0.014, 0.124), (-0.050, -0.016, 0.128)], (0.005, 0.004, 0.003), 7)]
    crowns = [rock((0.034, 0.0335, 0.026), (0, 0, 0.180), 3, 60)]
    pads = [rock((0.036, 0.030, 0.014), (0.054, 0.024, 0.114), 4, 44), rock((0.034, 0.028, 0.013), (-0.052, -0.014, 0.138), 5, 44)]
    moss = [rock((0.020, 0.016, 0.006), (x, y, 0.047), 6 + i, 20) for i, (x, y) in enumerate(((0.040, -0.020), (-0.040, 0.018)))]
    model = [Part(join(*bowl), pot), Part(rounded_block((0.066, 0.046, 0.002), 0.012, (0, 0, 0.0485)), soil), Part(join(trunk, *limbs), WOOD), Part(join(*crowns), LEAVES), Part(join(*pads, *moss), LEAVES_DARK), Part(rock((0.012, 0.010, 0.009), (0.036, 0.024, 0.052), 9, 14), GREY)]
    solids = [Box((0.071, 0.051, 0.0245), (0, 0, 0.0245)), cylinder(0.011, 0.055, (0, 0, 0.104), 10), cylinder(0.0325, 0.018, (0, 0, 0.180), 16)]
    return model, solids, Hold((0, 0, 0.180), 0.0650), _bonsai_seen()


def _bonsai_seen() -> Model:
    """A juniper in a glazed tray: a trunk that turned around itself for a hundred years, moss at its foot, needles in clouds."""
    rng = np.random.default_rng(21)
    glaze = shades("grey_plaster", "2a4454", "182a35", 8, (0.10, 0.20), wide=0.14, bump=0.4, coat=0.9)
    levels = [(0.0090, 0.0050), (0.0084, 0.0040), (0.0076, 0.0044), (0.0060, 0.0072), (0.0040, 0.0140), (0.0030, 0.0220), (0.0034, 0.0300), (0.0046, 0.0360), (0.0050, 0.0392), (0.0030, 0.0402), (0.0004, 0.0410), (0.0, 0.0424), (0.0, 0.0464), (0.0006, 0.0482), (0.0020, 0.0490), (0.0040, 0.0488), (0.0052, 0.0478), (0.0056, 0.0440)]
    rows = np.array([np.column_stack([_round_rectangle(0.0720 - q, 0.0520 - q, 0.0200 - q, 9), np.full(40, z)]) for q, z in levels])
    rows = _dense(np.concatenate([np.linspace(a, b, 3, endpoint=False) for a, b in zip(rows, rows[1:])] + [rows[-1:]]), 0.0030)
    pot = skin(rows, glaze[0])
    p = pot.mesh[0]
    thin = 0.42 + 0.30 * humps(p * (1, 1, 0.4), 0.018, 4) - 0.30 * np.exp(-(((p[:, 2] - 0.0486) / 0.0022) ** 2)) + 0.35 * np.exp(-(((p[:, 2] - 0.0385) / 0.0035) ** 2))
    model = toned(pot, thin, [real("grey_plaster", "354a55", rough=0.14, wide=0.14, bump=0.4, coat=0.9), *glaze])
    feet = [moved(_case((0.0100, 0.0080, 0.0030), (0, 0, 0), 0.0030, 0.0012, -0.0015), (sx * 0.0450, sy * 0.0290, 0.0030)) for sx in (1, -1) for sy in (1, -1)]
    model.append(Part(join(*feet), real("grey_plaster", "5b4a3c", rough=0.8, wide=0.1, lay="grain")))
    # Earth, with moss on it and stones
    x, y = np.meshgrid(np.linspace(-0.0665, 0.0665, 64), np.linspace(-0.0465, 0.0465, 46))
    q = np.column_stack([x.ravel(), y.ravel(), 0 * x.ravel()])
    keep = np.maximum((np.abs(q[:, 0]) - 0.052) / 0.0145, 0) ** 2 + np.maximum((np.abs(q[:, 1]) - 0.032) / 0.0145, 0) ** 2 < 1.02
    hill = 0.0452 + 0.0060 * np.exp(-((q[:, 0] + 0.010) ** 2 + q[:, 1] ** 2) / 0.030**2) + 0.0011 * humps(q, 0.020, 2)
    green = np.clip(1.4 * humps(q, 0.030, 9, 2) + 0.35 + 0.9 * np.exp(-((q[:, 0] + 0.012) ** 2 + q[:, 1] ** 2) / 0.022**2), 0, 1)
    ground = np.column_stack([q[:, :2], hill + 0.0024 * green ** 0.6 + 0.0006 * green * humps(q, 0.0035, 4, 2)])
    f = net(ground.reshape(46, 64, 3))[1]
    f = f[keep[f].all(axis=1)]
    moss = green[f].mean(axis=1) > 0.30
    model += laid(as_skin((ground, f[~moss])), real("coral_gravel", "4d3d2f", rough=1.0, wide=0.16)) + laid(as_skin((ground, f[moss])), real("lichen_rock", "343f22", rough=1.0, wide=0.10))
    tufts = ground[(green > 0.45) & keep]
    tufts = tufts[rng.integers(len(tufts), size=1500)] + rng.normal(0, 0.0009, (1500, 3)) * (1, 1, 0)
    lean = rng.normal(0, 0.45, (1500, 3)) + (0, 0, 1.0)
    for k, colour in enumerate(("414f29", "525f32", "303d1e")):
        model.append(Part(blades(tufts[k::3], lean[k::3], rng.uniform(0.0010, 0.0024, 500), rng, 0.00022), paint(colour, rough=0.95)))
    for at, size, seed in (((0.0420, 0.0220, 0.0500), 0.0110, 3), ((0.0520, 0.0110, 0.0480), 0.0055, 5), ((-0.0500, -0.0220, 0.0480), 0.0060, 8)):
        model += placed(scan("moon_rock_02", (None, None, 1.5 * size), 90 * seed, back=False, tint="6e6a62") if scanned(scan("moon_rock_02")) else [], np.subtract(at, (0, 0, 0.7 * size)))
    # The trunk, which splits near its foot into roots, and its limbs
    bark, old = real("bark_brown_02", "5e4a38", rough=0.95, wide=0.10, bump=1.6), real("bark_brown_02", "8b7d6a", rough=0.9, wide=0.10, bump=1.6)
    lines = [([(-0.0140, 0.0010, 0.0430), (-0.0110, 0.0010, 0.0540), (0.0040, 0.0040, 0.0700), (0.0120, 0.0040, 0.0830), (0.0040, 0.0000, 0.0980), (-0.0090, -0.0030, 0.1100), (-0.0070, -0.0010, 0.1260), (0.0020, 0.0010, 0.1400), (0.0010, 0.0, 0.1560), (0.0, 0.0, 0.1760)], (0.0170, 0.0125, 0.0108, 0.0100, 0.0090, 0.0080, 0.0070, 0.0058, 0.0042, 0.0022), 90, 30)]
    lines += [([(0.0090, 0.0030, 0.0800), (0.0240, 0.0110, 0.0900), (0.0400, 0.0200, 0.1010), (0.0540, 0.0250, 0.1060), (0.0700, 0.0270, 0.1090)], (0.0060, 0.0048, 0.0036, 0.0024, 0.0012), 40, 18), ([(-0.0060, -0.0020, 0.1070), (-0.0200, -0.0080, 0.1150), (-0.0360, -0.0130, 0.1260), (-0.0520, -0.0150, 0.1320), (-0.0680, -0.0140, 0.1350)], (0.0054, 0.0043, 0.0033, 0.0022, 0.0012), 40, 18)]
    lines += [([(-0.0125, 0.0010, 0.0530), (-0.0125 + 0.013 * math.cos(b), 0.013 * math.sin(b), 0.0500), (-0.0125 + 0.024 * math.cos(b + 0.2), 0.022 * math.sin(b + 0.2), 0.0470), (-0.0125 + 0.034 * math.cos(b + 0.1), 0.030 * math.sin(b + 0.1), 0.0440)], (0.0075, 0.0052, 0.0034, 0.0016), 18, 12) for b in (0.3, 1.5, 2.6, 3.7, 5.2)]
    lines += [([(0.0010, 0.0, 0.1500), (0.6 * dx, 0.6 * dy, 0.1580 + dz), (dx, dy, 0.1680 + dz)], (0.0030, 0.0020, 0.0010), 14, 10) for dx, dy, dz in ((0.020, 0.008, 0.004), (-0.018, 0.010, 0.006), (0.004, -0.021, 0.002), (-0.012, -0.014, 0.010), (0.010, 0.019, 0.008))]
    for points, thick, count, sides in lines:
        path = curve(points, count)
        r = np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(thick)), thick)
        a, t = np.arange(sides) * math.tau / sides, np.linspace(0, 1, count)
        way = np.gradient(path, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        one = np.cross(way, (0.31, 0.93, 0.2))
        one /= np.linalg.norm(one, axis=1, keepdims=True)
        two = np.cross(way, one)
        turn = a[None] + 3.6 * t[:, None]  # it is twisted
        rib = r[:, None] * (1 + 0.16 * np.sin(3 * turn + 0.6) + 0.08 * np.sin(7 * turn + 5 * t[:, None]))
        rows = path[:, None] + (rib * np.cos(a))[..., None] * one[:, None] + (rib * np.sin(a))[..., None] * two[:, None]
        rows = rows + (0.10 * r[:, None] * humps(rows.reshape(-1, 3), 0.0060, 12, 3).reshape(count, sides))[..., None] * (rows - path[:, None]) / rib[..., None]
        wood = skin(np.concatenate([rows, path[-1:, None] + 0 * rows[:1]]), bark)
        model += toned(wood, 0.32 + 0.5 * humps(wood.mesh[0] * (1, 1, 0.35), 0.010, 6), (bark, old)) if sides == 30 else [wood]
    # Clouds of needles over dark hearts
    needles = [], [], []
    for at, radii, some, seed in (((0.0, 0.0, 0.1760), (0.0275, 0.0270, 0.0190), 420, 2), ((0.0540, 0.0240, 0.1105), (0.0300, 0.0240, 0.0085), 270, 5), ((-0.0520, -0.0140, 0.1345), (0.0280, 0.0220, 0.0080), 250, 8), ((0.0300, 0.0140, 0.0985), (0.0130, 0.0110, 0.0050), 70, 11)):
        v, f = ellipsoid(radii, (0, 0, 0), 16, 30)
        v = v * (0.86 + 0.20 * humps(v, 0.012, seed))[:, None]
        model.append(Part(moved((v, f), at), paint("1c2814", rough=1.0)))
        n = rng.normal(size=(some, 3))
        n[:, 2] = np.where(n[:, 2] < 0, 0.35 * n[:, 2], n[:, 2])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        lump = 1 + 0.20 * humps(n * radii, 0.012, seed)
        tips = n * np.array(radii) * lump[:, None] * 0.93 + at
        out = n / np.array(radii)
        out = out / np.linalg.norm(out, axis=1, keepdims=True) + (0, 0, 0.45)
        for k in range(3):
            base, way = np.repeat(tips[k::3], 13, axis=0), np.repeat(out[k::3], 13, axis=0) + rng.normal(0, 0.62, (13 * len(tips[k::3]), 3))
            needles[k].append(blades(base, way, rng.uniform(0.0040, 0.0072, len(base)), rng, 0.00034))
    return model + [Part(join(*some), paint(colour, rough=0.75)) for some, colour in zip(needles, ("38492a", "4a5c36", "293820"))]


def ice_saw():
    """A chain saw with a long blade for frozen water."""
    body = [rounded_block((0.076, 0.040, 0.040), 0.012, (-0.030, 0, 0.044)), rounded_block((0.040, 0.034, 0.018), 0.010, (-0.040, 0, 0.088))]
    grip = tube([(-0.104, 0, 0.030), (-0.150, 0, 0.032), (-0.164, 0, 0.058), (-0.146, 0, 0.084), (-0.100, 0, 0.082)], 0.0105, 10)
    bar, bars = _handle(0.048, 0.098, 0.146)
    outline = [(0.040, 0.026), (0.206, 0.028), (0.226, 0.036), (0.234, 0.050), (0.226, 0.064), (0.206, 0.072), (0.040, 0.074)]
    blade = upright(outline, 0.0035)
    teeth = [upright([(x, 0.070), (x + 0.008, 0.070), (x + 0.007, 0.080)], 0.0045) for x in np.arange(0.050, 0.212, 0.015)] + [upright([(x, 0.030), (x + 0.001, 0.020), (x + 0.008, 0.030)], 0.0045) for x in np.arange(0.050, 0.212, 0.015)]
    model = [
        Part(join(*body), ORANGE), Part(join(grip, bar, block((0.012, 0.044, 0.024), (0.040, 0, 0.056))), BLACK), Part(blade, SILVER), Part(join(*teeth), GUN),
        Part(join(*(block((0.014, 0.0408, 0.0018), (-0.076 + 0.0, 0, 0.030 + 0.008 * i)) for i in range(4)), moved(cylinder(0.013, 0.0418, sides=16), (-0.034, 0, 0.044), 0, 0, math.pi / 2)), GUN),
        Part(rock((0.030, 0.012, 0.006), (0.150, 0, 0.081), 3, 18), SNOW), Part(moved(letters("P8", 0.0045), (-0.004, 0.0405, 0.050)), WHITE),
    ]
    solids = [Box((0.077, 0.041, 0.043), (-0.030, 0, 0.0445)), Box((0.040, 0.034, 0.012), (-0.040, 0, 0.096)), Box((0.100, 0.006, 0.026), (0.134, 0, 0.050)), Box((0.030, 0.011, 0.030), (-0.136, 0, 0.056)), *bars]
    return model, [*solids], Hold((0, 0, 0.146), 0.016, math.pi / 2), _saw_seen()


def _saw_seen() -> Model:
    """A chain saw whose chain is made for ice, with crumbs of its last cut."""
    orange, dark, rubber = real("used_lacquer", "834220", rough=0.44, wide=0.22, lay="grain", bump=1.4), real("Metal038", "35383b", rough=0.6, wide=0.12, lay="grain", metal=0.5), plastic("1d1d1e", 0.75)
    left, right = (lambda mesh, x, z, y, s=s: _on(mesh, (x, s * y, z), (0, s, 0)) for s in (1.0, -1.0))
    model = [Part(_case((0.0740, 0.0380, 0.0175), (-0.0300, 0, 0.0190), 0.0140, 0.0030), dark), Part(join(*(_case((0.0100, 0.0060, 0.0012), (x, s * 0.0240, 0.0012), 0.003, 0.0004) for x in (-0.080, 0.020) for s in (1, -1))), SOFT), Part(_case((0.0750, 0.0385, 0.0215), (-0.0300, 0, 0.0590), 0.0150, 0.0070, 0.0020), orange), Part(_case((0.0735, 0.0375, 0.0040), (-0.0300, 0, 0.0365), 0.0140, 0.0005), PIT)]
    model += [Part(_case((0.0420, 0.0345, 0.0130), (-0.0400, 0, 0.0915), 0.0120, 0.0060, 0.0030), orange), Part(_case((0.0425, 0.0350, 0.0012), (-0.0400, 0, 0.0792), 0.0120, 0.0004), PIT)]
    model += [Part(join(*(_case((0.0130, 0.0012, 0.0006), (-0.0620 + 0.0, 0.0210 - 0.0070 * i, 0.1046), 0.0008, 0.0003) for i in range(7))), PIT), Part(join(*(moved(cylinder(0.0042, 0.0014, sides=24), (-0.0180, s * 0.0200, 0.1050)) for s in (1, -1))), SATIN)]
    # On the left the cover of its fan, with the grip of the cord
    fan = [Part(moved(spun(line([(0.0330, 0.0), (0.0330, 0.0030), (0.0315, 0.0048), (0.0140, 0.0060), (0.0128, 0.0066), (0.0, 0.0066)], 0.003, 0.0008), orange, 64).mesh, (0, 0, 0)), orange._replace(lay="own"))]
    a = np.arange(16) * math.tau / 16
    fan.append(Part(join(*(moved(moved(block((0.0072, 0.0012, 0.0003)), (0.0225, 0, 0.0055), 0, 0.075), (0, 0, 0), t) for t in a)), PIT))
    model += placed(fan, (-0.0460, 0.0365, 0.0500), 0, 0, -math.pi / 2)
    model += [Part(left(_case((0.0110, 0.0040, 0.0032), (0, 0, 0), 0.0036, 0.0016), 0.0060, 0.0745, 0.0405), rubber), Part(_heads([(-0.0460 + 0.0280 * math.cos(t), 0.0405, 0.0500 + 0.0280 * math.sin(t)) for t in (0.8, 2.4, 3.9, 5.5)], (0, 1.0, 0), 0.0022, 0.0010), SATIN)]
    # On the right the cover of the clutch, below which the chain goes, with two nuts
    model += [Part(right(_case((0.0440, 0.0240, 0.0030), (0, 0, 0), 0.0100, 0.0018), 0.0000, 0.0480, 0.0385), dark), Part(join(*(right(hw.nut(0.0062, 0.0050), x, 0.0480, 0.0414) for x in (0.0080, 0.0280))), SATIN)]
    name = [_words("POLAR", 0.0085, (0.0, 0.0), 0.2)]
    model += [Part(left(name[0], 0.0080, 0.0560, 0.0386), CREAM), Part(right(_words("P8", 0.0130, thick=0.2), -0.0680, 0.0580, 0.0386), CREAM), Part(left(_words("40 CM", 0.0040), 0.0100, 0.0455, 0.0386), CREAM)]
    model.append(Part(join(*(moved(cylinder(0.0085, 0.0030, sides=32), (x, 0.0380, 0.0185), 0, 0, math.pi / 2) for x in (0.0180, -0.0020))), rubber))
    model.append(Part(join(*(left(_case((0.0070, 0.0010, 0.0012), (0, 0, 0), 0.0008, 0.0004), x, 0.0185, 0.0410) for x in (0.0180, -0.0020))), SHELL))
    # Its bar: steel with holes, a groove, and a nose with a wheel; and the chain that runs around it
    outline = hw.bent([(0.0300, 0.0290), (0.2060, 0.0310), (0.2240, 0.0375), (0.2310, 0.0500), (0.2240, 0.0625), (0.2060, 0.0690), (0.0300, 0.0710)], 0.016, 8)
    steel = real("Metal009", "a3a7a9", rough=0.46, wide=0.16, lay="grain", metal=0.65)
    bar_ = upright([tuple(p) for p in outline], 0.0020)
    model += [Part(bar_, steel), Part(join(*(right(moved(cylinder(r, 0.00005, sides=24)), x, 0.0500, 0.00205) for x, r in ((0.0600, 0.0040), (0.2150, 0.0022))), *(left(moved(cylinder(r, 0.00005, sides=24)), x, 0.0500, 0.00205) for x, r in ((0.0600, 0.0040), (0.2150, 0.0022)))), PIT)]
    model += [Part(put_(_words("ICE MASTER 40", 0.0105, thick=0.17), 0.1350, 0.0500, 0.0021), paint("6a2018", rough=0.5)) for put_ in (left, right)]
    model.append(Part(join(*(put_(_lines([[(-0.052, y), (0.052, y)]], 0.0007), 0.1350, 0.0500, 0.0021) for put_ in (left, right) for y in (-0.0095, 0.0095))), paint("6a2018", rough=0.5)))
    path = hw.finer(outline, 0.0004)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    pitch, plates, cutters, rivets = 0.0078, [], [], []
    for k, s in enumerate(np.arange(0.004, far[-1] - 0.004, pitch)):
        x, z = (np.interp(s, far, path[:, i]) for i in (0, 1))
        x1, z1 = (np.interp(min(s + 0.001, far[-1]), far, path[:, i]) for i in (0, 1))
        turn = math.atan2(z1 - z, x1 - x)
        place = lambda mesh, y=0.0: moved(moved(mesh, (0, 0, -0.0022), math.pi, 0, math.pi), (x, y, z), 0, -turn)  # noqa: E731
        link = _round_rectangle(0.0046, 0.0019, 0.0018, 3)
        for side in (1, -1):
            plates.append(place(upright([tuple(p) for p in link], 0.0005), side * 0.0027))
            rivets += [place(moved(cylinder(0.0009, 0.0002, sides=8), (q, 0, 0), 0, 0, math.pi / 2), side * 0.0034) for q in (-0.0026, 0.0026)]
        if k % 2 == 0:
            tooth = [(-0.0042, 0.0), (0.0036, 0.0), (0.0038, 0.0044), (0.0012, 0.0040), (0.0000, 0.0020), (-0.0014, 0.0022), (-0.0028, 0.0036), (-0.0040, 0.0030)]
            cutters.append(place(upright(tooth, 0.0011), (0.0024 if k % 4 else -0.0024)))
    model += [Part(join(*plates), real("Metal028", "4c4f52", rough=0.42, wide=0.05, lay="grain", metal=0.8)), Part(join(*cutters), SATIN), Part(join(*rivets), POLISHED)]
    # Spikes at its front, that hold it against the ice
    spikes = [(0.0, -0.0170), (0.0085, -0.0135), (0.0020, -0.0100), (0.0020, -0.0050), (0.0105, 0.0), (0.0020, 0.0050), (0.0020, 0.0100), (0.0085, 0.0135), (0.0, 0.0170)]
    model.append(Part(join(*(moved(upright(spikes, 0.0009), (0.0440, y, 0.0480)) for y in (0.0140, -0.0140))), SATIN))
    # The grip behind, with its trigger, and the bow in front
    path = curve([(-0.0980, 0, 0.0260), (-0.1200, 0, 0.0245), (-0.1420, 0, 0.0270), (-0.1580, 0, 0.0400), (-0.1625, 0, 0.0570), (-0.1540, 0, 0.0740), (-0.1370, 0, 0.0850), (-0.1180, 0, 0.0890), (-0.0980, 0, 0.0890)], 60)
    t = np.linspace(0, 1, 60)
    model.append(limb(path, np.interp(t, (0, 0.15, 0.35, 0.5, 0.65, 0.85, 1), (0.0085, 0.0040, 0.0038, 0.0050, 0.0080, 0.0088, 0.0125)), np.interp(t, (0, 0.15, 0.35, 0.5, 0.65, 0.85, 1), (0.0200, 0.0165, 0.0160, 0.0130, 0.0100, 0.0105, 0.0165)), rubber, 32))
    model += [Part(upright(hw.bent([(-0.1330, 0.0780), (-0.1130, 0.0800), (-0.1140, 0.0640), (-0.1190, 0.0600), (-0.1220, 0.0700), (-0.1330, 0.0780)], 0.0030, 4)[:-1], 0.0042), plastic("84451f", 0.5, "Plastic018A")), Part(moved(_case((0.0130, 0.0040, 0.0026), (0, 0, 0), 0.0036, 0.0016), (-0.1240, 0, 0.0990), 0, 0.10), SHELL)]
    model += _carrier(0.0480, 0.0900, 0.1460, rubber, 0.0300, 0.0058)
    model.append(Part(join(*(_case((0.0110, 0.0130, 0.0040), (x, 0, 0.1040 - (0.026 if x > 0 else 0.0)), 0.004, 0.0015) for x in (-0.0480, 0.0420))), rubber))
    shield = np.array([[(0.0585 + 0.0060 * math.sin(3.0 * v) + 0.0025 * abs(u), 0.0300 * u * (1 - 0.18 * v), 0.0800 + 0.0560 * v) for u in np.linspace(-1, 1, 13)] for v in np.linspace(0, 1, 12)])
    rim = np.vstack([shield[0], shield[1:-1, -1], shield[-1, ::-1], shield[-2::-1, 0]])
    model.append(Part(join(hw.sheet(shield, 0.0026), tube(rim, 0.0021, 10), *(tube(shield[1:-1, k] + (0.0010, 0, 0), 0.0016, 8) for k in (2, 4, 8, 10))), rubber))
    flake = [np.array([(0, 0), (0, 0.0075)]), np.array([(-0.0022, 0.0068), (0, 0.0045), (0.0022, 0.0068)])]
    spin = lambda p, b: np.column_stack([p[:, 0] * math.cos(b) - p[:, 1] * math.sin(b), p[:, 0] * math.sin(b) + p[:, 1] * math.cos(b)])  # noqa: E731
    model.append(Part(_on(_lines([spin(p, b) for p in flake for b in np.arange(6) * math.pi / 3], 0.0009), (0.0663, 0, 0.1090), (1.0, 0, 0)), CREAM))
    # Screws along its seams, and a plate that says what it is
    model.append(Part(_heads([(x, s * y, z) for s in (1, -1) for x, z, y in ((-0.0900, 0.0270, 0.0381), (-0.0900, 0.0700, 0.0383), (0.0300 if s > 0 else 0.0370, 0.0270 if s > 0 else 0.0310, 0.0381 if s > 0 else 0.0414), (0.0300 if s > 0 else -0.0370, 0.0700 if s > 0 else 0.0650, 0.0383 if s > 0 else 0.0414))], [(0, s, 0) for s in (1.0, -1.0) for _ in range(4)], 0.0026, 0.0012), SATIN))
    plate = _raised((LABEL, _field(-0.0160, 0.0160, -0.0075, 0.0075)), (PRINT, _words("POLAR P8", 0.0036, (-0.0035, 0.0040)), _print(-0.0140, 0.0140, -0.0012, 0.0016, 2, 0.9), _bars(-0.0140, 0.0060, -0.0060, -0.0030, 5)))
    model += [Part(right(mesh, -0.0660, 0.0190, 0.0381), colour) for mesh, colour in plate]
    # Crumbs of ice from its last cut
    rng = np.random.default_rng(6)
    crumbs = np.column_stack([rng.uniform(0.050, 0.200, 60), rng.choice((-0.0024, 0.0024), 60), rng.uniform(0.0330, 0.0670, 60)])
    return model + [Part(many(rock((1.0, 1.0, 1.0), seed=2, count=12), crumbs, size=rng.uniform(0.0003, 0.0011, 60)), real("Snow010A", "bcc3c8", rough=0.85, wide=0.3))]


def flamethrower():
    """Against ice on the doors, they said."""
    bottle = moved(full([(0.030, 0.0), (0.044, 0.014), (0.046, 0.030), (0.046, 0.140), (0.040, 0.158), (0.016, 0.170)], True, 28), (-0.150, 0, 0.048), 0, math.pi / 2)
    barrel = moved(cylinder(0.0135, 0.110, sides=16), (0.110, 0, 0.092), 0, math.pi / 2)
    sleeve = moved(cylinder(0.022, 0.050, sides=18), (0.120, 0, 0.092), 0, math.pi / 2)
    holes = [moved(cylinder(0.0055, 0.0225, sides=8), (x, 0, 0.092), 0, 0, math.pi / 2) for x in (0.086, 0.108, 0.130, 0.152)]
    mouth = moved(cylinder(0.016, 0.014, sides=18, top_radius=0.026), (0.224, 0, 0.092), 0, math.pi / 2)
    body = rounded_block((0.062, 0.023, 0.026), 0.008, (-0.030, 0, 0.100))
    foot = [block((0.010, 0.036, 0.004), (0.130, 0, 0.004)), tube([(0.130, 0, 0.006), (0.130, 0, 0.074)], 0.006, 8), block((0.012, 0.050, 0.004), (-0.060, 0, 0.004))]
    bar, bars = _handle(0.052, 0.120, 0.170)
    hose = tube([(0.022, 0, 0.048), (0.050, 0.012, 0.046), (0.052, 0.018, 0.070), (0.020, 0.020, 0.086)], 0.0065, 8)
    model = [
        Part(join(body, bar, holes[0], *holes[1:], *foot), GUN), Part(bottle, RED), Part(moved(cylinder(0.0466, 0.012, sides=28), (-0.066, 0, 0.048), 0, math.pi / 2), WHITE),
        Part(join(barrel, mouth), STEEL), Part(sleeve, paint("7c868e", rough=0.45, metal=0.3)), Part(hose, RUBBER),
        Part(moved(cylinder(0.0075, 0.013, sides=10, top_radius=0.001), (0.250, 0, 0.092), 0, math.pi / 2), FLAME), Part(moved(disc(0.013, (0, 0, 0), 14), (-0.030, 0.0235, 0.106)), WHITE),
        Part(tube([(0.140, 0.012, 0.068), (0.225, 0.012, 0.066), (0.236, 0.006, 0.076)], 0.003, 6), GOLD),
    ]
    solids = [Box((0.082, 0.045, 0.045), (-0.068, 0, 0.0475)), Box((0.062, 0.023, 0.020), (-0.030, 0, 0.110)), Box((0.120, 0.021, 0.021), (0.118, 0, 0.092)), Box((0.010, 0.036, 0.037), (0.130, 0, 0.037)), *bars]
    return model, solids, Hold((0, 0, 0.170), 0.016, math.pi / 2), _thrower_seen()


def _holed(radius: float, x0: float, x1: float, count: int, hole: float, thick=0.0010) -> Mesh:
    """A tube along x of sheet metal with rows of round holes, each row between those of the next."""
    rows, n = max(round((x1 - x0) * count / (math.tau * radius)), 1), 20
    wide, long = math.tau / count, (x1 - x0) / rows
    a = (np.arange(n) + 0.5) * math.tau / n
    square = np.column_stack([np.cos(a), np.sin(a)])
    square = square / np.abs(square).max(axis=1, keepdims=True) / 2
    cells = []
    for r, sign in ((radius, 1), (radius - thick, -1)):
        for i in range(rows):
            for j in range(count):
                middle = np.array([(j + 0.5 * (i % 2)) * wide, x0 + (i + 0.5) * long])
                rings = [middle + square * (wide, long), middle + hole * np.column_stack([np.cos(a), np.sin(a)]) * (1 / radius, 1.0)]
                p = np.stack([np.stack([q[:, 1], r_ * np.cos(q[:, 0]), r_ * np.sin(q[:, 0])], axis=1) for q, r_ in ((rings[0], r), (rings[1], r), (rings[1], radius - thick / 2))])
                cells.append(net(p[:, ::-1] if sign < 0 else p, True))
    return join(*cells)


def _thrower_seen() -> Model:
    """A burner against ice that somebody at the station has put together: a bottle, a valve, a tube that has often been red hot."""
    red = ENAMEL._replace(wide=0.24)
    bottle = line([(0.0, 0.0030), (0.0200, 0.0024), (0.0290, 0.0), (0.0310, 0.0), (0.0350, 0.0030), *map(tuple, curve([(0.0400, 0.0070), (0.0438, 0.0130), (0.0457, 0.0215), (0.0460, 0.0300)], 8)), (0.0460, 0.1380), *map(tuple, curve([(0.0452, 0.1460), (0.0420, 0.1550), (0.0350, 0.1625), (0.0240, 0.1672), (0.0170, 0.1684)], 9)), (0.0160, 0.1690), (0.0160, 0.1720), (0.0, 0.1720)], 0.006, 0.0006)
    steel = spun(bottle, red, 96, lambda a, r, z: 0.0008 * np.exp(-(((z - 0.0840) / 0.0014) ** 2)))
    p = steel.mesh[0]
    wear = 0.17 + 0.30 * humps(p, 0.0060, 3, 4) + 0.14 * np.clip((0.020 - p[:, 2]) / 0.012, 0, 1) + 0.12 * np.clip((p[:, 2] - 0.150) / 0.012, 0, 1)
    model = placed(toned(steel, wear, (red, real("Metal038", "3a3634", rough=0.6, wide=0.1))), (-0.1500, 0, 0.0480), 0, math.pi / 2)
    band = _raised((real("Paper003", "b9b5a6", rough=0.5, wide=0.2, lay="grain", coat=0.2), _field(-0.0620, 0.0620, -0.0170, 0.0170, 40)), (paint("7f2620", rough=0.5), _field(-0.0620, 0.0620, 0.0120, 0.0170, 40)), (PRINT, _words("PROPANE", 0.0110, (-0.0140, 0.0005), 0.19), _words("KEEP AWAY FROM ICE", 0.0034, (-0.0140, -0.0075)), *(_print(0.0250, 0.0580, 0.0070 - 0.0035 * i, 0.0018, i, 0.9) for i in range(6))))
    model += placed(_stuck(band, [(0.0463, 0.0), (0.0463, 0.1200)], math.pi / 2 + 0.25, 0.0560), (-0.1500, 0, 0.0480), 0, math.pi / 2)
    # Its valve, a hose, and the body on top, held by two straps
    model += placed([spun(line([(0.0110, 0.0), (0.0110, 0.0100), (0.0095, 0.0112), (0.0070, 0.0116), (0.0070, 0.0180), (0.0, 0.0180)], 0.002, 0.0004), BRASSY, 36), Part(cylinder(0.0125, 0.0035, (0, 0, 0.0060), 6), BRASSY)], (0.0200, 0, 0.0480), 0, math.pi / 2)
    wheel = [Part(join(ring(0.0110, 0.0022, (0, 0, 0.0170), 40, 10), *(tube([(0.0, 0, 0.0170), (0.0105 * math.cos(b), 0.0105 * math.sin(b), 0.0170)], 0.0015, 8) for b in np.arange(4) * math.pi / 2), cylinder(0.0030, 0.0045, (0, 0, 0.0145), 16)), plastic("84241c", 0.5, "Plastic018A"))]
    model += placed(wheel, (0.0300, 0.0, 0.0480), 0, 0, math.pi / 2)
    way = hw.hanging([(0.0360, 0, 0.0480), (0.0480, 0.0020, 0.0470), (0.0590, 0.0090, 0.0540), (0.0580, 0.0160, 0.0700), (0.0420, 0.0210, 0.0840), (0.0250, 0.0225, 0.0880)], 9)
    model.append(Part(tube(way, 0.0058, 16), SOFT))
    for at, to in ((way[0], way[3]), (way[-1], way[-4])):
        model += [Part(moved(mesh, (0, 0, 0)), c) for mesh, c in [Part(hw.put(cylinder(0.0070, 0.0055, (0, 0, 0.0050), 20), at, np.subtract(to, at)), SATIN), Part(hw.put(cylinder(0.0078, 0.0022, (0, 0, 0.0010), 6), at, np.subtract(to, at)), BRASSY)]]
    body = real("PaintedMetal001", "2c2f32", rough=0.5, wide=0.4, lay="grain")
    model += [Part(_case((0.0620, 0.0112, 0.0190), (-0.0300, 0.0116, 0.1070), 0.0060, 0.0018), body), Part(_case((0.0620, 0.0112, 0.0190), (-0.0300, -0.0116, 0.1070), 0.0060, 0.0018), body), Part(_case((0.0612, 0.0200, 0.0184), (-0.0300, 0, 0.1070), 0.0060, 0.0010), PIT)]
    model.append(Part(_heads([(x, s * 0.0228, z) for x in (-0.0830, 0.0230) for z in (0.0940, 0.1200) for s in (1, -1)], [(0, s, 0) for _ in range(4) for s in (1, -1)], 0.0026, 0.0010), SATIN))
    for x in (-0.1180, -0.0080):
        b = np.arange(72) * math.tau / 72
        loop = 0.0471 * np.column_stack([np.cos(b), np.sin(b)]) + (0, 0.0480)
        if x > -0.10:  # it goes over the body as well
            loop = np.vstack([loop, _round_rectangle(0.0236, 0.0196, 0.0055, 4) + (0, 0.1070)])
            loop = loop[ConvexHull(loop).vertices]
        loop = hw.finer(np.vstack([loop, loop[:1]]), 0.004)
        model.append(Part(hw.sheet(np.stack([np.column_stack([np.full(len(loop), x + q), loop]) for q in (-0.0055, 0.0055)]), 0.0010), SATIN))
        model.append(Part(_heads([(x, 0.0, 0.1272 if x > -0.10 else 0.0957)], (0, 0, 1.0), 0.0034, 0.0020), POLISHED))
    model += placed(dial(0.0125, 0.35, BRASSY, 4), (-0.0480, 0.0230, 0.1080))
    model.append(Part(_on(cylinder(0.0118, 0.0002, sides=36), (-0.0480, 0.0274, 0.1080), (0, 1.0, 0)), GLASSY))
    model += [Part(_on(_words("BAR", 0.0040), (-0.0230, 0.0229, 0.1150), (0, 1.0, 0)), CREAM), Part(_on(_words("ICE OFF", 0.0095, thick=0.19), (-0.0520, -0.0229, 0.1080), (0, -1.0, 0)), CREAM)]
    knob = spun(line([(0.0085, 0.0), (0.0085, 0.0070), (0.0075, 0.0082), (0.0, 0.0082)], 0.002, 0.0005), plastic("84241c", 0.5, "Plastic018A"), 40, lambda a, r, z: -0.0009 * (np.cos(12 * a) > 0.3) * ((r > 0.0080) & (z > 0.0004)))
    model += placed([knob], (0.0050, 0.0228, 0.1080), 0, 0, -math.pi / 2)
    # The barrel: blue and straw where it gets hot, black at its mouth. A sleeve with holes keeps fingers from it
    tones = np.array([[int(c[i : i + 2], 16) for i in (0, 2, 4)] + [q] for c, q in (("86898b", 32), ("877f70", 32), ("80694c", 32), ("66504c", 34), ("4a4c5e", 34), ("4b545b", 40), ("383635", 55), ("1b1918", 80))])
    hot = [real("Metal009", "%02x%02x%02x" % tuple(round(c) for c in tone[:3]), rough=float(tone[3]) / 100, wide=0.08) for tone in np.stack([np.interp(np.linspace(0, 7, 15), np.arange(8), column) for column in tones.T], axis=1)]
    pipe = line([(0.0120, 0.0300), (0.0135, 0.0300), (0.0135, 0.2040), (0.0142, 0.2060), (0.0160, 0.2090), (0.0205, 0.2230), (0.0250, 0.2360), (0.0258, 0.2380), (0.0254, 0.2388), (0.0246, 0.2380), (0.0200, 0.2240), (0.0150, 0.2100), (0.0118, 0.2060), (0.0118, 0.1700), (0.0, 0.1700)], 0.0035, 0.0006)
    tube_ = spun(pipe, hot[0], 72)
    p = tube_.mesh[0]
    inside = np.arange(len(p)) // 73 > np.hypot(p[:, 0], p[:, 1]).argmax() // 73
    heat = np.interp(p[:, 2], (0.03, 0.150, 0.170, 0.186, 0.200, 0.214, 0.226, 0.240), (0.02, 0.06, 0.20, 0.34, 0.50, 0.62, 0.74, 0.93)) + 0.05 * humps(p, 0.022, 7) + 1.0 * inside
    model += placed(toned(tube_, np.clip(heat, 0, 1), hot), (0, 0, 0.0920), 0, math.pi / 2)
    model.append(Part(moved(_holed(0.0215, 0.0720, 0.1660, 12, 0.0036), (0, 0, 0.0920)), real("Metal038", "5d6063", rough=0.45, wide=0.12, lay="grain")))
    for x in (0.0700, 0.1660):
        model += placed([spun(line([(0.0136, 0.0), (0.0222, 0.0), (0.0226, 0.0006), (0.0226, 0.0044), (0.0222, 0.0050), (0.0136, 0.0050)], 0.003, 0.0004), CASTING, 48)], (x - 0.0010, 0, 0.0920), 0, math.pi / 2)
    model += placed([spun(line([(0.0135, 0.0), (0.0180, 0.0), (0.0184, 0.0008), (0.0184, 0.0180), (0.0160, 0.0210), (0.0135, 0.0215)], 0.003, 0.0006), BRASSY, 40)], (0.0310, 0, 0.0920), 0, math.pi / 2)
    # A thin pipe that lights it, and two feet
    model.append(Part(tube(hw.hanging([(0.0500, 0.0150, 0.0790), (0.0800, 0.0170, 0.0670), (0.1400, 0.0165, 0.0655), (0.2000, 0.0165, 0.0660), (0.2240, 0.0150, 0.0690), (0.2360, 0.0110, 0.0740)], 8), 0.0022, 12), COPPER))
    model.append(Part(hw.put(cylinder(0.0036, 0.0060, sides=16), (0.2370, 0.0105, 0.0745), (0.8, -0.3, 0.5)), BRASSY))
    model.append(Part(join(*(_case((0.0040, 0.0040, 0.0030), (x, 0.0165, 0.0672), 0.001, 0.0005) for x in (0.0860, 0.1560))), SATIN))
    leg = [(-0.0320, 0.0012), (-0.0200, 0.0012), (-0.0120, 0.0080), (-0.0085, 0.0660), (0.0085, 0.0660), (0.0120, 0.0080), (0.0200, 0.0012), (0.0320, 0.0012)]
    model += [Part(hw.folded(hw.bent([(-y, z) for y, z in leg], 0.004, 4), 0.1200, 0.1400, 0.0022), body), Part(_heads([(0.1300, s * 0.0260, 0.0023) for s in (1, -1)], (0, 0, 1.0), 0.0030, 0.0014), SATIN)]
    saddle = np.vstack([[(0.0480, 0.0012), (0.0400, 0.0012)], np.column_stack([0.0480 * np.sin(np.linspace(0.60, -0.60, 17)), 0.0496 - 0.0480 * np.cos(np.linspace(0.60, -0.60, 17)) + 0.0010]), [(-0.0400, 0.0012), (-0.0480, 0.0012)]])
    model.append(Part(hw.folded(saddle, -0.0720, -0.0480, 0.0022), body))
    model += [Part(hw.pipe([(-0.0520, 0, 0.1200), (-0.0520, 0, 0.1700), (0.0520, 0, 0.1700), (0.0520, 0, 0.1060)], 0.0050, 0.012, 18, 7), body), _sleeve(0.0330, (0, 0, 0.1700))]
    model += [Part(moved(hw.nut(0.0082, 0.0040), (-0.0520, 0, 0.1258)), SATIN), *placed([spun(line([(0.0135, 0.0), (0.0172, 0.0), (0.0176, 0.0006), (0.0176, 0.0124), (0.0172, 0.0130), (0.0135, 0.0130)], 0.003, 0.0004), SATIN, 40)], (0.0455, 0, 0.0920), 0, math.pi / 2)]
    lever = hw.bent([(0.0440, 0, 0.1300), (0.0360, 0, 0.1480), (0.0200, 0, 0.1545), (-0.0220, 0, 0.1555), (-0.0300, 0, 0.1530)], 0.008, 5)
    return model + [limb(lever, 0.0016, 0.0050, SATIN, 16)]


def extinguisher():
    body = [(0.046, 0.0), (0.052, 0.006), (0.052, 0.250), (0.044, 0.278), (0.022, 0.296), (0.018, 0.312)]
    head = [block((0.018, 0.013, 0.014), (0, 0, 0.322)), block((0.044, 0.0105, 0.004), (0.022, 0, 0.338)), moved(block((0.046, 0.0105, 0.004)), (0.024, 0, 0.362), 0, -0.16)]
    hose = tube([(-0.016, 0, 0.322), (-0.046, 0, 0.316), (-0.062, 0, 0.270), (-0.060, 0, 0.170), (-0.060, 0, 0.120)], 0.0075, 8)
    horn = moved(cylinder(0.017, 0.030, sides=14, top_radius=0.009), (-0.060, 0, 0.100))
    model = [
        Part(full(body, False, 32), RED), Part(join(*head, hose, horn, cylinder(0.0535, 0.006, (0, 0, 0.006), 28)), BLACK), Part(moved(cylinder(0.010, 0.004, sides=14), (0, 0.0145, 0.322), 0, 0, math.pi / 2), WHITE),
        Part(turned([(0.0522, 0.110), (0.0528, 0.110), (0.0528, 0.205), (0.0522, 0.205)], 32), paint("f1ead8", rough=0.7)), Part(moved(flat([(-0.012, 0.0), (0.012, 0.0), (0.0, 0.040)], 0.0535), (0, 0, 0.140)), RED),
        Part(moved(ring(0.008, 0.0016, sides=14, around=5), (0.012, 0, 0.350), 0, 0, math.pi / 2), GOLD), Part(ring(0.0522, 0.0022, (0, 0, 0.215), 30, 6), SILVER),
    ]
    solids = [*stack([(0.050, 0.0), (0.052, 0.006), (0.052, 0.250), (0.020, 0.300)]), Box((0.018, 0.013, 0.018), (0, 0, 0.318)), Box((0.042, 0.0105, 0.017), (0.022, 0, 0.351))]
    return model, solids, Hold((0.006, 0, 0.350), 0.021, math.pi / 2), _extinguisher_seen()


def _lever(path, wide: float, deep: float, thick=0.0016) -> Mesh:
    """A lever pressed from sheet metal: a channel that is open below, along a line of places (x, z)."""
    p = np.asarray(path, dtype=float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    across = hw.bent([(-wide, -deep), (-wide, 0.0), (wide, 0.0), (wide, -deep)], 0.0028, 4)
    deep_ = np.interp(np.arange(len(p)), (0, 2, len(p) - 4, len(p) - 1), (0.55, 1.0, 1.0, 0.35))
    return hw.sheet([[(x - dz * up * q, y, z + dx * up * q) for y, up in across] for (x, z), (dx, dz), q in zip(p, way, deep_)], thick)


def _extinguisher_seen() -> Model:
    """A steel bottle in red enamel, with a valve of brass, two levers, a pin on a ring, and a gauge that is still in the green."""
    body = line([(0.0, 0.0050), (0.0440, 0.0050), (0.0505, 0.0066), (0.0520, 0.0110), (0.0520, 0.2480), *map(tuple, curve([(0.0518, 0.2560), (0.0492, 0.2690), (0.0425, 0.2810), (0.0330, 0.2895), (0.0240, 0.2940), (0.0185, 0.2972)], 34)), (0.0172, 0.2990), (0.0172, 0.3060)], 0.0060, 0.0006)
    seam = 3.9
    steel = spun(body, ENAMEL, 112, lambda a, r, z: 0.0007 * np.exp(-(((a - seam) * r / 0.0016) ** 2)) * ((z > 0.012) & (z < 0.250)) + 0.0005 * np.exp(-(((z - 0.2495) / 0.0016) ** 2)))
    p = steel.mesh[0]
    wear = 0.15 + 0.30 * humps(p, 0.0080, 5, 4) + 0.20 * np.clip((0.022 - p[:, 2]) / 0.014, 0, 1) + 0.12 * np.exp(-(((p[:, 2] - 0.2510) / 0.004) ** 2))
    model = toned(steel, wear, (ENAMEL, real("Metal038", "3a3634", rough=0.6, wide=0.1)))
    model.append(spun(line([(0.0470, 0.0), (0.0528, 0.0), (0.0540, 0.0014), (0.0540, 0.0105), (0.0530, 0.0118), (0.0518, 0.0118)], 0.003, 0.0006), SOFT, 80))
    # What to do, on a label that has been there for years
    paper, red, blue = real("Paper003", "c0bba9", rough=0.45, wide=0.25, lay="grain", coat=0.25), paint("7f2620", rough=0.45), paint("2b4a68", rough=0.45)
    head = [_words("FIRE", 0.0125, (0, 0.0460)), _words("EXTINGUISHER", 0.0066, (0, 0.0345)), *(_field(-0.0415, 0.0415, y, y + 0.0007, 24) for y in (0.0300, -0.0170)), *(_print(-0.0400, 0.0400, y, 0.0021, 7, q) for y, q in ((-0.0215, 0.95), (-0.0250, 0.9), (-0.0285, 0.97), (-0.0320, 0.6), (-0.0400, 0.85), (-0.0435, 0.5)))]
    steps = []
    for i, x in enumerate((-0.0285, 0.0, 0.0285)):  # pull the pin, aim, press
        head += [_words("123"[i], 0.0050, (x - 0.0085, 0.0235)), _print(x - 0.0105, x + 0.0105, -0.0135, 0.0018, i, 0.8)]
        steps.append(_field(x - 0.0115, x + 0.0115, -0.0100, 0.0195, 6))
    can = np.array([(-0.0030, -0.0070), (0.0030, -0.0070), (0.0030, 0.0040), (0.0014, 0.0062), (0.0014, 0.0080), (0.0060, 0.0098), (0.0060, 0.0108), (-0.0020, 0.0092), (-0.0014, 0.0062), (-0.0030, 0.0040)])
    drawn = [(np.column_stack([can + (x + (0.0, -0.0035, -0.0030)[i], -0.0005), np.zeros(len(can))]), _filled(can)) for i, x in enumerate((-0.0285, 0.0, 0.0285))]
    drawn += [_lines([[(-0.0225, 0.0150), (-0.0180, 0.0175)], [(-0.0190, 0.0140), (-0.0180, 0.0175), (-0.0215, 0.0178)]], 0.0010), _lines([[(0.0000, 0.0050), (0.0075, 0.0010), (0.0100, -0.0060)], [(0.0010, 0.0030), (0.0062, -0.0010), (0.0080, -0.0065)]], 0.0009), _lines([[(0.0300, 0.0175), (0.0300, 0.0115)], [(0.0280, 0.0135), (0.0300, 0.0112), (0.0320, 0.0135)]], 0.0012)]
    band = [(paper, _field(-0.0450, 0.0450, -0.0480, 0.0640, 30)), (red, _field(-0.0450, 0.0450, 0.0310, 0.0640, 30)), (blue, *steps)]
    model += _stuck(_raised(*band, (PRINT, *head[2:]), (paper, head[0], head[1], *drawn)), body[8:-20], 1.05, 0.150)
    model += _stuck(_raised((real("Paper001", "a9a58c", rough=0.7, wide=0.2, lay="grain"), _field(-0.0170, 0.0170, -0.0230, 0.0230, 12)), (PRINT, _words("CHECKED", 0.0046, (0, 0.0155)), *(_lines([[(-0.0140, y), (0.0140, y)]], 0.0003) for y in (0.0090, 0.0020, -0.0050, -0.0120, -0.0190)), *(_print(-0.0130, 0.0130, y + 0.0012, 0.0036, 20 + i, 0.75) for i, y in enumerate((0.0020, -0.0050, -0.0120))))), body[8:-20], -1.35, 0.170)
    # The valve
    neck = line([(0.0205, 0.3035), (0.0205, 0.3090), (0.0190, 0.3105), (0.0150, 0.3108), (0.0150, 0.3150)], 0.002, 0.0004)
    ribs = spun(neck, BRASSY, 72, lambda a, r, z: -0.0007 * (np.cos(24 * a) > 0.2) * ((z > 0.3036) & (z < 0.3090)))
    model += [ribs, Part(_case((0.0170, 0.0122, 0.0120), (0.0, 0, 0.3240), 0.0050, 0.0016), BRASSY), Part(_along([Part(cylinder(0.0085, 0.0070, sides=6), BRASSY)], (-0.0200, 0, 0.3225))[0].mesh, BRASSY)]
    dark = real("PaintedMetal001", "1d1e20", rough=0.42, wide=0.35, lay="grain", coat=0.2)
    lower = hw.finer(hw.bent([(-0.0160, 0.3385), (0.0420, 0.3385), (0.0660, 0.3330)], 0.012, 5), 0.006)
    upper = hw.finer(hw.bent([(-0.0170, 0.3500), (0.0050, 0.3560), (0.0300, 0.3635), (0.0660, 0.3700)], 0.018, 5), 0.006)
    model += [Part(_lever(lower, 0.0104, 0.0080), dark), Part(_lever(upper, 0.0092, 0.0090), dark), Part(_heads([(-0.0135, s * 0.0104, 0.3440) for s in (1, -1)], [(0, s, 0) for s in (1, -1)], 0.0036, 0.0016), POLISHED)]
    model.append(Part(join(*(upright([(-0.0170, 0.3300), (-0.0090, 0.3300), (-0.0085, 0.3490), (-0.0130, 0.3520), (-0.0170, 0.3490)], 0.0007) if s == 0 else moved(upright([(-0.0170, 0.3300), (-0.0080, 0.3300), (-0.0085, 0.3490), (-0.0130, 0.3510), (-0.0170, 0.3490)], 0.0008), (0, s * 0.0095, 0)) for s in (1, -1))), dark))
    model.append(Part(cylinder(0.0036, 0.0090, (0.0090, 0, 0.3440), 20), POLISHED))
    # Its pin, on a ring, with a seal that is not broken
    model += [Part(moved(cylinder(0.0014, 0.0165, sides=12), (0.0240, 0.0010, 0.3490), 0, 0, math.pi / 2), POLISHED), Part(moved(ring(0.0088, 0.0009, sides=36, around=8), (0.0240, 0.0205, 0.3415), 0.35, 0, math.pi / 2), POLISHED)]
    model.append(Part(tube(hw.hanging([(0.0240, -0.0150, 0.3490), (0.0220, -0.0145, 0.3400), (0.0270, -0.0135, 0.3310), (0.0310, -0.0130, 0.3390), (0.0260, -0.0145, 0.3480)], 6), 0.0006, 6), paint("b08a26", rough=0.4)))
    model.append(Part(_case((0.0040, 0.0010, 0.0030), (0.0270, -0.0142, 0.3300), 0.001, 0.0003), plastic("a5811f", 0.4)))
    gauge = dial(0.0112, 0.05, BRASSY, 4)
    model += placed([*gauge[:1], *gauge[1:]], (0.0, 0.0122, 0.3240))
    model.append(Part(moved(cylinder(0.0108, 0.0002, sides=40), (0, 0.0122 + 0.0036, 0.3240), 0, 0, -math.pi / 2), GLASSY))
    # Hose and horn, held by a clip
    way = hw.hanging([(-0.0240, 0, 0.3225), (-0.0400, 0, 0.3215), (-0.0570, 0, 0.3040), (-0.0632, 0, 0.2600), (-0.0628, 0, 0.2000), (-0.0622, 0, 0.1420)], 9)
    model.append(Part(tube(way, 0.0068, 18), SOFT))
    for at, lean in (((-0.0255, 0, 0.3226), -math.pi / 2), ((-0.0622, 0, 0.1440), math.pi)):
        model += placed([spun(line([(0.0070, 0.0), (0.0084, 0.0), (0.0084, 0.0040), (0.0078, 0.0048), (0.0084, 0.0056), (0.0084, 0.0100), (0.0070, 0.0110)], 0.002, 0.0004), SATIN, 32)], at, 0, lean)
    horn = line([(0.0145, 0.0560), (0.0170, 0.0560), (0.0176, 0.0572), (0.0172, 0.0585), (0.0150, 0.0790), (0.0108, 0.1120), (0.0092, 0.1240), (0.0098, 0.1250), (0.0098, 0.1330), (0.0085, 0.1345), (0.0, 0.1345)], 0.004, 0.0006)
    model += placed([spun(horn, SHELL, 48, lambda a, r, z: 0.0003 * np.sign(np.sin(z * 1100)) * ((z > 0.112) & (z < 0.122))), spun([(0.0, 0.1000), (0.0060, 0.1000), (0.0145, 0.0560)][::-1], PIT, 40)], (-0.0622, 0, 0))
    strap = [(0.0523, 0.2080), (0.0530, 0.2080), (0.0530, 0.2220), (0.0523, 0.2220)]
    model.append(spun(line(strap, 0.003, 0.0002), SATIN, 80))
    model.append(Part(hw.cover([(0.0078, -0.0070), (0.0078, 0.0070)], 60, 300, 0.0012), SATIN))
    model[-1] = Part(moved(model[-1].mesh, (-0.0630, 0, 0.2150)), SATIN)
    return model + [Part(_heads([(-0.0570, -0.0100, 0.2150)], (-0.5, -1.0, 0), 0.0030, 0.0018), POLISHED)]


def gas_bottle():
    """Propane. With a black flame on it, and it is not joking."""
    body = [(0.058, 0.010), (0.076, 0.030), (0.078, 0.060), (0.078, 0.140), (0.070, 0.172), (0.040, 0.192), (0.020, 0.196)]
    foot = turned([(0.056, 0.0), (0.062, 0.0), (0.062, 0.018), (0.056, 0.018)], 28)
    posts = [moved(block((0.004, 0.012, 0.034), (0.044, 0, 0.215)), yaw=a) for a in (0.0, math.pi)]
    bar, bars = _handle(0.044, 0.200, 0.250)
    valve = [cylinder(0.011, 0.012, (0, 0, 0.206), 12), moved(cylinder(0.006, 0.014, sides=10), (0, 0.016, 0.207), 0, 0, math.pi / 2)]
    marks = []
    for s in (1, -1):
        flame = [(0.0, 0.060), (0.020, 0.030), (0.017, 0.006), (0.0, -0.004), (-0.018, 0.007), (-0.020, 0.028), (-0.009, 0.040)]
        points = np.array([((0.0795 * math.sin(x / 0.079)), 0.0795 * math.cos(x / 0.079), 0.066 + z) for x, z in flame])
        marks.append(moved(sheet(*(points if np.cross(points[1] - points[0], points[2] - points[0])[1] > 0 else points[::-1])), yaw=0 if s > 0 else math.pi))
    model = [
        Part(join(full(body, True, 32), *posts), paint("ff7a12", rough=0.35)), Part(join(foot, bar), BLACK), Part(join(*valve), GOLD), Part(join(*marks), BLACK),
        Part(join(ring(0.0785, 0.0026, (0, 0, 0.050), 32, 6), ring(0.0785, 0.0026, (0, 0, 0.150), 32, 6)), YELLOW), Part(cylinder(0.014, 0.004, (0, 0, 0.222), 14), RED),
    ]
    solids = [*stack([(0.062, 0.0), (0.077, 0.032), (0.078, 0.140), (0.050, 0.190)]), Box((0.048, 0.013, 0.022), (0, 0, 0.212)), *bars]
    return model, solids, Hold((0, 0, 0.250), 0.016, math.pi / 2), _bottle_seen()


def _bottle_seen() -> Model:
    """A bottle that has been filled a hundred times, with a bar welded across its collar and signs that are not joking."""
    found = scan("small_lpg_tank", (0.156, 0.156, 0.2500), back=False, tint="a34f1a")
    if not scanned(found):
        return []
    side = [(0.0681, 0.0420), (0.0702, 0.0480), (0.0738, 0.0590), (0.0752, 0.0680), (0.0760, 0.0780), (0.0766, 0.0880), (0.0784, 0.0960), (0.0784, 0.1030), (0.0766, 0.1090), (0.0760, 0.1190), (0.0750, 0.1290), (0.0734, 0.1390), (0.0715, 0.1500), (0.0674, 0.1620)]
    d = 0.0190
    corners = np.array([(0, -d), (d, 0), (0, d), (-d, 0)])
    square = lambda q, n=9: np.vstack([np.linspace(a, b, n, endpoint=False) for a, b in zip(q * corners, q * np.roll(corners, -1, axis=0))])  # noqa: E731
    fill = lambda p: (np.column_stack([p, np.zeros(len(p))]), _filled(p))  # noqa: E731
    net_ = np.array([(x, y) for x in np.linspace(-d, d, 15) for y in np.linspace(-d, d, 15) if abs(x) + abs(y) < 0.93 * d])
    flame = curve([(0.0004, 0.0118), (0.0034, 0.0062), (0.0032, 0.0020), (0.0052, 0.0040), (0.0062, -0.0010), (0.0046, -0.0048), (0.0, -0.0062), (-0.0046, -0.0048), (-0.0060, -0.0004), (-0.0040, 0.0046), (-0.0026, 0.0022), (-0.0012, 0.0074), (0.0004, 0.0118)], 60)[:-1]
    full_ = np.vstack([square(1.0), net_])
    white, red = real("Paper003", "bdb9ac", rough=0.4, wide=0.2, lay="grain", coat=0.3), paint("7f2620", rough=0.45)
    sign = _raised((red, (np.column_stack([full_, 0 * full_[:, 0]]), _filled(full_, square(1.0)))), (white, (np.column_stack([0.86 * full_, 0 * full_[:, 0]]), _filled(0.86 * full_, square(0.86)))), (PRINT, fill(flame), _words("2", 0.0040, (0, -0.0118)), _lines([[(-0.0070, -0.0070), (0.0070, -0.0070)]], 0.0007)), step=0.0002)
    text = [Part(moved(_words("PROPANE", 0.0105, thick=0.19), (0, 0, 0.0003)), paint("1c1b1a", rough=0.7))]
    model = list(found)
    for turn in (math.pi / 2, -math.pi / 2):
        model += _stuck(sign, side, turn, 0.1330) + _stuck(text, side, turn, 0.0745)
    model.append(Part(tube([(-0.0475, 0, 0.250), (-0.0440, 0, 0.250), (0.0440, 0, 0.250), (0.0475, 0, 0.250)], 0.0052, 16), SATIN))
    return [*model, _sleeve(0.0350, (0, 0, 0.250))]


def cryo_pod():
    """What is asleep in there is worth more than the rest of the room. It stands on wheels."""
    frame, solids, castors, bar = trolley(1.10, 0.60)
    z = DECK
    outline = [(-0.54, 0.0), (0.54, 0.0), (0.54, 0.24), (0.46, 0.40), (-0.46, 0.40), (-0.54, 0.24)]
    tub = upright([(x, z + h) for x, h in outline], 0.285)
    collar = [block((0.50, 0.012, 0.022), (0, s * 0.268, z + 0.415)) for s in (1, -1)] + [block((0.022, 0.26, 0.022), (s * 0.48, 0, z + 0.415)) for s in (1, -1)]
    dome = []
    a = np.linspace(0, math.pi, 13)
    for x0, x1 in zip(np.linspace(-0.44, 0.44, 5), np.linspace(-0.44, 0.44, 5)[1:]):
        rows = [np.column_stack([np.full(13, x), 0.245 * np.cos(a), z + 0.43 + 0.235 * np.sin(a)]) for x in (x0 + 0.004, x1 - 0.004)]
        faces = [[i, i + 1, 13 + i + 1] for i in range(12)] + [[i, 13 + i + 1, 13 + i] for i in range(12)]
        dome.append((np.vstack(rows), np.array(faces)[:, ::-1]))
    ribs = [tube(np.column_stack([np.full(13, x), 0.250 * np.cos(a), z + 0.43 + 0.240 * np.sin(a)]), 0.010, 6) for x in np.linspace(-0.44, 0.44, 5)]
    ends = [moved(prism_arch(0.245, 0.235), (s * 0.445, 0, z + 0.43), 0 if s > 0 else math.pi) for s in (1, -1)]
    bed = block((0.44, 0.235, 0.012), (0, 0, z + 0.425))
    calf = [ellipsoid((0.20, 0.10, 0.10), (-0.05, 0, z + 0.53), 10, 16), ellipsoid((0.095, 0.080, 0.085), (0.19, 0.01, z + 0.525), 10, 14)]
    calf += [tube([(0.26, 0.01, z + 0.52), (0.33, 0.03, z + 0.48), (0.35, 0.08, z + 0.455), (0.30, 0.12, z + 0.45)], (0.034, 0.026, 0.020, 0.014), 8)]
    calf += [tube([(x, s * 0.06, z + 0.50), (x + 0.05, s * 0.14, z + 0.46)], 0.030, 8) for x in (-0.17, 0.05) for s in (1, -1)] + [ellipsoid((0.030, 0.012, 0.050), (0.15, s * 0.085, z + 0.54), 6, 10) for s in (1, -1)]
    tusks = [tube([(0.25, s * 0.045, z + 0.49), (0.31, s * 0.070, z + 0.47), (0.35, s * 0.060, z + 0.50)], (0.011, 0.009, 0.004), 6) for s in (1, -1)]
    panel = [moved(rounded_block((0.012, 0.13, 0.075), 0.006), (-0.552, 0.0, z + 0.28)), *(tube([(-0.40, s * 0.292, z + 0.10), (0.0, s * 0.305, z + 0.07), (0.40, s * 0.292, z + 0.10)], 0.016, 8) for s in (1, -1))]
    screen = moved(block((0.0010, 0.075, 0.036)), (-0.565, 0.030, z + 0.292))
    model = [
        *frame, Part(tub, WHITE), Part(join(*collar, *ribs, *panel), GUN), Part(join(*ends), GREY), Part(bed, paint("dff6ff", rough=0.5, glow=1.3)), Part(join(*calf), paint("7a4b2c", rough=0.95)), Part(join(*tusks), PAPER),
        Part(join(*(block((0.40, 0.0015, 0.010), (0, s * 0.2865, z + 0.30)) for s in (1, -1))), LED_BLUE), Part(screen, SCREEN_BLUE),
        Part(join(*(moved(letters("CRYO", 0.020), (0.0, s * 0.2868, z + 0.19), 0 if s > 0 else math.pi) for s in (1, -1))), BLUE),
        Part(join(*(rock((0.05, 0.05, 0.03), (x, y, z + 0.45), i, 12) for i, (x, y) in enumerate(((-0.36, 0.15), (-0.32, -0.16), (0.10, 0.18), (0.36, -0.13), (-0.02, -0.19))))), ICE), Part(join(*dome), CLEAR),
    ]
    solids = (*solids, Box((0.54, 0.285, 0.20), (0, 0, z + 0.20)), Box((0.46, 0.25, 0.09), (0, 0, z + 0.48)), Box((0.45, 0.17, 0.05), (0, 0, z + 0.62)))
    return Kind("cryo pod", "big", (18000, 25000), 30.0, NORMAL, Hold((0, 0, z + 0.62), 0.06), merged(model), solids, castors=castors, bar=bar, looks=merged(_pod_seen()))


def _calf(z: float) -> Model:
    """A mammoth that is a few weeks old, asleep on its belly, on something at this height."""
    def far(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        balls = [((-60, 0, 86), (168, 90, 80)), ((55, 0, 116), (88, 76, 70)), ((-178, 0, 78), (82, 80, 72)), ((178, 0, 104), (74, 62, 70)), ((164, 0, 148), (48, 44, 38)), ((226, 0, 84), (40, 34, 38))]
        rods = [((80, 66, 58), (186, 92, 27), 35, 26), ((186, 92, 27), (236, 88, 24), 26, 25), ((-150, 66, 58), (-62, 112, 32), 44, 31), ((-62, 112, 32), (2, 118, 25), 31, 26)]
        body = lumps(q, balls, rods, 11.0)
        trunk = lumps(p, (), [((236, 0, 82), (284, 6, 48), 34, 26), ((284, 6, 48), (316, 34, 27), 26, 21), ((316, 34, 27), (318, 84, 20), 21, 17), ((318, 84, 20), (284, 118, 17), 17, 13), ((-250, 6, 74), (-296, 34, 26), 13, 7)], 6.0)
        return np.minimum(body, trunk) - 6.0 * np.exp(-np.abs(body - trunk) / 6.0) * 0.5 + (2.2 * humps(p, 46.0, 4, 2)).astype(np.float32)

    hide = moved(cast(far, (-310, -160, 0.5), (350, 160, 200), 7.0), (0, 0, z))
    model = laid(hide, real("brown_leather", "6b4c37", rough=0.85, wide=0.20, coat=0.0))

    def lie(at):  # back and down, in tufts
        tufts = np.column_stack([humps(at, 0.045, seed, 2) for seed in (31, 32, 33)])
        side = np.sign(at[:, 1]) * np.clip(np.abs(at[:, 1]) / 0.08, 0, 1)
        return 1.9 * np.column_stack([np.full(len(at), -0.75), 0.35 * side, -0.40 - 0.4 * np.abs(side)]) + 0.75 * tufts

    def furry(at):  # none on the lower half of its trunk and on its soles
        face = np.hypot(at[:, 0] - 0.226, at[:, 2] - z - 0.110) < 0.022
        return ~((at[:, 0] > 0.250) & (at[:, 2] < z + 0.082)) & (at[:, 2] > z + 0.010) & ~face

    model += [Part(combed(hide, lie, count, long, seed, wide, furry), paint(colour, rough=0.95)) for colour, count, long, seed, wide in (("70492f", 5200, 0.020, 1, 0.00055), ("8a6243", 4600, 0.021, 2, 0.0005), ("a67e57", 2300, 0.024, 3, 0.0004), ("4c3324", 2200, 0.018, 4, 0.0006))]
    for s in (1, -1):
        t = np.linspace(0, 1, 9)[:, None]
        u = np.linspace(-1, 1, 11)
        wide = 0.036 * np.sin(math.pi * (0.12 + 0.80 * t)) ** 0.7
        ear = np.stack(np.broadcast_arrays(0.150 + wide * u - 0.030 * t, s * (0.066 + 0.026 * np.sin(2.4 * t) + 0.006 * np.cos(2.5 * u)), z + 0.142 - 0.082 * t - 0.004 * u), axis=2)
        model.append(Part(hw.sheet(ear, 0.0055), real("brown_leather", "553a2a", rough=0.85, wide=0.12, lay="grain")))
        lid = curve([(0.2180, s * 0.0530, z + 0.1130), (0.2255, s * 0.0515, z + 0.1085), (0.2330, s * 0.0465, z + 0.1095)], 12)
        model.append(Part(tube(lid, np.interp(np.arange(12), (0, 3, 8, 11), (0.0006, 0.0017, 0.0017, 0.0006)), 8), paint("140d09", rough=0.5)))
        tusk = curve([(0.2380, s * 0.0300, z + 0.0750), (0.2620, s * 0.0440, z + 0.0580), (0.2860, s * 0.0500, z + 0.0560), (0.3020, s * 0.0480, z + 0.0650)], 24)
        model.append(limb(tusk, np.linspace(0.0080, 0.0014, 24), np.linspace(0.0080, 0.0014, 24), real("Travertine009", "b3a587", rough=0.35, wide=0.08), 18))
    return model


def _pod_seen() -> Model:
    """A tub of enamelled steel on wheels, under a canopy that has frozen along its edges, with somebody asleep in its light."""
    z = DECK
    white, steel, dark = real("used_lacquer", "a9aca8", rough=0.36, wide=0.55, lay="grain"), real("Metal009", "8f9396", rough=0.34, wide=0.30, lay="grain"), real("PaintedMetal001", "2c3033", rough=0.5, wide=0.7, lay="grain")
    model = dolly(1.10, 0.60)
    levels = [(0.534, 0.279, 0.002), (0.540, 0.285, 0.010), (0.540, 0.285, 0.238), (0.538, 0.285, 0.246), (0.466, 0.285, 0.386), (0.458, 0.283, 0.396), (0.446, 0.274, 0.400)]
    rows = np.array([np.column_stack([_round_rectangle(x, y, 0.040 if h < 0.39 else 0.034, 8), np.full(36, z + h)]) for x, y, h in levels])
    tub = skin(_dense(np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b, n in zip(rows, rows[1:], (1, 18, 1, 12, 1, 1))] + [rows[-1:]]), 0.014), white)
    p = tub.mesh[0]
    wear = 0.06 + 0.24 * humps(p, 0.045, 3, 4) + 0.22 * np.clip((z + 0.045 - p[:, 2]) / 0.04, 0, 1) + 0.12 * (np.abs(np.abs(p[:, 0]) - 0.54) < 0.004)
    model += toned(tub, wear, (white, real("Metal038", "4b4845", rough=0.6, wide=0.3)))
    sides = [(s, lambda mesh, x, h, y=0.0, s=s: _on(mesh, (x, s * (0.285 + y), z + h), (0, s, 0))) for s in (1.0, -1.0)]
    for s, at in sides:
        # Plates that can be taken off, with slots for air in the middle one
        for x, w in ((-0.355, 0.140), (0.0, 0.190), (0.355, 0.140)):
            model += [Part(at(_case((w + 0.003, 0.103, 0.0004), (0, 0, 0), 0.010, 0.0002), x, 0.128), PIT), Part(at(_case((w, 0.100, 0.0018), (0, 0, 0), 0.009, 0.0012), x, 0.128, 0.0006), white)]
            model.append(Part(_heads([(x + a * (w - 0.014), s * 0.2874, z + 0.128 + b * 0.086) for a in (1, -1) for b in (1, -1)] + [(x, s * 0.2874, z + 0.128 + b * 0.086) for b in (1, -1)], (0, s, 0), 0.0058, 0.0026), steel))
        for i in range(6):
            h = 0.080 + 0.0140 * i
            model += [Part(at(_case((0.0550, 0.0026, 0.0002), (0, 0, 0), 0.0025, 0.0001), s * 0.110, h, 0.0025), PIT), Part(at(_case((0.0560, 0.0010, 0.0010), (0, 0, 0), 0.0009, 0.0006), s * 0.110, h - 0.0034, 0.0030), white)]
        model.append(Part(at(_words("CRYO", 0.062, thick=0.20), s * -0.070, 0.135, 0.0027), real("PaintedMetal001", "2a4766", rough=0.5, wide=0.8, lay="grain")))
        model.append(Part(at(_words("UNIT 2", 0.022, thick=0.18), -0.355, 0.190, 0.0027), PRINT))
        sign = _raised((real("Paper003", "b98a22", rough=0.45, wide=0.2, lay="grain"), (np.array([(-0.034, -0.020, 0), (0.034, -0.020, 0), (0, 0.039, 0)]), np.array([[0, 1, 2]]))), (PRINT, _lines([[(-0.034, -0.020), (0.034, -0.020), (0.0, 0.039), (-0.034, -0.020)]], 0.0035), *(_lines([[(0.0125 * math.cos(b), 0.0125 * math.sin(b)), (-0.0125 * math.cos(b), -0.0125 * math.sin(b))]], 0.0022) for b in np.arange(3) * math.pi / 3 + math.pi / 2), _words("LOW TEMPERATURE", 0.0075, (0, -0.0300)), _print(-0.040, 0.040, -0.0400, 0.0038, 3, 0.9)))
        model += [Part(at(mesh, 0.355, 0.150, 0.0026), colour) for mesh, colour in sign]
        # A slit of light, and hoses that carry the cold
        model += [Part(at(_case((0.405, 0.0095, 0.0024), (0, 0, 0), 0.0090, 0.0012), 0, 0.305), dark), Part(at(_case((0.395, 0.0042, 0.0014), (0, 0, 0), 0.0040, 0.0008), 0, 0.305, 0.0020), paint("8cc4e8", rough=0.2, glow=0.9))]
        way = hw.bent([(-0.455, s * 0.288, z + 0.200), (-0.455, s * 0.312, z + 0.185), (-0.455, s * 0.312, z + 0.020), (0.455, s * 0.312, z + 0.020), (0.455, s * 0.312, z + 0.185), (0.455, s * 0.288, z + 0.200)], 0.030, 8)
        way = hw.finer(way, 0.0035)
        model.append(Part(tube(way, 0.0115 + 0.0010 * np.sin(np.arange(len(way)) * math.pi / 2 + 0.7), 14), real("Metal038", "6d7174", rough=0.42, wide=0.15, lay="grain")))
        model.append(Part(join(*(hw.put(cylinder(0.0150, 0.0060, sides=6), (x, s * 0.292, z + 0.197), (0, s, -0.55)) for x in (-0.455, 0.455))), BRASSY))
        model.append(Part(join(*(_case((0.0070, 0.0060, 0.0170), (x, s * 0.3050, z + 0.0200), 0.002, 0.001) for x in (-0.300, 0.0, 0.300))), dark))
        # Catches along the rim
        for x in (-0.300, 0.0, 0.300):
            model += [Part(at(_case((0.0140, 0.0170, 0.0035), (0, 0, 0), 0.003, 0.0012), x, 0.362), steel), Part(at(_case((0.0085, 0.0230, 0.0022), (0, 0, 0), 0.004, 0.0012), x, 0.374, 0.0060), POLISHED), Part(_heads([(x, s * 0.2890, z + 0.3560)], (0, s, 0), 0.0050, 0.0050), steel)]
    # The rim: steel, then rubber
    for (x0, y0), (x1, y1), h0, h1, colour in (((0.468, 0.276), (0.425, 0.232), 0.398, 0.424, steel), ((0.452, 0.258), (0.436, 0.242), 0.424, 0.434, SOFT)):
        model.append(Part(net(np.array([np.column_stack([_round_rectangle(x, y, 0.045, 10), np.full(44, z + h)]) for x, y, h in ((x0, y0, h0), (x0, y0, h1 - 0.003), (x0 - 0.003, y0 - 0.003, h1), (x1 + 0.003, y1 + 0.003, h1), (x1, y1, h1 - 0.003), (x1, y1, h0))]), True), colour))
    # The bed: quilted, and two lamps along it
    x, y = np.meshgrid(np.linspace(-0.428, 0.428, 120), np.linspace(-0.235, 0.235, 66))
    quilt = 0.012 * (np.abs(np.sin(math.pi * (x / 0.090 + y / 0.090))) * np.abs(np.sin(math.pi * (x / 0.090 - y / 0.090)))) ** 0.45
    bed = np.stack([x, y, z + 0.412 + quilt - 0.010 * (np.abs(y) > 0.215)], axis=2)
    model.append(skin(bed, real("leather_white", "8f989c", rough=0.6, wide=0.25), False))
    model += [Part(join(*(rod_ for s in (1, -1) for rod_ in (moved(cylinder(0.0055, 0.385, sides=16), (0, s * 0.2215, z + 0.4320), 0, math.pi / 2),))), paint("d4e8ff", rough=0.2, glow=4.0)), Part(moved(cylinder(0.0045, 0.1750, sides=16), (0, 0, z + 0.6470), 0, math.pi / 2), paint("d4e8ff", rough=0.2, glow=5.0)), Part(_case((0.1950, 0.0085, 0.0030), (0, 0, z + 0.6550), 0.004, 0.001), steel), Part(join(*(moved(cylinder(0.0080, 0.0150, sides=18), (sx * 0.392, sy * 0.2215, z + 0.4320), 0, math.pi / 2) for sx in (1, -1) for sy in (1, -1))), steel)]
    model += placed(_calf(z + 0.420), (-0.030, 0, 0))
    # The canopy: one blown piece, with a bow of steel over it, and frost where it meets the rim
    a, u = np.linspace(0, math.pi, 41), np.linspace(-1, 1, 61)
    u = np.sign(u) * (1 - (1 - np.abs(u)) ** 1.6)
    s_ = np.maximum(1 - np.abs(u) ** 5, 0.0) ** (1 / 5)
    shape = lambda grow: np.stack([np.repeat(((0.440 + grow) * u)[None], 41, axis=0), (0.245 + grow) * np.cos(a)[:, None] * (0.25 + 0.75 * s_), z + 0.430 + (0.235 + grow) * np.sin(a)[:, None] * s_], axis=2)  # noqa: E731
    model.append(Part(hw.sheet(shape(0.0), 0.0040), paint("dfeef2", rough=0.02, clear=0.90)))
    inner = skin(shape(-0.0030), paint("d5dfe4", rough=0.9, clear=0.45), False)
    p = inner.mesh[0]
    high = (p[:, 2] - z - 0.430) / 0.235
    ends = np.clip((np.abs(p[:, 0]) - 0.36) / 0.10, 0, 1)
    frost = 0.86 - 2.6 * high + 0.85 * ends ** 2 + 0.55 * humps(p, 0.060, 5, 5)
    model += toned(inner, 0.5 * np.clip(frost, 0, 1.99), [None, paint("d5dfe4", rough=0.9, clear=0.45)])
    for x in (-0.205, 0.205):
        k = float(np.interp(x / 0.440, u, s_))
        bow = np.column_stack([np.full(41, x), 0.248 * np.cos(a) * (0.25 + 0.75 * k), z + 0.430 + 0.238 * np.sin(a) * k])
        model.append(Part(hw.sheet(np.stack([bow + (q, 0, 0) for q in (-0.0090, 0.0090)]), 0.0035), steel))
        model.append(Part(_heads([bow[i] + (0, 0, 0.0) for i in (3, 20, 37)], [(0, math.cos(a[i]), math.sin(a[i])) for i in (3, 20, 37)], 0.0050, 0.0036), POLISHED))
    model.append(Part(hw.pipe([(-0.205, 0, z + 0.664), (-0.190, 0, z + 0.690), (0.190, 0, z + 0.690), (0.205, 0, z + 0.664)], 0.0070, 0.012, 16, 6), steel))
    # Behind, where it is pushed: what it says about itself
    back = lambda mesh, y, h, x=-0.5650: _on(mesh, (x, y, z + h), (-1.0, 0, 0))  # noqa: E731
    model += [Part(moved(_case((0.0125, 0.1300, 0.0750), (0, 0, 0), 0.006, 0.0040), (-0.5520, 0, z + 0.2350)), dark), Part(back(_case((0.0780, 0.0400, 0.0010), (0, 0, 0), 0.004, 0.0006), 0.0370, 0.2530), SHELL), Part(back(_case((0.0740, 0.0360, 0.0002), (0, 0, 0), 0.002, 0.0001), 0.0370, 0.2530, -0.5662), paint("06080a", rough=0.06, coat=0.6))]
    beat = [(q, 0.0010 + 0.0100 * (np.exp(-(((q % 0.024) - 0.010) / 0.0009) ** 2) - 0.45 * np.exp(-(((q % 0.024) - 0.0122) / 0.0009) ** 2))) for q in np.linspace(-0.066, 0.008, 180)]
    shown = _raised((paint("0a2230", rough=0.12, glow=0.14), _field(-0.0715, 0.0715, -0.0335, 0.0335)), (paint("4fb58a", rough=0.12, glow=0.34), _lines([[(x_, y_ - 0.0060) for x_, y_ in beat]], 0.0010), _words("4 BPM", 0.0070, (-0.0480, 0.0215))), (paint("9ccbe0", rough=0.12, glow=0.36), _words("-41 C", 0.0135, (0.0380, 0.0180), 0.15), _words("SUBJECT 2", 0.0056, (0.0420, 0.0010)), _words("STABLE", 0.0056, (0.0420, -0.0085)), _print(-0.0660, 0.0660, -0.0270, 0.0040, 9, 0.85)))
    model += [Part(back(mesh, 0.0370, 0.2530, -0.5664), colour) for mesh, colour in shown]
    for i, colour in enumerate(("2c5a35", "a3701f", "84241c")):
        model.append(Part(back(_case((0.0085, 0.0085, 0.0022), (0, 0, 0), 0.002, 0.0012), 0.0880 - 0.0260 * i, 0.1860), plastic(colour, 0.4, "Plastic018A")))
    model += placed([spun(line([(0.0210, 0.0), (0.0210, 0.0040), (0.0130, 0.0050), (0.0120, 0.0120), (0.0205, 0.0150), (0.0215, 0.0200), (0.0170, 0.0245), (0.0, 0.0260)], 0.004, 0.0012), plastic("84241c", 0.4, "Plastic018A"), 48)], (-0.5640, -0.0850, z + 0.2000), 0, -math.pi / 2)
    model.append(Part(back(moved(cylinder(0.0270, 0.0006, sides=48)), -0.0850, 0.2000), real("Paper003", "b98a22", rough=0.45, wide=0.2, lay="grain")))
    model += placed(dial(0.0260, -0.6, BRASSY, 6), (-0.5645, -0.0850, z + 0.2730), math.pi / 2)
    # In front: its plate, and the neck for the liquid
    ahead = lambda mesh, y, h, x=0.5405: _on(mesh, (x, y, z + h), (1.0, 0, 0))  # noqa: E731
    model += [Part(ahead(_case((0.0800, 0.0420, 0.0010), (0, 0, 0), 0.004, 0.0006), 0.1000, 0.1550), steel), Part(ahead(join(_words("ARKTIKA", 0.0170, (0, 0.0170)), _words("CRYO UNIT 2", 0.0095, (0, -0.0020)), *(_print(-0.0680, 0.0680, -0.0170 - 0.0085 * i, 0.0042, i, 0.9 - 0.2 * i) for i in range(2))), 0.1000, 0.1550, 0.5417), PRINT)]
    neck = [spun(line([(0.0330, 0.0), (0.0330, 0.0070), (0.0200, 0.0080), (0.0200, 0.0180), (0.0250, 0.0190), (0.0250, 0.0300), (0.0235, 0.0320), (0.0, 0.0320)], 0.004, 0.0008), steel, 56), Part(_heads(polar(0.0270, np.arange(6) * math.tau / 6, 0.0070), (0, 0, 1.0), 0.0040, 0.0030), POLISHED)]
    model += placed(neck, (0.5400, -0.1100, z + 0.1550), 0, math.pi / 2)
    return model + [Part(_on(_words("LN 2", 0.0110), (0.5405, -0.1100, z + 0.1060), (1.0, 0, 0)), PRINT)]


def prism_arch(half, high):
    """Half a disc that looks along x, a little thick."""
    a = np.linspace(0, math.pi, 13)
    v, f = upright([(half * math.cos(t), high * math.sin(t)) for t in a], 0.010)
    return moved((v, f), yaw=math.pi / 2)


def _kinds() -> dict[str, Kind]:
    table = [  # name, size, value, mass and toughness
        (hard_disk, "hard disk", "tiny", (2000, 3000), 2.0, DELICATE),
        (petri_dish, "uranium petri dish", "tiny", (1200, 2000), 0.5, GLASS),
        (coffee_cup, "coffee cup", "tiny", (2000, 3000), 0.65, GLASS),
        (keycard, "keycard", "tiny", (250, 500), 0.8, STRONGEST),
        (stapler, "stapler", "tiny", (500, 650), 0.5, STRONG),
        (phone, "satellite phone", "tiny", (1200, 2000), 0.5, NORMAL),
        (sample, "sample", "small", (2000, 3000), 1.0, GLASS),
        (laptop, "laptop", "small", (2000, 3000), 1.0, DELICATE),
        (camera, "camera", "small", (2000, 3000), 1.0, STRONG),
        (bonsai, "bonsai", "small", (850, 1100), 1.0, DELICATE),
        (six_samples, "six samples", "medium", (2000, 3000), 2.0, STRONG),
        (printer, "3D printer", "medium", (5500, 7500), 3.0, NORMAL),
        (ice_saw, "ice saw", "medium", (3500, 4500), 1.0, STRONG),
        (flamethrower, "flamethrower", "medium", (3500, 4500), 3.0, NORMAL),
        (extinguisher, "fire extinguisher", "medium", (3500, 4500), 1.5, NORMAL),
        (gas_bottle, "gas bottle", "medium", (3500, 4500), 1.0, NORMAL),
    ]
    kinds = {}
    for build, name, size, worth, mass, tough in table:
        model, solids, hold, *looks = build()
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    kinds["cryo pod"] = cryo_pod()
    return kinds


GOODS = _kinds()
