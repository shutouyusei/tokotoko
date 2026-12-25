"""Where the hair lies: the domes it is combed on, and the outline of every tooth and tip."""

import math
from typing import List, Sequence, Tuple

from mathutils import Vector

from core.curves import Pt, Surf, bezier

Tooth = Tuple  # left valley, left control, tip, right control, right valley, shade, height of the wedge of shadow

# (z, half width, front y, back y) read from the silhouettes of the design sheets; the crown is a smooth cap
CAP = [(d, math.sqrt(d * (1.36 - 1.8 * d)), 0.050 - 0.15 * d) for d in (0, 0.001, 0.004, 0.010, 0.020, 0.033, 0.050)]
DOME = Surf(
    [(0.549 - d, w, c - 0.965 * w, c + 0.965 * w) for d, w, c in CAP]
    + [
        (0.45, 0.346, -0.298, 0.362),
        (0.40, 0.399, -0.361, 0.417),
        (0.35, 0.440, -0.406, 0.457),
        (0.30, 0.471, -0.440, 0.486),
        (0.25, 0.495, -0.465, 0.508),
        (0.20, 0.515, -0.482, 0.524),
        (0.15, 0.529, -0.493, 0.537),
        (0.10, 0.538, -0.498, 0.548),
        (0.05, 0.546, -0.496, 0.560),
        (0, 0.556, -0.485, 0.573),
        (-0.05, 0.570, -0.470, 0.585),
        (-0.10, 0.590, -0.458, 0.595),
        (-0.15, 0.612, -0.450, 0.600),
        (-0.20, 0.630, -0.445, 0.598),
        (-0.25, 0.637, -0.440, 0.585),
        (-0.30, 0.630, -0.430, 0.560),
        (-0.35, 0.595, -0.41, 0.522),
        (-0.40, 0.540, -0.38, 0.480),
        (-0.45, 0.508, -0.34, 0.448),
        (-0.50, 0.498, -0.32, 0.435),
        (-0.60, 0.48, -0.30, 0.42),
    ]
)
TOP = 0.5489
# hair combed close to the back of the skull: what is seen right behind and below the ear
NAPE = Surf(
    [
        (0.20, 0.400, -0.33, 0.46),
        (0.12, 0.396, -0.33, 0.46),
        (0, 0.384, -0.32, 0.47),
        (-0.10, 0.368, -0.30, 0.47),
        (-0.20, 0.352, -0.28, 0.455),
        (-0.30, 0.314, -0.26, 0.43),
        (-0.38, 0.312, -0.25, 0.41),
        (-0.46, 0.325, -0.25, 0.40),
        (-0.54, 0.35, -0.25, 0.40),
        (-0.62, 0.36, -0.25, 0.40),
    ]
)


def mirror_point(p: Pt) -> Pt:
    """(azimuth, z, rho) on the other side of the head."""
    return (-p[0], p[1], p[2])


def mirror(t: Tooth) -> Tooth:
    """The same tooth on the other side of the head."""
    return tuple(mirror_point(p) for p in t[4::-1]) + tuple(t[5:])


def bangs() -> List[Tooth]:
    """Front teeth from her right ear to her left ear; the outer four on each side are the lock in front of the ear.

    Points are given in 3D: the side teeth and the lock hug the face, the middle tips step back toward it one by one.
    """
    on = DOME.inv
    ear, inner, split = (100, -0.112, 0.92), on(0.374, -0.045, -0.130), on(0.402, 0.040, -0.200)
    v4, temple = on(0.303, -0.285, 0.035), on(0.368, -0.070, -0.085)
    burn = [
        (v4, on(0.354, -0.160, -0.060), temple, temple, temple, 0.60, 0.16),
        (temple, on(0.364, -0.085, -0.235), on(0.306, -0.208, -0.298), on(0.376, -0.030, -0.285), inner, 0.70, 0.16),
        (inner, on(0.380, -0.035, -0.290), on(0.322, -0.165, -0.342), on(0.392, -0.010, -0.360), split, 0.74, 0.18),
        (split, on(0.396, 0.070, -0.290), on(0.382, 0.010, -0.334), on(0.392, 0.098, -0.271), ear, 0.74, 0.20),
    ]
    v1, v2, va, vb = (
        on(-0.156, -0.330, 0.200),
        on(0.131, -0.325, 0.180),
        on(-0.044, -0.455, 0.006),
        on(0.022, -0.398, -0.022),
    )
    n0, n1 = on(-0.240, -0.328, -0.022), on(0.250, -0.325, -0.022)
    return (
        [mirror(t) for t in burn[::-1]]
        + [
            (
                mirror_point(v4),
                on(-0.294, -0.296, -0.025),
                on(-0.264, -0.318, -0.078),
                on(-0.254, -0.322, -0.050),
                n0,
                0.70,
                0.12,
            ),
            (n0, on(-0.236, -0.330, -0.036), on(-0.221, -0.338, -0.054), on(-0.196, -0.370, 0.060), v1, 0.70, 0.17),
            (v1, on(-0.146, -0.400, 0.010), on(-0.056, -0.452, -0.078), on(-0.054, -0.455, -0.030), va, 0.72, 0.17),
            (va, on(-0.032, -0.440, -0.040), on(0.010, -0.408, -0.080), on(0.010, -0.410, -0.046), vb, 0.72, 0.10),
            (vb, on(0.044, -0.385, -0.058), on(0.098, -0.350, -0.086), on(0.138, -0.345, 0.010), v2, 0.72, 0.14),
            (v2, on(0.194, -0.365, 0.055), on(0.236, -0.330, -0.050), on(0.244, -0.326, -0.036), n1, 0.70, 0.17),
            (n1, on(0.262, -0.322, -0.052), on(0.283, -0.308, -0.078), on(0.297, -0.295, -0.020), v4, 0.70, 0.12),
        ]
        + burn
    )


def rho_at(teeth: Sequence[Tooth], a: float, z: float) -> float:
    """How far the hair sheet is pulled in at (azimuth, height); same blend as hair.sheet."""
    for VL, _, _, _, VR, _, _ in teeth:
        if VL[0] <= a <= VR[0]:
            J = [p + (q - p) * (a - VL[0]) / (VR[0] - VL[0]) for p, q in zip(VL, VR)]
            return 1 + (J[2] - 1) * min(1, (TOP - z) / (TOP - J[1])) ** (3 / 1.6)
    return 1.0


def hem(valleys: Sequence, tips: Sequence, flare: float, hw: Sequence[float], k: float = 1.0) -> List[Tooth]:
    """Row of small S-curved tips between the valleys; each leans the way its tip is shifted."""
    out = []
    for (a0, z0), (a1, z1), (ta, tz), h in zip(valleys, valleys[1:], tips, hw):
        w, left = a1 - a0, ta - a0 < (a1 - a0) / 2
        drop = lambda z, q: z + (tz - z) * q
        c0 = (a0 + (0.38 if left else 0.06) * w, drop(z0, 0.55 if left else 0.74), 1.0)
        c1 = (a1 - (0.06 if left else 0.38) * w, drop(z1, 0.74 if left else 0.55), 1.0)
        out.append(((a0, z0, 1), c0, (ta, tz, flare), c1, (a1, z1, 1), k, h))
    return out


def back_outer() -> List[Tooth]:
    """Bob shell: one hanging lock behind each ear, then an uneven hem whose tips lean to the back."""
    first = (
        (100, -0.112, 0.92),
        (112, -0.300, 1.12),
        (110, -0.496, 1.04),
        (119, -0.440, 1.04),
        (123, -0.400, 1),
        0.80,
        0.25,
    )
    last = (
        (237, -0.400, 1),
        (241, -0.440, 1.04),
        (250, -0.496, 1.04),
        (248, -0.300, 1.12),
        (260, -0.112, 0.92),
        0.80,
        0.25,
    )
    V = [(123, -0.400), (141, -0.408), (160, -0.395), (180, -0.405), (200, -0.392), (219, -0.408), (237, -0.400)]
    T = [(136, -0.500), (154, -0.494), (173, -0.500), (187, -0.505), (206, -0.492), (224, -0.498)]
    return [first] + hem(V, T, 1.04, (0.70, 0.45, 0.75, 0.55, 0.75, 0.60)) + [last]


def back_inner() -> List[Tooth]:
    """Hair on the skull itself: its front edge comes out from under the ear and ends in a tip beside the neck."""
    V = [
        (90, -0.16),
        (102, -0.415),
        (130, -0.43),
        (160, -0.45),
        (200, -0.45),
        (230, -0.43),
        (258, -0.415),
        (270, -0.16),
    ]
    T = [(84, -0.464), (116, -0.490), (147, -0.490), (183, -0.500), (213, -0.490), (244, -0.490), (276, -0.464)]
    row = hem(V, T, 1.03, (0.22,) * 7, 0.0)
    edge = lambda t: (t[0], (97, -0.43, 1.0), t[2], (97, -0.44, 1.0), *t[4:])
    flip = lambda t: tuple((360 - p[0], *p[1:]) for p in t[4::-1]) + t[5:]
    return [edge(row[0])] + row[1:-1] + [flip(edge(row[0]))]


def lock_front(teeth: Sequence[Tooth]) -> List[Vector]:
    """Front edge of the lock beside her left eye, from the bangs down to its tip."""
    return [DOME.p(*bezier(*t[:3], i / 10)) for t in teeth[-4:-2] for i in range(1 if t is teeth[-3] else 0, 11)]


def hair_shadows(teeth: Sequence[Tooth]) -> List[List[Tuple[float, float]]]:
    """Outlines of the front hair, dropped a little, as (x, z) polygons on the face."""
    polys = []
    for VL, CL, T, CR, VR, _, _ in teeth[4:-4]:
        e = [DOME.p(*bezier(VL, CL, T, i / 14)) for i in range(15)] + [
            DOME.p(*bezier(VR, CR, T, i / 14)) for i in range(14, -1, -1)
        ]
        polys.append([(p.x + 0.007, p.z - 0.014) for p in e] + [(e[-1].x, 0.5), (e[0].x, 0.5)])
    for s in (-1, 1):
        e = [Vector((s * p.x, p.y, p.z)) for p in lock_front(teeth)]
        polys.append(
            [(p.x - s * 0.011, p.z - 0.008) for p in e]
            + [(s * 0.318, -0.285), (s * 0.335, -0.25), (s * 0.5, -0.16), (s * 0.5, 0.47)]
        )
    return polys
