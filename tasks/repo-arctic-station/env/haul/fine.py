"""Surfaces with very many points, for things that are looked at from close by: turned and dented ones, scans that
are pressed into the shape of something plain, and what grows on them. All of it is only seen, never felt.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from functools import cache

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

from haul.paint import Paint
from haul.shapes import Mesh, Model, Part, Skin, join, parted
from haul.stuff import _noise


# ---------------------------------------------------------------- surfaces with many points


def net(p: np.ndarray, around=False) -> Mesh:
    """A surface through rows of points. It looks outwards if they run against the clock, seen from above, and every row
    lies over the one before. `around` joins both ends of each row."""
    rows, columns = p.shape[:2]
    i, j = (n.ravel() for n in np.mgrid[: rows - 1, : columns if around else columns - 1])
    a, b = i * columns + j, i * columns + (j + 1) % columns
    return p.reshape(-1, 3), np.vstack([np.column_stack([a, b, b + columns]), np.column_stack([a, b + columns, a + columns])])


@cache
def globe(n: int) -> Mesh:
    """A ball with a radius of 1 and 12 n² triangles of about the same size."""
    a = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    x, y = np.meshgrid(a, a, indexing="ij")
    one = np.ones_like(x)
    v, f = join(*(net(np.stack(side, axis=2)) for side in ((y, x, one), (x, y, -one), (one, y, x), (-one, x, y), (x, one, y), (y, -one, x))))
    v, same = np.unique((v / np.linalg.norm(v, axis=1, keepdims=True)).round(9), axis=0, return_inverse=True)
    return v, same.ravel()[f]


def lathe(line, sides=96) -> Mesh:
    """Turned from (radius, height) points that go up on its outside."""
    line, a = np.asarray(line, dtype=float), np.arange(sides) * math.tau / sides
    return net(np.stack([line[:, :1] * np.cos(a), line[:, :1] * np.sin(a), np.repeat(line[:, 1:], sides, axis=1)], axis=2), True)


def outward(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Which way a surface faces at each of its points. Points at the same place count as one."""
    where = np.unique(v.round(6), axis=0, return_inverse=True)[1].ravel()
    flat, corners = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), where[f]
    out = np.stack([sum(np.bincount(corners[:, k], flat[:, axis], where.max() + 1) for k in range(3)) for axis in range(3)], axis=1)
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12))[where]


def humps(p: np.ndarray, wide: float, seed: int, times=3) -> np.ndarray:
    """Uneven relief between about -1 and 1, with humps that are so `wide` and smaller ones on them."""
    return sum((2 * _noise(p / (wide / 2**k), seed + k) - 1) / 1.7**k for k in range(times))


def folds(p: np.ndarray, wide: float, seed: int, sharp=0.18) -> np.ndarray:
    """1 along crooked lines that part a surface into fields so `wide`, and 0 away from them."""
    return np.exp(-(((2 * _noise(p / wide, seed) - 1) / sharp) ** 2))


def shaded(mesh: Mesh, number: np.ndarray, paints: Sequence[Paint]) -> Model:
    """A mesh whose faces have different paints, by their numbers. Or by those of its points: whole numbers, or, for two
    paints that meet in a clean line, any number between 0 and 1 that passes 0.5 where the second one begins."""
    v, f, number = np.asarray(mesh[0]), np.asarray(mesh[1]), np.asarray(number)
    if number.dtype.kind == "f" and len(number) == len(v):
        return [Part(half, colour) for half, colour in zip(parted(mesh, number - 0.5), paints) if half is not None]
    number = np.median(number[f], axis=1) if len(number) == len(v) else number
    return [Part((v, f[number == k]), colour) for k, colour in enumerate(paints) if (number == k).any()]


def patchy(field: np.ndarray, above: float) -> np.ndarray:
    """For `shaded`: the second paint begins where a field of the points passes some height."""
    return np.clip(0.5 + np.asarray(field, dtype=float) - above, 0, 1)


# ---------------------------------------------------------------- scans, and what grows on them


def reach(points: np.ndarray, ways: np.ndarray, sharp=0.0) -> np.ndarray:
    """How far the hull of some points around the origin extends, each way. With `sharp` its edges are rounded
    off, the less the higher that is."""
    planes = np.unique(ConvexHull(points).equations.round(5), axis=0)
    toward = np.maximum(ways @ (planes[:, :-1] / -planes[:, -1:]).T, 0)
    return 1 / (toward.max(axis=1) if not sharp else (toward**sharp).sum(axis=1) ** (1 / sharp))


def centre(body: Mesh) -> np.ndarray:
    return (body[0].min(axis=0) + body[0].max(axis=0)) / 2


def worn(body: Mesh, n=44, sharp=12.0) -> Mesh:
    """A convex body with round edges and many points."""
    ways, f = globe(n)
    return centre(body) + ways * reach(body[0] - centre(body), ways, sharp)[:, None], f


def thinned(mesh: Skin, cell: float) -> Skin:
    """A scan with fewer triangles: all its corners within the same small cube become one."""
    v, f = mesh
    links = coo_matrix((np.ones(2 * len(f)), (f[:, :2].T.ravel(), f[:, 1:].T.ravel())), (len(v), len(v)))
    piece = connected_components(links, directed=False)[1]  # of the photograph, which is cut up
    where = np.unique(np.floor(v / cell).astype(int), axis=0, return_inverse=True)[1].ravel()
    key, mine = np.unique(np.column_stack([where, piece]), axis=0, return_inverse=True)

    def mean(x, by):
        return np.stack([np.bincount(by, column) for column in x.T], axis=1) / np.maximum(np.bincount(by), 1)[:, None]

    f = mine.ravel()[f]
    a, b, c = key[f, 0].T
    n = mean(mesh.normals, mine.ravel())
    return Skin(mean(v, where)[key[:, 0]], f[(a != b) & (b != c) & (c != a)], mean(mesh.uv, mine.ravel()), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))
