"""Denim overalls with short legs, worn under the hoodie, measured from the full-body sheet."""

import math
from pathlib import Path

from mathutils import Vector

from body.hoodie import COAT, RIB, gap, on_front
from body.paint import denim_svg, denim_uv
from core.cloth import loft, rim, row_at, shell, solid
from core.curves import smoothstep
from core.materials import Swatch
from core.mesh import ellipsoid, ribbon
from core.raster import raster

# rows from top to bottom: (z, centre x, half width, front y, back y, squareness)
BIB = [
    (-0.712, 0, 0.150, -0.236, 0.100, 2.8),
    (-0.80, 0, 0.166, -0.264, 0.125, 2.5),
    (-0.90, 0, 0.175, -0.287, 0.150, 2.2),
    (-1.03, 0, 0.195, -0.299, 0.165, 2),
    (-1.10, 0, 0.215, -0.298, 0.172, 2),
    (-1.20, 0, 0.255, -0.290, 0.178, 2),
    (-1.275, 0, 0.270, -0.268, 0.165, 2),
    (-1.325, 0, 0.215, -0.200, 0.120, 2),
]
SHORT = [
    (-1.20, 0.172, 0.140, -0.225, 0.155, 2),
    (-1.29, 0.177, 0.153, -0.230, 0.155, 2.1),
    (-1.34, 0.179, 0.160, -0.248, 0.160, 2.2),
    (-1.42, 0.179, 0.160, -0.248, 0.160, 2.2),
]
TURNUP = [
    (-1.338, 0.179, 0.1735, -0.271, 0.173, 2.2),
    (-1.36, 0.179, 0.1755, -0.274, 0.175, 2.2),
    (-1.42, 0.179, 0.1755, -0.274, 0.175, 2.2),
    (-1.450, 0.179, 0.1725, -0.271, 0.172, 2.2),
]
NAVY = "#26343f"
DENIM = ("#93b1c7", "#a4c0d3", "#7191ab", "#6d8ba5")
FOLD = Swatch("#b9cee1", "#cadcea", "#94abc9", "#8ea4c4")
STEEL = Swatch("#a9aec0", "#c3c8d6", "#8a8fa5", "#8a8fa5")
BRASS = Swatch("#cdbf98", "#e4dabb", "#a8966c", "#a8966c")


def behind_coat(p: Vector) -> Vector:
    """Keep the overalls inside the hoodie beside its opening."""
    if p.y > 0 or p.z < -1.345 or p.z > -0.72:
        return p
    rows = COAT if p.z > -1.21 else RIB
    x = max(abs(p.x), gap(p.z))
    if x > row_at(rows, p.z)[1][2] * 0.97:
        return p
    limit = loft(rows)(*on_front(rows, x, p.z)).y + 0.024
    push = max(0, limit - p.y) * smoothstep((p.z + 1.345) / 0.045) if abs(p.x) > gap(p.z) - 0.004 else 0
    return Vector((p.x, p.y + push, p.z))


def straps(mat: Swatch) -> None:
    """Shoulder straps with their clasps and buttons."""
    path = [
        (0.121, -0.252, -0.735),
        (0.128, -0.226, -0.68),
        (0.137, -0.176, -0.610),
        (0.137, -0.112, -0.548),
        (0.128, -0.040, -0.512),
        (0.116, 0.040, -0.482),
        (0.110, 0.100, -0.492),
        (0.106, 0.150, -0.530),
    ]
    up = Vector((0.25, -0.85, 0.45))
    ribbon(
        "strap", path, lambda q: 0.0205, lambda q: 0.006, mat, NAVY, up, n=40, m=16, th=0.0052, tips=False, both=True
    )
    ribbon(
        "clasp",
        [(0.1235, -0.250, -0.697), (0.1265, -0.241, -0.669)],
        lambda q: 0.027,
        lambda q: 0.009,
        BRASS,
        NAVY,
        up,
        n=8,
        m=16,
        th=0.0046,
        tips=False,
        both=True,
    )
    ribbon(
        "hook",
        [(0.120, -0.254, -0.735), (0.1225, -0.250, -0.700)],
        lambda q: 0.008,
        lambda q: 0.006,
        BRASS,
        NAVY,
        up,
        n=8,
        m=12,
        th=0.0042,
        tips=False,
        both=True,
    )
    for k in (-1, 1):
        ellipsoid(f"button{k}", (k * 0.1175, -0.250, -0.742), (0.021, 0.010, 0.021), STEEL, None, NAVY, 0.0050)


def overalls(tex: Path) -> None:
    """Bib, trousers, turn-ups and straps with their buttons."""
    plain, painted = Swatch(*DENIM), Swatch(*DENIM, raster(denim_svg(), tex / "denim.png", 1200))
    front = lambda u, v: 0 if u < 0.25 or u > 0.75 else 1
    under_hem = lambda p: 0.5 + 25 * (p.z + 1.345) if abs(p.x) > 0.16 or p.y > 0 else 0
    turnup = loft(TURNUP, lambda a, v: 0.008 * math.cos(a) ** 2)
    solid("bib", loft(BIB), 128, 90, [painted, plain], NAVY, 0.0062, front, denim_uv, under_hem, fit=behind_coat)
    solid(
        "short",
        loft(SHORT),
        72,
        30,
        [painted, plain],
        NAVY,
        0.0062,
        front,
        denim_uv,
        under_hem,
        both=True,
        fit=behind_coat,
    )
    shell("turnup", turnup, 80, 16, 0.022, FOLD, NAVY, 0.0062, closed=True, both=True)
    rim("bib_top", loft(BIB), 0, NAVY, span=(-0.24, 0.24), n=70)
    rim("turnup_top", turnup, 0.02, NAVY, 0.0029, both=True)
    rim("turnup_low", turnup, 0.99, NAVY, 0.0029, both=True)
    straps(plain)
