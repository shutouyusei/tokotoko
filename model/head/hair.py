"""Hair: a sheet that splits into teeth, the hair of the nape under it, and the loose locks."""

import math
from dataclasses import dataclass
from itertools import product
from typing import Callable, Optional, Sequence, Tuple

import numpy as np
from mathutils import Vector

from core.curves import Pt, Surf, bezier, lerp, smoothstep
from core.grid import GAP, HIDDEN, Grid
from core.materials import Paint, toon
from core.mesh import fin, ribbon, weld
from head.hair_shape import DOME, NAPE, TOP, Tooth, back_inner, back_outer, lock_front, rho_at
from head.looks import TEAL


@dataclass(frozen=True)
class Cut:
    """Measures of a sheet."""

    top: float  # height of its upper edge
    thick: float
    bulge: float  # how far a lock stands out in its middle
    dome: int  # rows down to the valleys, and from there to the tips
    hang: int = 26
    across: int = 20  # cells across one tooth


def lay(tooth: Tooth, cut: Cut, r: int, u: float) -> Tuple[Pt, Tuple[float, float], float, float]:
    """Point in row r at u across a tooth: (azimuth, z, rho), height of the outer and the inner side, shadow, width of the outline."""
    VL, CL, T, CR, VR, k, hw = tooth
    pe, pt = (1.7, 1.0) if k > 0.9 else (3.2, 0.8)
    slim = min(1, abs(VR[0] - VL[0]) / 14)  # a narrow strip of the dome must not bulge into a ridge
    J, v = lerp(VL, VR, u), 2 * u - 1
    pf = 1 - abs(v) ** 3
    if r <= cut.dome:
        s = r / cut.dome
        a, z = J[0], cut.top - (cut.top - J[1]) * s**1.6
        rho = 1 + (J[2] - 1) * s**3
        e = 1 + (pf - 1) * smoothstep((s - 0.94) / 0.06)
        bl = slim * cut.bulge * (1 - v * v) * smoothstep((s - 0.55) / 0.45)
        sh, width = 0.92 * abs(v) ** pe - (z - J[1]) / hw, 1.0
    else:
        t = (r - cut.dome) / cut.hang
        a, z, rho = lerp(bezier(VL, CL, T, t), bezier(VR, CR, T, t), u)
        e = pf * (1 - t * t)
        bl = (slim + (1 - slim) * smoothstep(t * 3)) * cut.bulge * (1 - v * v) * (1 - t**3)
        sh, width = 0.92 * abs(v) ** pe + pt * t, 1 - 0.7 * smoothstep(t * 1.6 - 0.6)
    if 0.04 < u < 0.96 and T != VR:  # no line where the sheet tucks under above a pulled-in valley
        width *= 1 - 0.97 * smoothstep(1.4 - abs(r - cut.dome) / 8) * min(1, max(0, 0.95 - J[2]) / 0.08)
    return (a, z, rho), (bl, bl - (cut.thick + bl) * e), sh * k, width


def sheet(name: str, sf: Surf, teeth: Sequence[Tooth], mat: Paint, cut: Cut) -> None:
    """Smooth dome whose lower edge splits into Bezier locks.

    Each tooth is (left valley, left control, tip, right control, right valley, shade, wedge height).
    """
    rows, columns = cut.dome + cut.hang + 1, cut.across + 1
    V, U, SH, LW = [], [], [], []
    for r, side, tooth, i in product(range(rows), (0, 1), teeth, range(columns)):
        at, lift, shade, width = lay(tooth, cut, r, i / cut.across)
        V.append(sf.p(*at) + sf.n(*at) * lift[side])
        U.append((at[0] / 360 + 0.5, (at[1] + 0.6) / 1.2))
        SH.append(shade)
        LW.append(width)
    # neighbours meet in the same points, which must lie in the same shadow
    sides = np.reshape(SH, (rows, 2, len(teeth), columns))
    places = np.reshape(V, (rows, 2, len(teeth), columns, 3))
    before, reach = np.roll(sides, 1, axis=2)[..., -1], np.roll(places, 1, axis=2)[..., -1, :]
    meet = np.linalg.norm(places[..., 0, :] - reach, axis=-1) < 1e-5
    joint = np.where(meet, (sides[..., 0] + before) / 2, sides[..., 0])
    sides[..., -1] = np.where(np.roll(meet, -1, axis=2), np.roll(joint, -1, axis=2), sides[..., -1])
    sides[..., 0] = joint
    half = len(teeth) * columns
    grid = Grid(rows, 2 * half, strip=columns, teeth=len(teeth), shared=cut.dome)
    cells = grid.cells()
    cells[: cut.dome // 2, half:] = HIDDEN  # the skull covers the upper part of the inner side
    cells[:, cut.across :: columns] = GAP  # nothing between one tooth and the next
    weld(
        name,
        V,
        grid,
        mat,
        TEAL,
        uv=U,
        sh=sides.ravel(),
        width=LW,
        cells=cells,
        care=([1.0] * half + [0.35] * half) * grid.rows,
    )


def flick(
    name: str,
    a: float,
    dz: float,
    teeth: Sequence[Tooth],
    mat: Paint,
    turn: float = 11,
    t: float = 0.026,
    sink: Optional[Callable[[Vector], Vector]] = None,
) -> None:
    """Blade that leaves the dome along its tangent and ends in an upturned point; edges read from the front contour."""
    s = 1 if a > 0 else -1
    pull = lambda z, q: 1 + (rho_at(teeth, a, z) - 1) * (1 - q)
    edge = lambda P: [
        DOME.p(a + s * turn * (i / 5) ** 2, z + dz, r * pull(z + dz, i / 5)) for i, (z, r) in enumerate(P)
    ]
    top = edge([(0.300, 0.972), (0.215, 0.995), (0.140, 1.016), (0.070, 1.058), (0.022, 1.135), (0.014, 1.235)])
    low = edge([(0.160, 0.900), (0.085, 0.930), (0.020, 0.965), (-0.012, 1.030), (-0.012, 1.125), (0.014, 1.235)])
    nrm = (DOME.p(a + 2, dz) - DOME.p(a - 2, dz)).normalized()
    fin(
        name,
        top,
        low,
        nrm,
        lambda q: t * min(1, q / 0.3 + 0.2) * (1 - q) ** 0.8,
        mat,
        TEAL,
        shade=lambda q, c: 0.34 * q - 0.36 * c + 0.10,
        sink=sink,
    )


def edges(teeth: Sequence[Tooth], hang: Tooth) -> None:
    """Threads that draw the locks beside the face, whose sheets turn their edge to the viewer in front."""
    behind = [DOME.p(*bezier(*hang[:3], i / 16)) for i in range(17)]
    front = [p + Vector((0.002, -0.005, -0.002)) for p in lock_front(teeth)]
    thin = lambda q: 0.0034 * max(0, math.sin(math.pi * (0.03 + 0.94 * q))) ** 0.6
    for s in (-1, 1):
        for name, edge in (("lock_edge", front), ("hang_edge", behind)):
            ribbon(
                f"{name}{s}", [(s * p.x, p.y, p.z) for p in edge], thin, thin, None, TEAL, Vector((s, 0, 0)), n=80, m=4
            )


def ahoge(mat: Paint) -> None:
    """The long curl on the crown."""
    path = [
        (0.004, -0.205, 0.492),
        (-0.044, -0.235, 0.548),
        (-0.070, -0.238, 0.612),
        (-0.046, -0.205, 0.667),
        (0.022, -0.166, 0.692),
        (0.104, -0.126, 0.664),
    ]
    crescent = lambda q: max(0.02, math.sin(math.pi * min(1, q**0.80)) ** 1.1)
    ribbon(
        "ahoge",
        path,
        lambda q: 0.036 * crescent(q),
        lambda q: 0.023 * crescent(q),
        mat,
        TEAL,
        Vector((0.55, -0.83, 0)),
        n=110,
        m=22,
        care=2.5,
        shade=lambda q, c: 0.30 + 0.27 * c - 0.1 * q,
    )


def hair(teeth: Sequence[Tooth], paint: str) -> None:
    """All hair; teeth are the bangs, paint is the image with the strands and highlights."""
    main, inner, plain = (
        toon("hair", "#ffffff", "#b9d1d2", paint),
        toon("hair_in", "#a6cac5", "#cfe0df"),
        toon("hair_plain", "#d0e5d8", "#b9d1d2"),
    )
    shell = [*teeth, *back_outer()]
    sheet("hair_sheet", DOME, shell, main, Cut(TOP, thick=0.03, bulge=0.012, dome=52))
    sheet("hair_nape", NAPE, back_inner(), inner, Cut(0.12, thick=0.012, bulge=0.006, dome=20))
    edges(teeth, shell[len(teeth)])
    flick("flick_r", -84, 0.000, shell, plain)
    flick("flick_l", 97, -0.075, shell, plain)
    # the back sheet has no such tip, so this one sinks into the hair except from the side
    flick(
        "flick_b",
        176,
        -0.075,
        shell,
        plain,
        turn=5,
        t=0.016,
        sink=lambda p: Vector((p.x * 0.74, 0.05 + (p.y - 0.05) * 0.74, p.z)),
    )
    ahoge(plain)
