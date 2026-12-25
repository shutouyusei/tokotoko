"""Bare head: one smooth surface through a few guide points, once for the front and once for the profile."""

import math
from dataclasses import replace
from typing import Tuple

import numpy as np
from mathutils import Vector

from core.curves import smoothstep, spline
from core.grid import Grid
from core.mesh import weld
from core.plate import Plate, plate
from head.looks import BROWN, SKIN

# Guide points are (x, y, z) on her left half or on the middle line. The surface bends as little as it can between them, so a
# bump can only come from the points: keep them few and far apart, and look at the bare head from all sides after a change.
MIDDLE = (0, 0.02, -0.03)
# widest line, from the crown to the chin
SIDES = [
    (0.254, 0.02, 0.42),
    (0.337, 0.015, 0.32),
    (0.381, 0.01, 0.2),
    (0.386, 0, 0.06),
    (0.374, -0.015, -0.08),
    (0.356, -0.035, -0.18),
    (0.331, -0.08, -0.29),
    (0.294, -0.115, -0.36),
    (0.23, -0.155, -0.418),
    (0.152, -0.2, -0.455),
]
# middle line from the crown over the back to the underside of the chin
BACK = [
    (0, 0.03, 0.511),
    (0, 0.2, 0.473),
    (0, 0.32, 0.406),
    (0, 0.405, 0.315),
    (0, 0.45, 0.2),
    (0, 0.452, 0.06),
    (0, 0.42, -0.08),
    (0, 0.355, -0.19),
    (0, 0.25, -0.29),
    (0, 0.12, -0.365),
    (0, 0, -0.42),
    (0, -0.12, -0.46),
]
FOREHEAD = [
    (0, -0.198, 0.44),
    (0, -0.255, 0.38),
    (0, -0.296, 0.3),
    (0, -0.322, 0.2),
    (0, -0.331, 0.1),
]
# middle line of the face, then eye, beside the nose, cheek and chin
FRONT = [
    (0, -0.328, 0),
    (0, -0.321, -0.09),
    (0, -0.32, -0.17),
    (0, -0.327, -0.22),
    (0, -0.342, -0.264),
    (0, -0.343, -0.3),
    (0, -0.337, -0.36),
    (0, -0.322, -0.41),
    (0, -0.297, -0.455),
]
FRONT_FORMS = [
    (0.29, -0.203, 0.05),
    (0.1, -0.295, -0.1),
    (0.2, -0.248, -0.1),
    (0.3, -0.172, -0.1),
    (0.1, -0.301, -0.2),
    (0.2, -0.257, -0.2),
    (0.3, -0.182, -0.2),
    (0.07, -0.325, -0.264),
    (0.2, -0.279, -0.3),
    (0.275, -0.223, -0.3),
    (0.1, -0.311, -0.4),
]
# the same for the profile: the approved contour, then the eye where the side sheet draws it, beside the nose, mouth and cheek
PROFILE = [
    (0, -0.339, 0),
    (0, -0.3497, -0.05),
    (0, -0.3541, -0.085),
    (0, -0.3512, -0.12),
    (0, -0.3492, -0.15),
    (0, -0.3499, -0.175),
    (0, -0.3534, -0.195),
    (0, -0.3605, -0.212),
    (0, -0.3709, -0.227),
    (0, -0.3823, -0.24),
    (0, -0.3918, -0.252),
    (0, -0.3976, -0.264),
    (0, -0.3977, -0.276),
    (0, -0.3934, -0.289),
    (0, -0.3862, -0.304),
    (0, -0.3794, -0.322),
    (0, -0.3736, -0.345),
    (0, -0.3615, -0.375),
    (0, -0.341, -0.41),
    (0, -0.3223, -0.44),
    (0, -0.3073, -0.462),
]
PROFILE_FORMS = [
    (0.1045, -0.298, -0.169),
    (0.1945, -0.246, -0.169),
    (0.2595, -0.2085, -0.169),
    (0.3345, -0.135, -0.169),
    (0.15, -0.273, -0.085),
    (0.15, -0.268, -0.25),
    (0.24, -0.226, -0.085),
    (0.24, -0.219, -0.25),
    (0.018, -0.3935, -0.268),
    (0.055, -0.34, -0.264),
    (0.055, -0.321, -0.345),
    (0.11, -0.279, -0.345),
    (0.2, -0.232, -0.31),
]
ROWS, COLUMNS = 220, 240
PUFF = 1.7  # turns the shading normals outward, so the cheeks look round from the front and stay light from the side


def normals_of(P: np.ndarray, middle: np.ndarray) -> np.ndarray:
    """Unit normals of a grid of points around the middle, pointing outward."""
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    return N * np.sign((N * (P - middle)).sum())


def in_front_of(shape: Plate, face: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """Points of the other shape for the grid of the face: where the paint is, they only move forward or back."""
    rays = (face - shape.middle).reshape(-1, 3)
    straight = rays.copy()
    for _ in range(8):  # slide each point along y until it lies on the surface
        reach = np.linalg.norm(shape.cast(straight) - shape.middle, axis=1) / np.linalg.norm(straight, axis=1)
        straight[:, 1] *= 1 + (reach - 1) * 0.9
    # less and less toward the jaw, where such a line may miss the other shape and the surface would fold
    share = [
        smoothstep((-n[1] - 0.05) / 0.35) * smoothstep((p[2] + 0.47) / 0.14)
        for n, p in zip(normals.reshape(-1, 3), face.reshape(-1, 3))
    ]
    share = np.array(share)[:, None]
    same = shape.cast(rays) - shape.middle
    return shape.cast(same + (straight - same) * share)


def skull_points() -> Tuple[np.ndarray, np.ndarray, np.ndarray, Grid]:
    """Rings from the chin to the crown: the face, the face for the profile and the normals for shading."""
    down, around = np.meshgrid(
        np.linspace(math.pi - 0.02, 0.02, ROWS),
        np.linspace(0, 2 * math.pi, COLUMNS, endpoint=False) + math.pi / 2,  # starts behind
        indexing="ij",
    )
    rays = np.stack([np.sin(down) * np.cos(around), np.sin(down) * np.sin(around), np.cos(down)], axis=-1)
    front = plate(MIDDLE, SIDES + BACK + FOREHEAD + FRONT, FRONT_FORMS)
    profile = plate(MIDDLE, SIDES + BACK + FOREHEAD + PROFILE, PROFILE_FORMS)
    face = front.cast(rays.reshape(-1, 3)).reshape(rays.shape)
    N = normals_of(face, front.middle)
    side = in_front_of(profile, face, N)
    N[..., 0] += PUFF * face[..., 0]
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    return face.reshape(-1, 3), side, N.reshape(-1, 3), Grid(ROWS, COLUMNS, around=True, caps=True)


def under_jaw(p: np.ndarray) -> float:
    """How far a point lies behind the edge of the shadow under the jaw, which rises from the chin to the ear."""
    return 0.717 * (p[1] + 0.094) - 0.467 - p[2]


def line_width(p: np.ndarray) -> float:
    """Outline width: thin beside the nose, full where the face can meet the background, none where the jaw meets the neck."""
    x, y, z = abs(p[0]), p[1], p[2]
    jaw = smoothstep((under_jaw(p) + 0.012) / 0.02) * smoothstep((y + 0.16) / 0.08)
    if y > -0.05:
        return 1 - jaw
    beside = smoothstep((x - 0.012) / 0.022) * (1 - smoothstep((x - 0.09) / 0.04))
    beside *= smoothstep((z + 0.345) / 0.03) * smoothstep((-0.17 - z) / 0.05)
    return max(0.02, 1 - 0.92 * beside) * (1 - jaw)


def skull(paint: str) -> None:
    """Head with the painted face in front and plain skin behind it."""
    face, side, normals, grid = skull_points()
    weld(
        "skull",
        face,
        grid,
        [replace(SKIN, paint=paint), SKIN],
        BROWN,
        0.0066,
        uv=[((x + 0.55) / 1.1, (z + 0.55) / 1.1) for x, _, z in face],
        sh=[max(0, min(1, 0.5 + 20 * under_jaw(p))) for p in face],
        width=[line_width(p) for p in face],
        normals=normals,
        profile=side,
        care=[1.4 if y < 0.05 and z < 0.3 else 0.35 for _, y, z in face],
        pick=lambda c: int(c[1] > -0.04),
    )


def neck() -> None:
    """Neck, all of it in the shadow of the head."""
    rows, m = [(-0.20, 0.080), (-0.36, 0.090), (-0.50, 0.092), (-0.56, 0.095), (-0.63, 0.108)], 64
    P = [
        Vector((r * math.cos(t), 0.006 + r * math.sin(t), z))
        for q in range(25)
        for z, r in (spline(rows, 4 * q / 24),)
        for t in (2 * math.pi * i / m for i in range(m))
    ]
    weld("neck", P, Grid(25, m, around=True, caps=True), SKIN, BROWN, 0.0066, sh=[1.0] * len(P))
