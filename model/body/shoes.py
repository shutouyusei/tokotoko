"""Yellow sneakers: upper, white sole and toe cap, tongue and laces, turned slightly inward."""

import math
from typing import Sequence

from mathutils import Matrix, Vector

from core.cloth import At, lifted, loft, patch, rim, row_at, solid, thread
from core.materials import Swatch
from core.mesh import ribbon

UPPER = [
    (-1.862, 0, 0.088, -0.064, 0.116, 2.1),
    (-1.872, 0, 0.099, -0.077, 0.127, 2.1),
    (-1.892, 0, 0.095, -0.085, 0.121, 2.1),
    (-1.925, 0, 0.093, -0.104, 0.121, 2.1),
    (-1.955, 0, 0.097, -0.136, 0.124, 2.1),
    (-1.985, 0, 0.103, -0.180, 0.127, 2.1),
    (-2.02, 0, 0.110, -0.222, 0.129, 2.1),
    (-2.05, 0, 0.114, -0.243, 0.129, 2.1),
    (-2.08, 0, 0.115, -0.247, 0.128, 2.1),
]
SOLE = [
    (-2.066, 0, 0.116, -0.250, 0.131, 2.1),
    (-2.074, 0, 0.122, -0.257, 0.136, 2.1),
    (-2.100, 0, 0.124, -0.259, 0.137, 2.1),
    (-2.118, 0, 0.121, -0.256, 0.134, 2.1),
    (-2.126, 0, 0.111, -0.246, 0.124, 2.1),
]
PLACE = Matrix.Translation((0.186, 0, 0)) @ Matrix.Rotation(math.radians(-9), 4, "Z")
BROWN = "#57291c"
YELLOW = Swatch("#f8da88", "#fdebb0", "#d9a25f", "#d9a25f")
WHITE = Swatch("#faf7f2", "#ffffff", "#d9d2da", "#cfc6cf")
LACE = Swatch("#fdfbf7", "#ffffff", "#ddd5d8", "#d0c7cc")


def placed(at: At) -> At:
    """The same surface where her left foot stands."""
    return lambda u, v: PLACE @ at(u, v)


def cap_half_angle(up: At, v: float) -> float:
    """How far around the front the toe cap reaches at height v, in turns."""
    lo, hi = 0.0, 0.5
    behind = lambda u: (lambda p: p.y - (-0.120 - 0.62 * (p.z + 2.07)))(up(u, v))
    if behind(0) > 0:
        return 0.0
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if behind(mid) > 0 else (mid, hi)
    return lo


def lace(name: str, path: Sequence, half: float, thick: float, n: int, th: float = 0.0042) -> None:
    """Piece of the lace along points of the shoe before it is put in its place."""
    front = PLACE.to_3x3() @ Vector((0, -0.95, 0.3))
    ribbon(
        name,
        [PLACE @ Vector(p) for p in path],
        lambda q: half,
        lambda q: thick,
        LACE,
        BROWN,
        front,
        n=n,
        m=12,
        th=th,
        tips=False,
        both=True,
    )


def laces(up: At) -> None:
    """Three bars and a bow."""
    for i, (z, a) in enumerate(((-1.976, 0.085), (-1.955, 0.092), (-1.934, 0.098))):
        v, k = row_at(UPPER, z)[0], 1 if i % 2 else -1
        bar = lifted(up, lambda u, w: (a * (2 * u - 1), v + 0.030 * k * (2 * u - 1)), 0.012)
        lace(f"lace{i}", [bar(q / 8, 0) for q in range(9)], 0.0085, 0.006, 26, 0.0040)
    knot = Vector((0, -0.146, -1.905))
    for k in (-1, 1):
        bow = (
            (0, 0, 0),
            (k * 0.030, -0.010, 0.012),
            (k * 0.070, -0.004, 0.010),
            (k * 0.082, 0.006, -0.012),
            (k * 0.056, -0.006, -0.026),
            (k * 0.004, -0.004, -0.004),
        )
        lace(f"bow{k}", [knot + Vector(p) for p in bow], 0.0085, 0.0075, 44)
        lace(
            f"tail{k}",
            [knot + Vector(p) for p in ((0, 0, 0), (k * 0.022, -0.014, -0.022), (k * 0.046, -0.018, -0.052))],
            0.0085,
            0.006,
            20,
        )
    lace(
        "knot", [knot + Vector(p) for p in ((0, -0.006, 0.014), (0, -0.010, 0), (0, -0.006, -0.014))], 0.012, 0.011, 12
    )


def shoes() -> None:
    """Both shoes: upper, sole, toe cap and laces."""
    up, sole = loft(UPPER), placed(loft(SOLE))
    solid("shoe", placed(up), 88, 56, YELLOW, BROWN, 0.0062, both=True)
    solid("sole", sole, 88, 16, WHITE, BROWN, 0.0062, both=True)
    rim("sole_top", sole, 0.06, BROWN, 0.0026, both=True)
    rim("shoe_top", placed(up), 0, BROWN, 0.0028, both=True)
    top = next(q / 400 for q in range(400) if cap_half_angle(up, q / 400) > 0.004)
    place = lambda u, v: ((2 * u - 1) * cap_half_angle(up, top + (0.97 - top) * v), top + (0.97 - top) * v)
    patch("toe", placed(up), place, 0.006, 44, 30, WHITE, BROWN, 0.0050, both=True)
    toe = lifted(placed(up), place, 0.006)
    thread(
        "toe_edge",
        [toe(0, 0.92 - i / 40) for i in range(37)] + [toe(1, i / 40) for i in range(1, 38)],
        0.0026,
        BROWN,
        both=True,
    )
    tongue = [(0, -0.150, -1.975), (0, -0.116, -1.930), (0, -0.099, -1.885), (0, -0.090, -1.845), (0, -0.082, -1.822)]
    ribbon(
        "tongue",
        [PLACE @ Vector(p) for p in tongue],
        lambda q: 0.053 * math.sqrt(max(0.004, 1 - max(0, (q - 0.74) / 0.26) ** 2.4)),
        lambda q: 0.013 * math.sqrt(max(0.05, 1 - max(0, (q - 0.9) / 0.1) ** 2)),
        YELLOW,
        BROWN,
        PLACE.to_3x3() @ Vector((0, -0.95, 0.3)),
        n=70,
        th=0.0056,
        tips=False,
        both=True,
        care=2,
    )
    laces(up)
    thread("heel", [PLACE @ (up(0.5, i / 20) + Vector((0, 0.002, 0))) for i in range(1, 19)], 0.0018, BROWN, both=True)
