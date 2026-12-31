"""What a valuable is: its looks, what of it is solid, and where a hand can hold it. Every thing stands on z = 0.

The goods of this level are in haul.places.station_goods.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from haul.rules import Toughness
from haul.shapes import Box, Mesh, Model, bounds, cylinder, ellipsoid, tube, turned
from haul.stuff import real

GOLD = real("Metal048C", "ecc878", rough=0.26)
SILVER = real("Metal049A", "d9d7d2", rough=0.16)
WOOD = real("wood_table_worn", "6e4628", rough=0.5, wide=0.45)
PAPER = real("Paper005", "d8c598", rough=0.9)


@dataclass(frozen=True)
class Hold:
    """Where two fingers that point down can hold a thing."""

    at: tuple[float, float, float]
    width: float
    across: float | None = None  # direction in which the fingers close; None if all are the same


@dataclass(frozen=True)
class Kind:
    name: str
    size: str
    worth: tuple[int, int]  # dollars
    mass: float  # kg
    tough: Toughness
    hold: Hold
    model: Model
    solids: tuple[Box | Mesh, ...]
    surface: str = "plain"  # what it slides on
    # Only big things have these, which nobody can lift. They stand on wheels and look along x.
    castors: tuple = ()  # wheels that roll and swivel freely: the radius and the middle of each
    bar: tuple[float, float, float] | None = None  # where a hand holds it to push it, as it does the cart
    looks: Model = ()  # what cameras see of it, where that is something finer than `model`, which all sums go by

    @property
    def seen(self) -> Model:
        return self.looks or self.model

    @property
    def height(self) -> float:
        return float(bounds(self.model)[1][2])

    @property
    def radius(self) -> float:
        """Around its own upright axis."""
        points = np.concatenate([part.mesh[0] for part in self.model])
        return float(np.max(np.linalg.norm(points[:, :2], axis=1)))

    @property
    def reach(self) -> float:
        """The farthest that it extends from its middle."""
        low, high = bounds(self.model)
        return float(np.linalg.norm(high - low) / 2)


# ---------------------------------------------------------------- building with a lathe


def smooth(points: Sequence[tuple[float, float]], steps: int = 5) -> np.ndarray:
    """A curved line through (radius, height) points."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(
                (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
                / 2
            )
    return np.maximum(np.array([*out, p[-2]]), (0.0, 0.0))


def full(points, curved=True, sides=40) -> Mesh:
    """Turned and filled."""
    line = smooth(points) if curved else np.asarray(points, dtype=float)
    return turned([(0, line[0][1]), *map(tuple, line), (0, line[-1][1])], sides)


def hollow(points, wall=0.004, curved=True, sides=40) -> Mesh:
    """Turned, open at the top."""
    line = smooth(points) if curved else np.asarray(points, dtype=float)
    floor = line[0][1] + wall
    inside = [(max(r - wall, 0.002), max(z, floor)) for r, z in line[::-1] if r - wall > 0.002]
    return turned([(0, line[0][1]), *map(tuple, line), *inside, (0, inside[-1][1])], sides)


def stack(points, sides=16) -> list[Mesh]:
    """The solid shape of something turned: one piece for each part of its outline."""
    return [
        cylinder(low[0], (high[1] - low[1]) / 2, (0, 0, (low[1] + high[1]) / 2), sides, high[0])
        for low, high in zip(points, points[1:])
        if high[1] - low[1] > 1e-4
    ]


def ball(radius, center=(0, 0, 0), sides=12) -> Mesh:
    radii = np.broadcast_to(radius, 3)
    return ellipsoid(radii, center, rings=7, sides=sides)


# ---------------------------------------------------------------- medium


def _handle(length: float, foot: float, top: float) -> tuple[Mesh, list[Box]]:
    """A bar to carry something by, along x."""
    rise = [(-length, 0, foot), (-length, 0, top - 0.006), (-length + 0.010, 0, top), (length - 0.010, 0, top), (length, 0, top - 0.006), (length, 0, foot)]
    solids = [Box((length, 0.008, 0.008), (0, 0, top)), *(Box((0.007, 0.007, (top - foot) / 2), (s * length, 0, (top + foot) / 2)) for s in (1, -1))]
    return tube(rise, 0.0078, 12), solids
