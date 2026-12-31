"""What is under the clothes: legs with socks, hands and the white shirt, measured from the full-body sheet."""

import math
from typing import List, Sequence, Tuple

import bpy
from mathutils import Vector

from core.cloth import loft, part, rim, shell, solid
from core.curves import smoothstep, spline
from core.grid import HIDDEN, Face, Grid
from core.materials import Swatch
from core.mesh import nearest_normals
from head.looks import BROWN, SKIN

# (z, centre x, half width, front y, back y, squareness)
LEG = [
    (-1.30, 0.170, 0.125, -0.150, 0.100, 2),
    (-1.45, 0.174, 0.115, -0.145, 0.095, 2),
    (-1.60, 0.172, 0.095, -0.122, 0.085, 2),
    (-1.70, 0.186, 0.092, -0.097, 0.103, 2),
    (-1.76, 0.192, 0.090, -0.082, 0.108, 2),
    (-1.85, 0.194, 0.078, -0.062, 0.098, 2),
    (-1.95, 0.194, 0.075, -0.060, 0.095, 2),
]
SHIRT = [
    (-0.534, 0, 0.113, -0.108, 0.110, 2),
    (-0.56, 0, 0.165, -0.128, 0.120, 2),
    (-0.62, 0, 0.200, -0.165, 0.130, 2.1),
    (-0.70, 0, 0.205, -0.200, 0.138, 2.2),
    (-0.82, 0, 0.200, -0.225, 0.140, 2.2),
    (-0.95, 0, 0.195, -0.235, 0.145, 2.2),
]
SOCK = Swatch("#f8f4ee", "#ffffff", "#dcd2d8", "#d5cad2")
TEE = Swatch("#fbf7ee", "#ffffff", "#e6dcdc", "#d8cfd6")
SEAM = "#4a3a3c"
# hand: capsules from point to point with two radii; the fingers point down and away from the body
FINGERS = [
    ((0.588, 0.064, -1.222), (0.655, 0.078, -1.308), 0.0168, 0.0142),
    ((0.594, 0.094, -1.220), (0.672, 0.118, -1.306), 0.0170, 0.0144),
    ((0.592, 0.124, -1.220), (0.666, 0.158, -1.298), 0.0164, 0.0140),
    ((0.584, 0.150, -1.218), (0.645, 0.194, -1.286), 0.0152, 0.0132),
]
THUMB = ((0.548, 0.052, -1.205), (0.560, 0.012, -1.290), 0.0185, 0.0152)
PALM = ((0.535, 0.105, -1.180), (0.580, 0.110, -1.215))


def capsule(
    p: Vector, q: Vector, r0: float, r1: float, flat: float = 1.0, wide: float = 1.0
) -> Tuple[List[Vector], Grid]:
    """Rounded rod; flat and wide scale its section across and along the y axis."""
    d = (q - p).normalized()
    b = (Vector((0, 1, 0)) - d * d.y).normalized()
    c = d.cross(b)
    V, m, k = [], 20, 7
    ends = [(-math.cos(math.pi / 2 * i / k) * r0, math.sin(math.pi / 2 * i / k) * r0, p) for i in range(1, k + 1)] + [
        (math.sin(math.pi / 2 * i / k) * r1, math.cos(math.pi / 2 * i / k) * r1, q) for i in range(k)
    ]
    for along, r, o in ends:
        V += [
            o + d * along + (b * math.cos(2 * math.pi * i / m) * wide + c * math.sin(2 * math.pi * i / m) * flat) * r
            for i in range(m)
        ]
    return V, Grid(len(ends), m, around=True, caps=True)


def fused(
    parts: Sequence[Tuple[List[Vector], Grid]], voxel: float, smooth: int, share: float
) -> Tuple[List[Vector], List[Face], List[Vector]]:
    """Union of overlapping closed parts as one smooth mesh with a share of its faces, and the normals of the full one."""
    V, F = [], []
    for points, grid in parts:
        F += [tuple(i + len(V) for i in f) for f in grid.faces(grid.cells())[0]]
        V += points
    me = bpy.data.meshes.new("fused")
    me.from_pydata([tuple(p) for p in V], [], F)
    o = bpy.data.objects.new("fused", me)
    bpy.context.scene.collection.objects.link(o)
    r, s = o.modifiers.new("remesh", "REMESH"), o.modifiers.new("smooth", "SMOOTH")
    r.mode, r.voxel_size, s.factor, s.iterations = "VOXEL", voxel, 0.5, smooth
    full = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.new("light", "DECIMATE").ratio = share
    light = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = (
        [v.co.copy() for v in light.vertices],
        [tuple(p.vertices) for p in light.polygons],
        nearest_normals(full, [v.co for v in light.vertices]),
    )
    bpy.data.objects.remove(o)
    for m in (me, full, light):
        bpy.data.meshes.remove(m)
    return out


def hands() -> None:
    """Palm and thumb as one form, and the fingers that show below the cuff."""
    rod = lambda p, q, *size: capsule(Vector(p), Vector(q), *size)
    V, F, N = fused(
        [
            rod(*THUMB),
            rod(*PALM, 0.036, 0.034, 0.72, 1.55),
            rod((0.500, 0.100, -1.145), (0.545, 0.105, -1.195), 0.040, 0.038, 0.9, 1.15),
        ],
        0.0042,
        6,
        0.08,
    )
    along, cuff = Vector((0.74, 0, -0.67)), Vector((0.522, 0.1, -1.196))
    part(
        "hand", V, F, SKIN, BROWN, 0.0058, sh=lambda p: 0.5 + 25 * (0.018 - (p - cuff).dot(along)), normals=N, both=True
    )
    for i, finger in enumerate(FINGERS):  # separate, so that a line runs between them
        part(f"finger{i}", *rod(*finger), SKIN, BROWN, 0.0050, both=True)


def fists() -> None:
    """The same hands clenched: the fingers go straight down from the knuckles, and the thumb lies across them."""
    wrist, ahead, down = Vector((0.522, 0, -1.196)), Vector((0.74, 0, -0.67)), Vector((-0.67, 0, -0.74))
    at = lambda along, y, under: wrist + ahead * along + Vector((0, y, 0)) + down * under
    V, F, N = fused(
        [
            capsule(at(0.022, 0.104, 0.004), at(0.046, 0.104, 0.008), 0.042, 0.042, 0.95, 1.35),
            capsule(Vector((0.500, 0.100, -1.145)), Vector((0.545, 0.105, -1.195)), 0.040, 0.038, 0.9, 1.15),
        ],
        0.0042,
        6,
        0.08,
    )
    cuff = wrist + Vector((0, 0.1, 0))
    part(
        "fist", V, F, SKIN, BROWN, 0.0058, sh=lambda p: 0.5 + 25 * (0.018 - (p - cuff).dot(ahead)), normals=N, both=True
    )
    for i, y in enumerate((0.060, 0.090, 0.120, 0.148)):
        low = 0.044 - 0.004 * abs(i - 1)
        part(
            f"knuckle{i}",
            *capsule(at(0.078, y, -0.022), at(0.074, y, low), 0.0205, 0.0185),
            SKIN,
            BROWN,
            0.0050,
            both=True,
        )
    part(
        "fist_thumb",
        *capsule(at(0.030, 0.050, 0.020), at(0.084, 0.082, 0.060), 0.0190, 0.0165),
        SKIN,
        BROWN,
        0.0050,
        both=True,
    )


def legs() -> None:
    """Legs up into the overalls, with socks down into the shoes."""
    knee = lambda p: (
        0.62 * math.exp(-(((p.x - 0.165) / 0.055) ** 2) - ((p.z + 1.625) / 0.050) ** 2) * smoothstep(-p.y / 0.06)
    )
    solid(
        "leg",
        loft(LEG),
        56,
        70,
        SKIN,
        BROWN,
        0.0066,
        sh=lambda p: 0.5 + 25 * (p.z + 1.497 + 0.012 * p.y / 0.1),
        blush=knee,
        both=True,
    )
    grow = lambda q: tuple(a + b for a, b in zip(spline(LEG, q), (0, 0, 0.005, -0.005, 0.005, 0)))
    sock = loft([grow(q) for q in (4.13, 4.5, 5, 5.5, 6)], lambda a, v: 0.010 * math.cos(a) * (1 - v))
    shell(
        "sock",
        sock,
        56,
        24,
        0.005,
        SOCK,
        BROWN,
        0.0060,
        closed=True,
        both=True,
        paint=lambda kind, u, v: HIDDEN if kind == "inner" else 0,
    )
    rim("sock_top", lambda u, v: sock(u, v) + Vector((0, 0, 0.004)), 0, BROWN, 0.0034, both=True)


def shirt() -> None:
    """Shirt whose neckline hangs down in front; the overalls cover its lower part."""
    top = loft(SHIRT, lambda a, v: max(0, math.cos(a)) ** 1.3 * 0.062 * (1 - v) ** 2)
    shell(
        "shirt",
        top,
        72,
        40,
        0.010,
        TEE,
        BROWN,
        0.0056,
        closed=True,
        paint=lambda kind, u, v: HIDDEN if kind == "inner" and v > 0.15 else 0,
    )
    rim("shirt_top", top, 0, BROWN, 0.0028)
    rim("shirt_rib", top, 0.13, SEAM, 0.0017, 0.001)
