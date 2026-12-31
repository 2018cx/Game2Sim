"""Tools for what cameras see of the goods: turned and printed surfaces, sculptures, and hair.
haul.places.station_goods uses them. All of it is only for the eye.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
from scipy.spatial import Delaunay

from haul import fine
from haul.forms import blades
from haul.paint import Paint
from haul.shapes import Mesh, Model, Part, Skin, join
from haul.stuff import wide_of


# ---------------------------------------------------------------- tools


def skin(grid, colour: Paint, around=True) -> Part:
    """A surface through rows of points, as `fine.net` has them, on which the photograph runs on without a seam."""
    g = np.asarray(grid, dtype=float)
    if around:
        g = np.concatenate([g[:, -1:], g, g[:, :2]], axis=1)
    out = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
    if around:
        g, out = g[:, 1:-1], out[:, 1:-1]
    out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-15)
    for end, near in ((0, 1), (-1, -2)):  # where all of a row is one point
        if np.ptp(g[end], axis=0).max() < 1e-7:
            out[end] = out[near, : -1 if around else None].mean(axis=0)
            out[end] /= max(float(np.linalg.norm(out[end, 0])), 1e-9)
    wide, along = wide_of(colour), np.linalg.norm(np.diff(g, axis=1), axis=2)
    times, place = float(along.sum(axis=1).max()) / wide[0], np.linspace(0, 1, g.shape[1])
    if around:  # a whole number of times, or once there and back
        u = place * round(times) if times >= 1 else times * (0.5 - np.abs(place - 0.5))
    else:
        u = np.concatenate([[0], np.cumsum(along[along.sum(axis=1).argmax()])]) / wide[0]
    up = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(axis=1))]) / wide[1]
    uv = np.dstack(np.broadcast_arrays(u[None], up[:, None]))
    return Part(Skin(g.reshape(-1, 3), fine.net(g)[1], uv.reshape(-1, 2), out.reshape(-1, 3)), colour._replace(lay="own"))


def polar(r, a, z) -> np.ndarray:
    """Points from radii, angles and heights, in as many rows and columns as these have together."""
    return np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), axis=-1)


def spun(line, colour: Paint, sides=96, relief: Callable | None = None) -> Part:
    """Turned from (radius, height) points that go up on its outside. `relief` gets angles, radii and heights and says
    how far the surface stands out there."""
    line, a = np.asarray(line, dtype=float), np.arange(sides) * math.tau / sides
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    out = relief(a[None], line[:, :1], line[:, 1:]) if relief else 0.0
    r, z = line[:, :1] + out * way[:, 1:], line[:, 1:] - out * way[:, :1]
    return skin(polar(r, a, z), colour)


def many(mesh: Mesh, at, out=(0, 0, 1.0), turn=0.0, size=1.0) -> Mesh:
    """Copies of something small that stands on z = 0, put on places where a surface faces `out`. Its y is up there."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    at = np.asarray(at, dtype=float)
    z = np.broadcast_to(np.asarray(out, dtype=float), at.shape)
    z = z / np.linalg.norm(z, axis=1, keepdims=True)
    x = np.column_stack([-z[:, 1], z[:, 0], np.zeros(len(z))])
    long = np.linalg.norm(x, axis=1, keepdims=True)
    x = np.where(long > 1e-6, x / np.maximum(long, 1e-9), (1.0, 0, 0))
    y = np.cross(z, x)
    c, s = np.cos(np.broadcast_to(turn, len(at)))[:, None], np.sin(np.broadcast_to(turn, len(at)))[:, None]
    x, y = c * x + s * y, c * y - s * x
    size = np.broadcast_to(size, len(at))[:, None, None]
    points = at[:, None] + size * (v[None, :, :1] * x[:, None] + v[None, :, 1:2] * y[:, None] + v[None, :, 2:] * z[:, None])
    return points.reshape(-1, 3), (f[None] + len(v) * np.arange(len(at))[:, None, None]).reshape(-1, 3)


def laid(mesh: Skin | None, colour: Paint) -> Model:
    """A smooth surface that keeps its own normals, with the photograph laid onto it from three sides."""
    if mesh is None or not len(mesh[1]):
        return []
    v, f = mesh
    way, wide, found = np.abs(mesh.normals[f].sum(axis=1)).argmax(axis=1), wide_of(colour), []
    for k, other in enumerate(([1, 2], [0, 2], [0, 1])):
        used, faces = np.unique(f[way == k], return_inverse=True)
        if len(used):
            found.append(Skin(v[used], faces.reshape(-1, 3), v[used][:, other] / wide, mesh.normals[used]))
    return [Part(join(*found), colour._replace(lay="own"))]


def as_skin(mesh: Mesh) -> Skin:
    """Any mesh with one smooth normal for each point."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    return Skin(v, f, np.zeros((len(v), 2)), fine.outward(v, f))


# Sculptures. All of these measure in millimetres.


def blended(far, soft: float) -> np.ndarray:
    """Bodies that have grown together, from how far places are outside of each one."""
    far = np.asarray(far)
    least = far.min(axis=0)
    return least - soft * np.log(np.exp((least - far) / soft).sum(axis=0))


def lumps(p: np.ndarray, balls=(), rods=(), soft=3.0) -> np.ndarray:
    """How far places are outside of balls (middle, radii) and rods (both ends, both radii) that have grown together."""
    found = []
    for at, radii in balls:
        q = (p - np.float32(at)) / np.float32(radii)
        k = np.sqrt((q * q).sum(axis=1) + 1e-6)
        q = q / np.float32(radii)
        found.append(k * (k - 1) / np.sqrt((q * q).sum(axis=1) + 1e-9))
    for a, b, start, end in rods:
        way, q = np.float32(np.subtract(b, a)), p - np.float32(a)
        t = np.clip(q @ way / (way @ way), 0, 1)
        q = q - t[:, None] * way
        found.append(np.sqrt((q * q).sum(axis=1)) - (start + (end - start) * t))
    return blended(found, soft)


def _onto(v: np.ndarray, far: Callable, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """Places near a surface moved onto it, and which way it faces there."""
    here, step = far(v), np.float32(0.12 * cell)
    slope = np.stack([far(v + step * np.eye(3, dtype=np.float32)[k]) - here for k in range(3)], axis=1) / step
    v = v - np.clip(here / np.maximum((slope * slope).sum(axis=1), 0.05), -cell, cell)[:, None] * slope
    return v, slope / np.maximum(np.linalg.norm(slope, axis=1, keepdims=True), 1e-9)


def cast(far: Callable, low, high, cell: float) -> Skin:
    """The surface of a sculpture, from a function that says how far places are outside of it. In metres."""
    counts = [2 * math.ceil((b - a) / cell / 2) + 5 for a, b in zip(low, high)]
    start = np.array(low, dtype=np.float32) - 2 * cell
    p = np.stack(np.meshgrid(*(start[k] + cell * np.arange(n, dtype=np.float32) for k, n in enumerate(counts)), indexing="ij"), axis=3).astype(np.float32)
    value = np.empty(counts, dtype=np.float32)  # roughly at first, then exactly wherever the surface is near
    value[::2, ::2, ::2] = far(p[::2, ::2, ::2].reshape(-1, 3)).reshape(value[::2, ::2, ::2].shape)
    value[1::2, ::2, ::2] = (value[:-1:2, ::2, ::2] + value[2::2, ::2, ::2]) / 2
    value[:, 1::2, ::2] = (value[:, :-1:2, ::2] + value[:, 2::2, ::2]) / 2
    value[:, :, 1::2] = (value[:, :, :-1:2] + value[:, :, 2::2]) / 2
    near = np.abs(value) < 1.8 * cell
    value[near] = far(p[near])
    inside = value < 0
    inside[[0, -1]] = inside[:, [0, -1]] = inside[:, :, [0, -1]] = False  # what goes on beyond the space that was given is closed there
    count = sum(inside[i : i - 1 or None, j : j - 1 or None, k : k - 1 or None].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1))
    mixed = (count > 0) & (count < 8)
    number = np.cumsum(mixed.ravel()).reshape(mixed.shape) - 1
    v, quads = start + cell * (np.argwhere(mixed).astype(np.float32) + 0.5), []
    for axis in range(3):
        b, c = (axis + 1) % 3, (axis + 2) % 3
        first, second = (np.take(inside, range(k, inside.shape[axis] - 1 + k), axis) for k in (0, 1))
        at = np.argwhere(first != second)
        cells = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = at.copy()
            q[:, b] -= db
            q[:, c] -= dc
            cells.append(number[tuple(q.T)])
        quad = np.column_stack(cells)
        quads.append(np.where(first[tuple(at.T)][:, None], quad, quad[:, ::-1]))
    quads = np.concatenate(quads)
    one, other = quads.ravel(), np.roll(quads, -1, axis=1).ravel()
    near = np.maximum(np.bincount(one, minlength=len(v)), 1)[:, None]
    for turn in range(3):
        if turn:  # spread evenly, then back onto the surface
            v = (np.stack([np.bincount(one, v[other, k], len(v)) for k in range(3)], axis=1) / near).astype(np.float32)
        v, out = _onto(v, far, cell)
    return Skin(v.astype(float) / 1000, np.concatenate([quads[:, :3], quads[:, [0, 2, 3]]]), np.zeros((len(v), 2)), out.astype(float))


def scanned(model: Model) -> bool:
    """Whether the photographs and scans are on this computer."""
    return all(isinstance(p.mesh, Skin) for p in model)


# ---------------------------------------------------------------- tiny


def _filled(p: np.ndarray, outline=None) -> np.ndarray:
    """Triangles that fill an outline, which may have dents, between its own corners or between these points."""
    f = Delaunay(p).simplices
    f = f[within(p[f].mean(axis=1), p if outline is None else outline)]
    a, b, c = p[f].transpose(1, 0, 2)
    left = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) > 0
    return np.where(left[:, None], f, f[:, ::-1])


def within(points: np.ndarray, outline: np.ndarray) -> np.ndarray:
    """Which places are inside of an outline."""
    p, a = np.asarray(points), np.asarray(outline)
    b = np.roll(a, -1, axis=0)
    x, y = p[:, :1], p[:, 1:]
    crosses = (a[:, 1] > y) != (b[:, 1] > y)
    rise = np.where(a[:, 1] == b[:, 1], 1.0, b[:, 1] - a[:, 1])
    return (crosses & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / rise)).sum(axis=1) % 2 == 1


# ---------------------------------------------------------------- small


def ribbons(lines, wide, lift) -> Mesh:
    """Printed lines: lines x places x 2, so `wide`, laid onto the surface whose height `lift` tells."""
    p = np.asarray(lines, dtype=float)
    along = np.gradient(p, axis=1)
    side = np.stack([-along[..., 1], along[..., 0]], axis=2)
    side *= (np.broadcast_to(wide, p.shape[:2]) / 2)[..., None] / np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-12)
    v = np.stack([p - side, p + side], axis=2)  # lines x places x 2 x 2
    count, steps = p.shape[:2]
    i, j = (n.ravel() for n in np.mgrid[:count, : steps - 1])
    a = 2 * (i * steps + j)
    v = v.reshape(-1, 2)
    return np.column_stack([v, lift(v[:, 0], v[:, 1])]), np.vstack([np.column_stack([a, a + 2, a + 3]), np.column_stack([a, a + 3, a + 1])])


def combed(mesh: Mesh, way, count: int, long: float, seed: int, wide=0.00022, keep=None) -> Mesh:
    """Hairs all over a surface. They lie down the way that `way` says for a place, and no two are alike."""
    rng, (v, f) = np.random.default_rng(seed), mesh
    corners = np.asarray(v)[np.asarray(f)]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    some, share = rng.choice(len(f), count, p=area / area.sum()), rng.dirichlet((1, 1, 1), count)
    at = np.einsum("ij,ijk->ik", share, corners[some])
    out = np.einsum("ij,ijk->ik", share, mesh.normals[np.asarray(f)[some]])
    if keep is not None:
        good = keep(at)
        at, out = at[good], out[good]
    lie = way(at)
    lie = lie - out * (lie * out).sum(axis=1, keepdims=True)
    return blades(at - 0.0004 * out, 0.62 * out + lie + rng.normal(0, 0.22, at.shape), long * rng.uniform(0.55, 1.15, len(at)), rng, wide)
