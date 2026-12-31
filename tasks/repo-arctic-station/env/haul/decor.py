"""The sizes of walls and doors, the lamp in its cage, and oil on the floors. None of it is solid.

On a wall x goes along it, z goes up, and it looks along y. y = 0 is the middle of the wall, and whoever looks at it has
x to the left.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.joinery import woven
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, cylinder, join, moved, parted, ring, split, tube, turned
from haul.stuff import real

WALL, WALL_HIGH, DOOR_HIGH, DOOR_WIDE = 0.12, 2.6, 2.15, 1.30
CUT = 1.0  # walls above this height are left out in pictures from above
FACE = WALL / 2 - 0.001  # how far out the face of a wall is
IRON = real("Metal028", "2b2b2b", rough=0.5)
# What old engines leave behind: from its edge inwards, up to where, how dark and with how much of its colour
OIL = paint("17140f"), ((-0.20, 1.0, 0.0), (-0.12, 0.99, 0.03), (-0.04, 0.97, 0.07), (0.06, 0.945, 0.12), (0.20, 0.92, 0.18), (9.0, 0.90, 0.25))


# ---------------------------------------------------------------- oil on the floors


def _within(mesh: Mesh, x0, x1, z0, z1) -> Mesh | None:
    """What of something flat on a wall lies between these lines."""
    for axes, low, high in (((0, 1, 2), z0, z1), ((2, 1, 0), x0, x1)):
        mesh = mesh and split((np.asarray(mesh[0])[:, axes], mesh[1]), low)[1]
        mesh = mesh and split(mesh, high)[0]
        mesh = mesh and (mesh[0][:, axes], mesh[1])
    return mesh


def darker(colour: Paint, share: float) -> Paint:
    return colour._replace(red=share * colour.red, green=share * colour.green, blue=share * colour.blue)


def mixed(colour: Paint, other: Paint, share: float) -> Paint:
    """A colour with so much of another one in it."""
    return colour._replace(**{k: (1 - share) * getattr(colour, k) + share * getattr(other, k) for k in ("red", "green", "blue")})


def _clouds(x, z, number: int) -> np.ndarray:
    """A number around 0 for each place on a wall, which changes slowly and unevenly from one to the next."""
    rng = np.random.default_rng([number, 5])
    long, turn, start = 0.22 * 8 ** rng.random(10), rng.uniform(0, math.pi, 10), rng.uniform(0, math.tau, 10)
    return sum(w**0.5 * np.sin(math.tau / w * (x * math.cos(t) + z * math.sin(t)) + s) for w, t, s in zip(long, turn, start)) / math.sqrt(long.sum() / 2)


def stain(ground: Paint, x, z, wide, high, limits, rng) -> Model:
    """A stain of oil around this place, as far as it is within the limits. It is made as if on a wall, and haul.house lays it
    on the floor."""
    n, kind, model = 80, int(rng.integers(1000)), []
    a, b = (each.ravel() for each in np.meshgrid(np.linspace(-1.6, 1.6, n), np.linspace(-1.6, 1.6, n), indexing="ij"))
    rest = _within(woven(np.column_stack([x + wide * a, np.full(n * n, FACE + 0.0004), z + high * b]), n, n), *limits)
    for edge, dark, share in OIL[1]:
        if rest:
            p, q = (rest[0][:, 0] - x) / wide, (rest[0][:, 2] - z) / high
            under, rest = parted(rest, 1 - p * p - q * q + 0.45 * _clouds(0.8 * p, 0.8 * q, kind) + 0.10 * _clouds(2.6 * p, 2.6 * q, kind + 1) - edge)
            model += [Part(under, mixed(darker(ground, dark), OIL[0], share))] if under and share else []
    return model


# ---------------------------------------------------------------- the lamp


@cache
def cage_lamp() -> Model:
    """What gives the light of a dock and of the truck, seen from where it is fixed to the ceiling."""
    bars = [moved(tube([(0.106 * math.cos(t), 0, -0.036 - 0.112 * math.sin(t)) for t in np.linspace(0, math.pi, 15)], 0.003, 8), yaw=a) for a in (0, math.pi / 3, 2 * math.pi / 3)]
    glass = turned([(0.0, -0.135), (0.05, -0.128), (0.078, -0.10), (0.086, -0.036), (0.0, -0.036)], 32)
    return [Part(cylinder(0.135, 0.018, (0, 0, -0.018), 40), IRON), Part(glass, paint("fff1d8", rough=0.3, glow=2.6)), Part(join(*bars, ring(0.107, 0.004, (0, 0, -0.06), 40, 6)), real("Metal009", "8f9294", rough=0.38))]
