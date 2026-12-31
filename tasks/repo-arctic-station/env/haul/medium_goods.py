"""More tools for what cameras see of the goods: surfaces in several tones, bars with oval sections, and labels
around something turned. All of it is only for the eye.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from haul import fine
from haul.hardware import bent, finer
from haul.paint import Paint
from haul.shapes import Mesh, Model, Part, Skin
from haul.small_goods import polar, skin
from haul.stuff import real

ACROSS = math.pi / 2


# ---------------------------------------------------------------- tools


def shades(name: str, first: str, last: str, count: int, rough=(0.3, 0.6), **more) -> list[Paint]:
    """A photograph in so many tones from one colour to another, for `toned`."""
    a, b = (np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)]) for c in (first, last))
    return [real(name, "".join(f"{round(x):02x}" for x in a + (b - a) * t), rough=rough[0] + (rough[1] - rough[0]) * t, **more) for t in np.linspace(0, 1, count)]


def line(points, step=0.0030, soft=0.0005) -> np.ndarray:
    """An outline for `spun` with its corners a little rounded off."""
    return finer(bent(points, soft, 3), step)


def _sides(t: np.ndarray, level: float) -> tuple[np.ndarray, np.ndarray]:
    """Triangles, each with three rows of numbers, cut where the last number reaches a level: what is below it, and what is above."""
    over = t[:, :, -1] > level
    count, low, high = over.sum(axis=1), [t[~over.any(axis=1)]], [t[over.all(axis=1)]]
    for n, one, two in ((1, high, low), (2, low, high)):
        first = (over[count == n] == (n == 1)).argmax(axis=1)  # the corner that is alone on its side
        a, b, c = np.take_along_axis(t[count == n], ((first[:, None] + np.arange(3)) % 3)[:, :, None], 1).transpose(1, 0, 2)
        ab, ac = (a + (level - a[:, -1:]) / (q[:, -1:] - a[:, -1:]) * (q - a) for q in (b, c))
        one.append(np.stack([a, ab, ac], axis=1))
        two += [np.stack([ab, b, c], axis=1), np.stack([ab, c, ac], axis=1)]
    return np.concatenate(low), np.concatenate(high)


def toned(part: Part, value, colours: Sequence[Paint | None]) -> Model:
    """A surface in several tones: the first where a value at its points is 0, the last where it is 1, with a clean line
    between each two. Where the tone is None there is nothing."""
    mesh, model = part.mesh, []
    rest = np.column_stack([mesh[0], mesh.normals, mesh.uv, np.clip(value, 0, 0.9999) * len(colours)])[mesh[1]]
    for k, colour in enumerate(colours):
        some, rest = _sides(rest, k + 1.0)
        if colour and len(some):
            rows, f = np.unique(some.reshape(-1, 9).round(8), axis=0, return_inverse=True)
            n = rows[:, 3:6] / np.maximum(np.linalg.norm(rows[:, 3:6], axis=1, keepdims=True), 1e-9)
            model.append(Part(Skin(rows[:, :3], f.reshape(-1, 3), rows[:, 6:8], n), colour._replace(lay="own")))
    return model


def ovals(path, tall, wide, sides=24, up=(0, 1.0, 0)) -> np.ndarray:
    """Rows of points around a line, for `skin`: half as `wide` along `up` and half as `tall` across it."""
    p = np.asarray(path, dtype=float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    one = np.asarray(up, dtype=float) - way * (way @ np.asarray(up, dtype=float))[:, None]
    one /= np.linalg.norm(one, axis=1, keepdims=True)
    a = np.arange(sides) * math.tau / sides
    tall, wide = (np.broadcast_to(x, len(p))[:, None, None] for x in (tall, wide))
    return p[:, None] + wide * np.cos(a)[:, None] * one[:, None] + tall * np.sin(a)[:, None] * np.cross(way, one)[:, None]


def limb(path, tall, wide, colour: Paint, sides=24, up=(0, 1.0, 0)) -> Part:
    """A bar with oval sections along a line, closed at both ends."""
    rows = ovals(path, tall, wide, sides, up)
    return skin(np.concatenate([rows[:1].mean(axis=1, keepdims=True) + 0 * rows[:1], rows, rows[-1:].mean(axis=1, keepdims=True) + 0 * rows[:1]]), colour)


def wrapped(mesh: Mesh, outline, turn=0.0, high=0.0) -> Mesh:
    """What lies on z = 0, bent around something that is turned from an outline: its x runs around that and its y up along it,
    from a place at an angle and a height."""
    edge = np.asarray(outline, dtype=float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    way = np.gradient(edge, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    v = np.asarray(mesh[0], dtype=float)
    r, z, dr, dz = (np.interp(np.interp(high, edge[:, 1], far) + v[:, 1], far, column) for column in (*edge.T, *way.T))
    a = turn + v[:, 0] / np.maximum(r, 1e-4)
    out = polar(dz, a, -dr)
    p = polar(r, a, z) + v[:, 2:] * out
    if not isinstance(mesh, Skin):
        return p, mesh[1]
    n = mesh.normals
    return Skin(p, mesh[1], mesh.uv, n[:, :1] * polar(1.0, a + ACROSS, 0 * a) + n[:, 1:2] * polar(dr, a, dz) + n[:, 2:] * out)


def dome(radius: float, high: float, sides=10) -> Mesh:
    """The head of a rivet, or a pearl."""
    a = np.linspace(0, ACROSS, 2 + sides // 5)
    return fine.lathe([(radius, -0.3 * high), *((radius * math.cos(t), high * math.sin(t)) for t in a)], sides)
