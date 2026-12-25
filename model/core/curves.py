"""Curves, and the stack of ellipses that the hair is laid on."""

import math
from typing import List, Sequence, Tuple

from mathutils import Vector

Pt = Tuple[float, float, float]


def _catmull(a: Sequence[float], b: Sequence[float], c: Sequence[float], d: Sequence[float], t: float) -> List[float]:
    """Catmull-Rom point between b (t = 0) and c (t = 1)."""
    return [
        0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t**3)
        for p, q, r, w in zip(a, b, c, d)
    ]


def spline(points: Sequence[Sequence[float]], s: float) -> List[float]:
    """Catmull-Rom point at parameter s (0..len-1); ends are extrapolated."""
    n = len(points) - 1
    i = max(0, min(int(s), n - 1))
    t = s - i
    b, c = points[i], points[i + 1]
    a = points[i - 1] if i > 0 else [2 * x - y for x, y in zip(b, c)]
    d = points[i + 2] if i + 2 <= n else [2 * x - y for x, y in zip(c, b)]
    return _catmull(a, b, c, d, t)


def bezier(p: Pt, c: Pt, q: Pt, t: float) -> List[float]:
    """Quadratic Bezier point."""
    return [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d for a, b, d in zip(p, c, q)]


def loop(points: Sequence[Sequence[float]], s: float) -> List[float]:
    """Catmull-Rom point on a closed curve, s from 0 to 1."""
    n = len(points)
    q = (s % 1) * n
    i, t = int(q) % n, q - int(q)
    return _catmull(*(points[(i + k) % n] for k in (-1, 0, 1, 2)), t)


def lerp(p: Sequence[float], q: Sequence[float], t: float) -> List[float]:
    """Point between p (t = 0) and q (t = 1)."""
    return [a + (b - a) * t for a, b in zip(p, q)]


def smoothstep(x: float) -> float:
    """Smoothstep clamped to 0..1."""
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Surf:
    """Stack of ellipses: rows of (z, half width, front y, back y), top to bottom.

    Points are addressed by (azimuth in degrees, z, rho). Azimuth 0 is the front,
    +90 is her left; rho scales the distance from the axis.
    """

    def __init__(self, rows: Sequence[Sequence[float]]) -> None:
        self.rows = rows
        self._memo = {}

    def at(self, z: float) -> List[float]:
        """Row (z, half width, front y, back y) at a height; heights are rounded, so equal places give equal points."""
        key = round(z, 5)
        if key not in self._memo:
            lo, hi = 0.0, len(self.rows) - 1.0
            for _ in range(30):
                mid = (lo + hi) / 2
                if spline(self.rows, mid)[0] > key:
                    lo = mid
                else:
                    hi = mid
            self._memo[key] = spline(self.rows, (lo + hi) / 2)
        return self._memo[key]

    def p(self, a: float, z: float, rho: float = 1.0) -> Vector:
        """Point at (azimuth, z, rho)."""
        _, w, f, b = self.at(z)
        r = math.radians(a)
        return Vector((max(w, 0) * rho * math.sin(r), (f + b) / 2 - max((b - f) / 2, 0) * rho * math.cos(r), z))

    def n(self, a: float, z: float, rho: float = 1.0) -> Vector:
        """Outward normal at (azimuth, z, rho)."""
        top = self.rows[0][0]
        z = min(z, top - 0.018)
        along = self.p(a + 1.5, z, rho) - self.p(a - 1.5, z, rho)
        up = self.p(a, min(z + 0.02, top - 0.008), rho) - self.p(a, z - 0.02, rho)
        n = along.cross(up)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))

    def inv(self, x: float, y: float, z: float) -> Pt:
        """(azimuth, z, rho) of a 3D point."""
        _, w, f, b = self.at(z)
        s, c = x / w, ((f + b) / 2 - y) / ((b - f) / 2)
        return (math.degrees(math.atan2(s, c)), z, math.hypot(s, c))

    def fx(self, x: float, z: float, rho: float = 1.0) -> Pt:
        """Front point given by its x as seen in the front view."""
        return (math.degrees(math.asin(max(-1, min(1, x / (self.at(z)[1] * rho))))), z, rho)
