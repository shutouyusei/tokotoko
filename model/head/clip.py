"""Hair clip with a daisy."""

import math
from typing import Sequence

from mathutils import Matrix, Vector

from core.materials import toon
from core.mesh import ellipsoid, ribbon
from head.hair_shape import DOME, Tooth, rho_at
from head.looks import BROWN


def clip(teeth: Sequence[Tooth]) -> None:
    """Daisy on her left, turned halfway between the front and the side."""
    lamp = (-0.3, -0.5, 0.8)
    white = toon("white", "#ffffff", "#e9e6ee", light=lamp, threshold=-0.35)
    gold = toon("gold", "#eccb62", "#e3bd7a", light=lamp, threshold=-0.1)
    core = toon("core", "#eebf4e", "#ffffff")
    at = lambda a, z, d: DOME.p(a, z, rho_at(teeth, a, z)) + DOME.n(a, z) * d
    c = at(62, 0.076, 0.052)
    fn = Vector((math.sin(math.radians(47)), -math.cos(math.radians(47)), 0.08)).normalized()
    fx = Vector((0, 0, 1)).cross(fn).normalized()
    fy = fn.cross(fx)
    for i in range(5):
        a = math.radians(96 + 72 * i)
        rad, tan = fx * math.cos(a) + fy * math.sin(a), fy * math.cos(a) - fx * math.sin(a)
        M, q = Matrix((rad, tan, fn)).transposed(), c + rad * 0.044
        ellipsoid(f"petal{i}", q, (0.0325, 0.0258, 0.0085), white, M, BROWN, 0.0052)
        ellipsoid(f"vein{i}", c + rad * 0.032 + fn * 0.0078, (0.0085, 0.0021, 0.0014), gold, M, care=0.5)
    C = Matrix((fx, fy, fn)).transposed()
    ellipsoid("core", c + fn * 0.0145, (0.0180, 0.0180, 0.0085), core, C, BROWN, 0.0042)
    b0, b1 = at(37, 0.008, 0.036), at(57.5, 0.058, 0.024)
    ribbon(
        "bar",
        [b0, (b0 + b1) / 2 + DOME.n(48, 0.04) * 0.008, b1],
        lambda q: 0.0115,
        lambda q: 0.006,
        gold,
        BROWN,
        DOME.n(42, 0.04),
        n=12,
        th=0.0045,
        tips=False,
    )
