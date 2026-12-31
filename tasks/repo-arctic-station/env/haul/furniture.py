"""What stands in the rooms. Every piece has its back at y = 0, reaches into the room along y, and
is centred on x = 0. Some of them have spots where a valuable may stand.

Where a picture shows open space, under a table for example, nothing is solid. Only the low gaps
under cabinets, sofas and beds are filled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple
from haul.paint import Paint
from haul.shapes import Box, Model, block, rounded_block


class Spot(NamedTuple):
    at: tuple[float, float, float]
    size: str  # of what may stand there


class Glow(NamedTuple):
    """A light that belongs to a piece."""

    at: tuple[float, float, float]
    radius: float
    colour: tuple[float, float, float]
    strength: float


@dataclass(frozen=True)
class Piece:
    name: str
    model: Model
    solids: list[Box]
    width: float
    depth: float
    spots: tuple[Spot, ...] = ()
    glows: tuple[Glow, ...] = field(default=())
    high: Model = field(default_factory=list)  # what of it is hidden, as upper walls are, from cameras outside


def _slab(x0, x1, y0, y1, z0, z1, round_by=0.0):
    half = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    middle = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return rounded_block(half, round_by, middle) if round_by else block(half, middle)


def _solid(x0, x1, y0, y1, z0, z1) -> Box:
    half = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    return Box(half, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


# ---------------------------------------------------------------- along the walls


def replace_shade(colour: Paint, factor: float) -> Paint:
    return colour._replace(**{k: min(1.0, getattr(colour, k) * factor) for k in ("red", "green", "blue")})
