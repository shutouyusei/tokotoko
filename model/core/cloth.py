"""Surfaces of the body and the clothes: each is a function of (u around, v along) that becomes a solid, a cloth or a patch."""

import math
from typing import Callable, List, Optional, Sequence, Tuple

import numpy as np
from mathutils import Vector

from core.curves import spline
from core.grid import Grid
from core.mesh import LINE, Paints, Shape, sides, weld

At = Callable[[float, float], Vector]
Row = Sequence[float]
Place = Callable[[float, float], Tuple[float, float]]
Field = Callable[[Vector], float]  # a number for every place


def loft(rows: Sequence[Row], sag: Callable[[float, float], float] = lambda a, v: 0) -> At:
    """Column of rows (z, centre x, half width, front y, back y, squareness), top to bottom; u = 0 is the front, 1/4 her left."""

    def at(u: float, v: float) -> Vector:
        z, cx, w, f, b, n = spline(rows, v * (len(rows) - 1))
        a = 2 * math.pi * u
        s, c = math.sin(a), math.cos(a)
        return Vector(
            (
                cx + w * math.copysign(abs(s) ** (2 / n), s),
                (f + b) / 2 - (b - f) / 2 * math.copysign(abs(c) ** (2 / n), c),
                z - sag(a, v),
            )
        )

    return at


def row_at(rows: Sequence[Row], z: float) -> Tuple[float, List[float]]:
    """Height parameter and row of a loft at z."""
    lo, hi, k = 0.0, 1.0, len(rows) - 1
    for _ in range(26):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if spline(rows, mid * k)[0] > z else (lo, mid)
    return lo, spline(rows, lo * k)


def tube(path: Sequence[Row], radii: Sequence[Row], side: Vector = Vector((0, 1, 0))) -> At:
    """Tube along a spline; radii are (away from the body, along side); u = 0 points away from the body on her left."""

    def at(u: float, v: float) -> Vector:
        k = len(path) - 1
        p = Vector(spline(path, v * k))
        t = (Vector(spline(path, min(1, v + 0.01) * k)) - Vector(spline(path, max(0, v - 0.01) * k))).normalized()
        b = (side - t * t.dot(side)).normalized()
        r, q = spline(radii, v * (len(radii) - 1))
        return p + t.cross(b) * r * math.cos(2 * math.pi * u) + b * q * math.sin(2 * math.pi * u)

    return at


def normal(at: At, u: float, v: float, d: float = 0.004) -> Vector:
    """Unit normal; it points outward on a loft, and inward where u or v runs the other way."""
    du, dv = at(u + d, v) - at(u - d, v), at(u, min(1, v + d)) - at(u, max(0, v - d))
    return dv.cross(du).normalized()


def lifted(at: At, place: Callable[[float, float], Tuple[float, float]], lift: float) -> At:
    """Patch on another surface: place maps the patch to that surface, lift is its height above it."""
    return lambda u, v: at(*place(u, v)) + normal(at, *place(u, v)) * lift


def locate(at: At, x: float, z: float, start: Tuple[float, float]) -> Tuple[float, float]:
    """(u, v) of the point of a surface that has this x and z, found from a start nearby."""
    (u, v), d = start, 0.002
    for _ in range(12):
        p = at(u, v)
        a, b = (at(u + d, v) - p) / d, (at(u, v + d) - p) / d
        dx, dz, area = x - p.x, z - p.z, a.x * b.z - b.x * a.z
        u, v = u + (dx * b.z - b.x * dz) / area, v + (a.x * dz - a.z * dx) / area
    return u, v


def part(
    name: str,
    points: Sequence[Vector],
    shape: Shape,
    mats: Paints,
    line: Optional[str],
    th: float = LINE,
    uv: Optional[Callable] = None,
    sh: Optional[Field] = None,
    blush: Optional[Field] = None,
    normals: Optional[Sequence[Vector]] = None,
    both: bool = False,
    **options: object,
) -> None:
    """Weld a part, and its mirror image if both; sh and blush are functions of the position on her left side, options go to weld."""
    shadow, red = [sh(p) for p in points] if sh else None, [blush(p) for p in points] if blush else None
    for s, tag in sides(both):
        P = [Vector((s * p.x, p.y, p.z)) for p in points]
        weld(
            name + tag,
            P,
            shape,
            mats,
            line,
            th,
            uv=[uv(p) for p in P] if callable(uv) else uv,
            sh=shadow,
            blush=red,
            normals=[(s * n.x, n.y, n.z) for n in normals] if normals else None,
            **options,
        )


def solid(
    name: str,
    at: At,
    nu: int,
    nv: int,
    mats: Paints,
    line: str,
    th: float = LINE,
    paint: Optional[Callable[[float, float], int]] = None,
    uv: Optional[Callable] = None,
    sh: Optional[Field] = None,
    blush: Optional[Field] = None,
    both: bool = False,
    fit: Optional[Callable[[Vector], Vector]] = None,
    care: float = 1.0,
) -> None:
    """Closed body with flat ends; paint gives the material at (u, v), fit moves the finished points."""
    V = [at(i / nu, j / nv) for j in range(nv + 1) for i in range(nu)]
    grid, paint = Grid(nv + 1, nu, around=True, caps=True), paint or (lambda u, v: 0)
    cells = np.array([[paint((i + 0.5) / nu, (j + 0.5) / nv) for i in range(nu)] for j in range(nv)])
    part(
        name,
        [fit(p) for p in V] if fit else V,
        grid,
        mats,
        line,
        th,
        uv,
        sh,
        blush,
        both=both,
        cells=cells,
        ends=(paint(0, 0), paint(0, 1)),
        care=[care] * len(V),
    )


def shell(
    name: str,
    at: At,
    nu: int,
    nv: int,
    thick: float,
    mats: Paints,
    line: str,
    th: float = LINE,
    closed: bool = False,
    paint: Optional[Callable[[str, float, float], int]] = None,
    sh: Optional[Field] = None,
    both: bool = False,
) -> None:
    """Cloth with thickness and rounded edges, open or closed around; paint gets 'outer', 'inner' or 'edge' with (u, v)."""
    n = nu if closed else nu + 1
    P = np.array([[at(i / nu, j / nv) for i in range(n)] for j in range(nv + 1)])
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1) if closed else np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    T = dv / (np.linalg.norm(dv, axis=2, keepdims=True) + 1e-12)
    back = P - N * thick
    # one loop for every u: down the outside, around the lower edge, up the inside, around the upper edge
    loops = np.array(
        [*P, (P[-1] + back[-1]) / 2 + T[-1] * thick * 0.4, *back[::-1], (P[0] + back[0]) / 2 - T[0] * thick * 0.4]
    ).swapaxes(0, 1)
    k, paint = loops.shape[1], paint or (lambda kind, u, v: 0)
    kinds = [
        ("outer", (j + 0.5) / nv)
        if j < nv
        else ("inner", (2 * nv + 1.5 - j) / nv)
        if nv + 2 <= j < 2 * nv + 2
        else ("edge", float(j <= nv + 1))
        for j in range(k)
    ]
    cells = np.array([[paint(kind, (i + 0.5) / nu, v) for kind, v in kinds] for i in range(nu)])
    part(
        name,
        [Vector(p) for p in loops.reshape(-1, 3)],
        Grid(n, k, around=True, along=closed, caps=not closed),
        mats,
        line,
        th,
        sh=sh,
        both=both,
        cells=cells,
        care=[0.35 if nv + 2 < j < 2 * nv + 2 else 1.0 for j in range(k)] * n,
    )


def patch(
    name: str,
    at: At,
    place: Place,
    lift: float,
    nu: int,
    nv: int,
    mats: Paints,
    line: Optional[str] = None,
    th: float = LINE,
    sh: Optional[Field] = None,
    both: bool = False,
) -> None:
    """Piece laid on another surface, whose edges sink into it; place maps the piece to that surface and an image fills it.

    lift is negative on a surface whose (u, v) run the other way around, so that its normals point inward.
    """
    out = math.copysign(1, lift)
    us, vs = ([0.0, *(i / n for i in range(n + 1)), 1.0] for n in (nu, nv))
    V, N, U = [], [], []
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            q = place(u, v)
            n = normal(at, *q) * out
            V.append(at(*q) + n * (-0.002 if i in (0, nu + 2) or j in (0, nv + 2) else abs(lift)))
            N.append(n)
            U.append((u, 1 - v))
    part(name, V, Grid(nv + 3, nu + 3), mats, line, th, U, sh, normals=N, both=both)


def crease(
    name: str,
    at: At,
    start: Tuple[float, float],
    half: float,
    z: float,
    high: float,
    low: float,
    mats: Paints,
    lift: float = 0.002,
) -> None:
    """Painted fold on her back: the crescent between two arcs that hang from the height z at x = -half and half."""

    def place(u: float, v: float) -> Tuple[float, float]:
        x = 2 * u - 1
        return locate(at, half * x, z - (high + (low - high) * v) * (1 - x * x), start)

    patch(name, at, place, lift, 24, 3, mats, sh=lambda p: 1.0)


def thread(
    name: str, points: Sequence[Vector], r: float, line: str, closed: bool = False, both: bool = False, m: int = 6
) -> None:
    """Thin line, for seams and for edges that lie on another surface; it tapers unless closed."""
    n = len(points)
    V: List[Vector] = []
    b = Vector((0, 0, 1))
    for j, p in enumerate(points):
        t = (points[(j + 1) % n] - points[j - 1]) if closed else points[min(j + 1, n - 1)] - points[max(j - 1, 0)]
        t.normalize()
        b = b - t * t.dot(b)
        b = b.normalized() if b.length > 0.1 else t.orthogonal().normalized()
        c, w = t.cross(b), r if closed else r * min(1, 0.25 + 6 * min(j, n - 1 - j) / n)
        V += [p + (b * math.cos(2 * math.pi * i / m) + c * math.sin(2 * math.pi * i / m)) * w for i in range(m)]
    part(name, V, Grid(n, m, around=True, along=closed), None, line, both=both, care=[3.0] * len(V))


def rim(
    name: str,
    at: At,
    v: float,
    line: str,
    r: float = 0.0031,
    lift: float = 0.0014,
    span: Tuple[float, float] = (0, 1),
    n: int = 120,
    both: bool = False,
) -> None:
    """Line around a surface at height v, for edges that the outline cannot show; a full turn closes."""
    full = abs(span[1] - span[0] - 1) < 1e-6
    pts = [
        at(u, v) + normal(at, u, v) * lift
        for u in (span[0] + (span[1] - span[0]) * i / (n if full else n - 1) for i in range(n))
    ]
    thread(name, pts, r, line, closed=full and (pts[0] - at(span[1], v)).length < 0.02, both=both)


def border(name: str, at: At, line: str, r: float = 0.0024, n: int = 24, both: bool = False) -> None:
    """Line around a patch."""
    k = [i / n for i in range(n)]
    way = [(q, 0) for q in k] + [(1, q) for q in k] + [(1 - q, 1) for q in k] + [(0, 1 - q) for q in k]
    thread(name, [at(*p) for p in way], r, line, closed=True, both=both)
