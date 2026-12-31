"""What joiners, plasterers and upholsterers make: panels, mouldings, carvings, cushions, curtains and covers.
All of it is only seen, never felt.

If nothing else is said, a shape is something on a wall: x goes along the wall, z up, and it looks along y.
"""

from __future__ import annotations

import math

import numpy as np

from haul.paint import Paint
from haul.shapes import Mesh, Part, Skin, _skin, prism


def woven(v, n: int, k: int, closed=False) -> Mesh:
    """Faces between n lines of k points each. They look along y if the lines follow each other along x and their points go up."""
    i, j = (each.ravel() for each in np.meshgrid(np.arange(n if closed else n - 1), np.arange(k - 1), indexing="ij"))
    a, b = i * k + j, (i + 1) % n * k + j
    return v, np.vstack([np.column_stack([a, a + 1, b + 1]), np.column_stack([a, b + 1, b])])


def moulding(line, x0, x1, corners=(0, 0)) -> Mesh:
    """A strip along x. `line` goes all around its cross section, as places (y, z). With `corners` its ends are cut
    askew, to go on around a corner that sticks out."""
    p = np.asarray(line, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    v, f = prism(p, x0, x1)
    way = np.roll(p, -1, axis=0) - p
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    spots = p.min(axis=0) + np.ptp(p, axis=0) * (np.stack(np.mgrid[:24, :24], axis=2).reshape(-1, 1, 2) + 0.5) / 24
    v[2 * len(p) :, :2] = spots[((spots - p) * out).sum(axis=2).max(axis=1).argmin(), 0]  # the whole outline can be seen from there
    v = v[:, [2, 0, 1]]
    v[:, 0] += np.where(v[:, 0] < (x0 + x1) / 2, -corners[0], corners[1]) * v[:, 1]
    return v, f


def picture(stuff: Paint, part, outline, y) -> Part:
    """A part of a photograph (its left, right, low and high end, from 0 to 1) within an outline on something that looks along y."""
    p = np.asarray(outline, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) > 0:
        p = p[::-1]
    low, high = p.min(axis=0), p.max(axis=0)
    p = np.vstack([(low + high) / 2, p])
    x, z = ((p - low) / (high - low)).T
    left, right, bottom, top = part
    uv = np.column_stack([right + (left - right) * x, bottom + (top - bottom) * z])  # who looks at it has x to the left
    faces = [(0, k, k % (len(p) - 1) + 1) for k in range(1, len(p))]
    return Part(Skin(np.column_stack([p[:, 0], np.full(len(p), float(y)), p[:, 1]]), faces, uv, np.tile((0.0, 1.0, 0.0), (len(p), 1))), stuff._replace(lay="own"))


def cushion(x, y, z, at=(0.0, 0.0, 0.0), sides=44) -> Mesh:
    """Upholstery, half as wide, deep and high as that: round at its edges, and swelling to the middle."""
    a = np.arange(sides) * math.tau / sides
    edge = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.28 * x, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.28 * y])
    steps = ((0.03, -1.0), (0.0, -0.8), (0.0, 0.0), (0.012, 0.30), (0.04, 0.52), (0.09, 0.68), (0.19, 0.82), (0.37, 0.93), (0.64, 0.985), (0.9, 1.0))
    return loft([np.column_stack([edge * (1 - inward), np.full(sides, up * z)]) + at for inward, up in steps])


def tiled(outlines, at=((0.0, 0.0),), depth: float = 0.0, lying: bool = False) -> Mesh:
    """Shapes without thickness, each at many places: on a wall and looking along y, or lying on a floor."""
    points, faces, count = [], [], 0
    for outline in outlines:
        p = np.asarray(outline, dtype=float)
        area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        if (area > 0) != lying:
            p = p[::-1]
        fan = np.array([[0, i, i + 1] for i in range(1, len(p) - 1)])
        for shift in at:
            q, flat = p + np.asarray(shift, dtype=float), np.full(len(p), depth)
            points.append(np.column_stack([q, flat] if lying else [q[:, 0], flat, q[:, 1]]))
            faces.append(fan + count)
            count += len(p)
    return np.concatenate(points), np.concatenate(faces)


def disc(x, z, a, b=None, n=18) -> list[tuple[float, float]]:
    b = a if b is None else b
    return [(x + a * math.cos(t), z + b * math.sin(t)) for t in np.arange(n) * math.tau / n]


def loft(rows) -> Mesh:
    """A skin over outlines from low to high, each going around to the left seen from above."""
    rows = [np.asarray(row, dtype=float) for row in rows]
    return _skin(np.concatenate(rows), len(rows), len(rows[0]))
