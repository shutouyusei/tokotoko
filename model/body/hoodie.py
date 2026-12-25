"""Open yellow hoodie with mint ribs, measured from the full-body sheet."""

import math
from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np
from mathutils import Vector

from body.paint import PATCH
from core.cloth import At, Row, border, crease, lifted, loft, normal, patch, rim, row_at, shell, solid, thread, tube
from core.curves import loop, smoothstep, spline
from core.materials import Swatch
from core.mesh import ribbon
from core.raster import raster

# rows from top to bottom: (z, centre x, half width, front y, back y, squareness)
COAT = [
    (-0.53, 0, 0.165, -0.11, 0.135, 2),
    (-0.57, 0, 0.238, -0.145, 0.160, 2),
    (-0.62, 0, 0.285, -0.178, 0.185, 2.1),
    (-0.70, 0, 0.300, -0.212, 0.202, 2.2),
    (-0.81, 0, 0.310, -0.240, 0.218, 2.3),
    (-0.95, 0, 0.337, -0.268, 0.237, 2.3),
    (-1.05, 0, 0.363, -0.284, 0.262, 2.3),
    (-1.13, 0, 0.384, -0.292, 0.284, 2.3),
    (-1.185, 0, 0.384, -0.290, 0.282, 2.3),
    (-1.222, 0, 0.366, -0.276, 0.262, 2.3),
]
RIB = [
    (-1.205, 0, 0.364, -0.276, 0.256, 2.3),
    (-1.235, 0, 0.375, -0.284, 0.264, 2.3),
    (-1.295, 0, 0.374, -0.284, 0.262, 2.3),
    (-1.326, 0, 0.366, -0.278, 0.254, 2.3),
]
OPENING = [
    (-0.50, 0.200),
    (-0.62, 0.180),
    (-0.76, 0.142),
    (-1.00, 0.156),
    (-1.215, 0.170),
    (-1.33, 0.183),
]  # half opening of the hoodie by height
ARM = [
    (0.215, 0.088, -0.600),
    (0.296, 0.088, -0.755),
    (0.368, 0.092, -0.900),
    (0.436, 0.096, -1.030),
    (0.478, 0.100, -1.115),
    (0.490, 0.100, -1.140),
]
ARM_R = [(0.088, 0.100), (0.106, 0.118), (0.116, 0.127), (0.126, 0.130), (0.106, 0.110), (0.070, 0.074)]
WRIST = [(0.480, 0.100, -1.118), (0.492, 0.100, -1.145), (0.514, 0.100, -1.196)]
WRIST_R = [(0.082, 0.082), (0.088, 0.087), (0.085, 0.084)]
# hood on her left from the front end to the middle of the back; section: lining low, lining, rim, outside, belly, lower edge, inside the coat
HOOD = [
    (
        (0.142, -0.222, -0.800),
        (0.144, -0.240, -0.792),
        (0.146, -0.254, -0.778),
        (0.153, -0.264, -0.788),
        (0.158, -0.258, -0.802),
        (0.154, -0.240, -0.808),
        (0.148, -0.222, -0.810),
    ),
    (
        (0.125, -0.185, -0.700),
        (0.150, -0.212, -0.695),
        (0.186, -0.226, -0.688),
        (0.228, -0.240, -0.700),
        (0.254, -0.234, -0.722),
        (0.250, -0.208, -0.732),
        (0.195, -0.180, -0.735),
    ),
    (
        (0.132, -0.125, -0.600),
        (0.190, -0.152, -0.608),
        (0.252, -0.166, -0.603),
        (0.324, -0.152, -0.606),
        (0.348, -0.128, -0.628),
        (0.336, -0.100, -0.645),
        (0.240, -0.100, -0.650),
    ),
    (
        (0.132, -0.040, -0.530),
        (0.200, -0.052, -0.545),
        (0.272, -0.060, -0.534),
        (0.350, -0.022, -0.560),
        (0.368, 0.030, -0.598),
        (0.345, 0.040, -0.634),
        (0.240, 0.000, -0.630),
    ),
    (
        (0.122, 0.050, -0.488),
        (0.180, 0.070, -0.512),
        (0.250, 0.090, -0.506),
        (0.334, 0.130, -0.552),
        (0.350, 0.172, -0.612),
        (0.318, 0.170, -0.668),
        (0.210, 0.100, -0.640),
    ),
    (
        (0.075, 0.112, -0.466),
        (0.115, 0.172, -0.520),
        (0.158, 0.238, -0.566),
        (0.212, 0.302, -0.592),
        (0.226, 0.318, -0.692),
        (0.196, 0.268, -0.792),
        (0.120, 0.170, -0.690),
    ),
    (
        (0.000, 0.130, -0.458),
        (0.000, 0.210, -0.545),
        (0.000, 0.290, -0.606),
        (0.000, 0.356, -0.626),
        (0.000, 0.352, -0.738),
        (0.000, 0.272, -0.860),
        (0.000, 0.180, -0.710),
    ),
]
BROWN, GREEN = "#4b2a1c", "#24413c"  # lines on yellow and on mint
YELLOW = Swatch("#fbe297", "#fdf0bb", "#e8bf7c", "#e6bb78")
MINT = Swatch("#b0dfc5", "#c3ebd4", "#86c4ae", "#7ebda8")
INSIDE = Swatch("#e3bd7c", "#e8c688", "#cfa364", "#cfa364")
ZIP = Swatch("#fbf8f2", "#ffffff", "#ded7d6", "#ded7d6")
CORD = Swatch("#f6f3ef", "#ffffff", "#d3cbcd", "#d3cbcd")
TIP = Swatch("#cfc6bb", "#e2dbd2", "#a99f95", "#a99f95")


def gap(z: float) -> float:
    """Half width of the opening at a height."""
    return float(np.interp(-z, [-q[0] for q in OPENING], [q[1] for q in OPENING]))


def on_front(rows: Sequence[Row], x: float, z: float) -> Tuple[float, float]:
    """(u, v) of the loft whose front has this x and z."""
    v, (_, cx, w, _, _, n) = row_at(rows, z)
    q = min(1, abs(x - cx) / w)
    return math.copysign(math.asin(q ** (n / 2)), x - cx) / (2 * math.pi), v


def cloth_of(rows: Sequence[Row]) -> At:
    """Whole loft of the hoodie; its hem rises a little at her sides."""
    return loft(
        rows, lambda a, v: -0.030 * math.sin(a) ** 2 * smoothstep((-0.98 - spline(rows, v * (len(rows) - 1))[0]) / 0.22)
    )


def open_front(rows: Sequence[Row]) -> At:
    """The hoodie without its opening: u runs from her left edge around the back to her right edge."""
    whole = cloth_of(rows)

    def at(u: float, v: float) -> Vector:
        z, _, w, _, _, n = spline(rows, v * (len(rows) - 1))
        a = math.asin(min(1, gap(z) / w) ** (n / 2)) / (2 * math.pi)
        return whole(a + u * (1 - 2 * a), v)

    return at


def hood_at(u: float, v: float) -> Vector:
    """Point of the hood: u around its roll, v from her left over the back to her right."""
    keys = HOOD + [tuple((-x, y, z) for x, y, z in k) for k in HOOD[-2::-1]]
    q = v * (len(keys) - 1)
    return Vector(loop([spline([k[i] for k in keys], q) for i in range(7)], u))


def hood_hem() -> np.ndarray:
    """Lower edge of the hood on her left: azimuth in degrees and height."""
    edge = [hood_at(5 / 7, i / 100) for i in range(51)]
    return np.array(sorted((math.degrees(math.atan2(p.x, -p.y)), p.z) for p in edge)).T


def sleeve_seam(arm: At) -> List[List[Vector]]:
    """Where the sleeve comes out of the coat, in front and at the back."""

    def outside(u: float, v: float) -> float:
        p = arm(u, v)
        _, (_, _, w, f, b, n) = row_at(COAT, p.z)
        return (abs(p.x) / w) ** n + (abs(p.y - (f + b) / 2) / ((b - f) / 2)) ** n - 1

    seams = []
    for start in (0.80, 0.20):
        line = []
        for j in range(61):
            v, lo, hi = 0.10 + 0.84 * j / 60, start, 0.5
            if outside(lo, v) > 0 > outside(hi, v):
                for _ in range(20):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if outside(mid, v) > 0 else (lo, mid)
                line.append(arm(lo, v))
        seams.append(line)
    return seams


def coat(hem: np.ndarray) -> None:
    """Body of the hoodie with its rib, zip and pockets; hem is the lower edge of the hood, which casts a shadow."""

    def shade(p: Vector) -> float:
        a = math.degrees(math.atan2(abs(p.x), -p.y))
        hood = p.z - float(np.interp(a, *hem)) + 0.040
        low = -1.205 + 0.075 * math.sin(math.radians(a)) ** 4 - p.z
        return 0.5 + 25 * max(hood, low)

    nu = 150
    body, band = open_front(COAT), open_front(RIB)
    shell(
        "coat",
        body,
        nu,
        84,
        0.016,
        [YELLOW, INSIDE],
        BROWN,
        0.0066,
        paint=lambda kind, u, v: int(kind == "inner"),
        sh=shade,
    )
    crease("coat_fold", cloth_of(COAT), (0.5, 0.6), 0.19, -0.985, 0.055, 0.108, YELLOW)
    shell(
        "rib",
        band,
        nu,
        18,
        0.018,
        [YELLOW, MINT, INSIDE],
        BROWN,
        0.0062,
        paint=lambda kind, u, v: 2 if kind == "inner" else 0 if min(u, 1 - u) < 7 / nu else 1,
    )
    rim("rib_top", band, 0.17, BROWN, 0.0031)
    thread("rib_seam", [band(7 / nu, 0.10 + 0.88 * j / 12) for j in range(13)], 0.0026, BROWN, both=True)
    edge = [body(0, v) for v in np.linspace(row_at(COAT, -0.775)[0], row_at(COAT, -1.195)[0], 9)] + [
        band(0, v) for v in (0.30, 0.6, 1.0)
    ]
    ribbon(
        "zip",
        [(p.x + 0.003, p.y - 0.002, p.z) for p in edge],
        lambda q: 0.0095,
        lambda q: 0.011,
        ZIP,
        BROWN,
        Vector((0.2, -1, 0)),
        n=70,
        m=12,
        th=0.0044,
        tips=False,
        both=True,
    )
    slit = lambda u, v: on_front(
        COAT, (0.250 + 0.099 * v) + (0.027 - 0.014 * v) * u, (-1.018 - 0.118 * v) + (0.018 + 0.008 * v) * u
    )
    patch("pocket", cloth_of(COAT), slit, 0.007, 6, 20, MINT, both=True)
    border("pocket_edge", lifted(cloth_of(COAT), slit, 0.007), GREEN, 0.0024, both=True)


def sleeves(tex: Path) -> None:
    """Sleeves with their cuffs and the patch on the upper arm."""
    arm, wrist = tube(ARM, ARM_R), tube(WRIST, WRIST_R)
    fold = lambda p: (
        0.040 * math.exp(-(((p.y - 0.165) / 0.026) ** 2))
        + 0.030 * math.exp(-(((p.y - 0.020) / 0.022) ** 2))
        + 0.8 * max(0, 0.400 - p.x)
    )
    solid(
        "sleeve",
        arm,
        72,
        90,
        YELLOW,
        BROWN,
        0.0066,
        sh=lambda p: 0.5 + 25 * (-1.112 + 0.30 * (p.x - 0.46) + fold(p) - p.z),
        both=True,
    )
    shell("cuff", wrist, 60, 14, 0.018, MINT, GREEN, 0.0062, closed=True, both=True)
    rim("cuff_top", wrist, 0.27, GREEN, 0.0029, both=True)
    rim("cuff_low", wrist, 0.985, GREEN, 0.0029, both=True)
    for i, seam in enumerate(sleeve_seam(arm)):
        if len(seam) > 4:
            thread(f"armhole{i}", seam, 0.0032, BROWN, both=True)
    badge = Swatch("#abdcc3", "#bbe6cf", "#8cc7b1", "#8cc7b1", raster(PATCH, tex / "patch.png", 256))
    spot = lambda u, v: (-0.095 + 0.195 * u, 0.285 + 0.215 * v)
    patch("badge", arm, spot, 0.003, 16, 16, badge, both=True)
    border("badge_edge", lifted(arm, spot, 0.003), GREEN, 0.0025, both=True)


def hood(hem: np.ndarray) -> None:
    """Hood that lies on her shoulders, mint inside."""

    def shade(p: Vector) -> float:
        a = math.degrees(math.atan2(abs(p.x), -p.y))
        lining = min(p.z + 0.555 - 0.25 * abs(p.x), 0.235 - math.hypot(p.x, p.y - 0.02))
        low = 0.042 * smoothstep((a - 105) / 60) - 0.004 - (p.z - float(np.interp(a, *hem)))
        return 0.5 + 25 * max(lining, low if a > 100 else -1)

    solid(
        "hood",
        hood_at,
        56,
        150,
        [YELLOW, MINT],
        BROWN,
        0.0066,
        lambda u, v: int(0.03 < v < 0.97 and (u < 2 / 7 or u > 6.5 / 7)),
        sh=shade,
        care=1.6,
    )
    crease("hood_fold", hood_at, (0.53, 0.5), 0.11, -0.685, 0.017, 0.052, YELLOW, lift=-0.002)
    thread(
        "hood_rim",
        [hood_at(2 / 7, i / 160) + normal(hood_at, 2 / 7, i / 160) * -0.0005 for i in range(1, 160)],
        0.0030,
        BROWN,
    )
    thread(
        "hood_seam",
        [hood_at(u, 0.5) + Vector((0, 0.003, 0)) for u in np.linspace(3.02 / 7, 4.9 / 7, 40)],
        0.0024,
        BROWN,
    )


def cords() -> None:
    """The two strings that hang from the hood."""
    hang = [
        Vector((x, loft(COAT)(*on_front(COAT, x, z)).y - 0.020, z))
        for x, z in ((0.211, -0.700), (0.214, -0.760), (0.217, -0.820), (0.219, -0.866))
    ]
    front = Vector((0, -1, 0))
    ribbon(
        "cord",
        hang,
        lambda q: 0.0105,
        lambda q: 0.0065,
        CORD,
        BROWN,
        front,
        n=30,
        m=12,
        th=0.0046,
        tips=False,
        both=True,
    )
    end = [hang[-1] + Vector((0, 0, 0.006)), hang[-1] - Vector((0, 0.010, 0.034))]
    ribbon(
        "tip",
        end,
        lambda q: 0.0125 - 0.003 * q,
        lambda q: 0.0085,
        TIP,
        BROWN,
        front,
        n=8,
        m=12,
        th=0.0046,
        tips=False,
        both=True,
    )


def hoodie(tex: Path) -> None:
    """Coat, sleeves, hood and everything sewn to them."""
    hem = hood_hem()
    coat(hem)
    sleeves(tex)
    hood(hem)
    cords()
