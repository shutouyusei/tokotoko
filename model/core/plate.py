"""Closed smooth surfaces through a few guide points: the distance from a middle point as a thin plate over all directions."""

from dataclasses import dataclass
from typing import Sequence, Tuple

import numpy as np

Point = Tuple[float, float, float]


def _kernel(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.linalg.norm(a[:, None] - b[None], axis=2) ** 3


def _trend(u: np.ndarray) -> np.ndarray:
    """Sphere, shift and ellipsoid: the shapes that cost no bending."""
    x, y, z = u.T
    return np.stack([np.ones_like(x), x, y, z, x * y, y * z, z * x, x * x - z * z, y * y - z * z], axis=1)


@dataclass(frozen=True)
class Plate:
    """Surface around a middle point; build it with plate()."""

    middle: np.ndarray
    guides: np.ndarray
    bend: np.ndarray
    trend: np.ndarray

    def cast(self, rays: np.ndarray) -> np.ndarray:
        """Points of the surface in the direction of the rays (n, 3), which start in the middle."""
        u = rays / np.linalg.norm(rays, axis=1, keepdims=True)
        return self.middle + u * (_kernel(u, self.guides) @ self.bend + _trend(u) @ self.trend)[:, None]


def plate(
    middle: Point, tight: Sequence[Point], loose: Sequence[Point] = (), give: Tuple[float, float] = (2e-7, 1e-4)
) -> Plate:
    """Smoothest surface through the tight points and close to the loose ones; points beside x = 0 count on both sides."""
    P = np.array([*tight, *loose], dtype=float)
    slack = np.array([give[0]] * len(tight) + [give[0] + give[1]] * len(loose))
    beside = P[:, 0] > 1e-6
    P, slack = np.concatenate([P, P[beside] * (-1, 1, 1)]), np.concatenate([slack, slack[beside]])
    rays = P - np.array(middle)
    r = np.linalg.norm(rays, axis=1)
    u = rays / r[:, None]
    T = _trend(u)
    n, m = T.shape
    system = np.block([[_kernel(u, u) + np.diag(slack), T], [T.T, np.zeros((m, m))]])
    solved = np.linalg.solve(system, np.concatenate([r, np.zeros(m)]))
    return Plate(np.array(middle), u, solved[:n], solved[n:])
