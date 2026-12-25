"""Ears: outline and folds traced from the profile on the design sheet, standing out from the head toward the back."""

import math
from dataclasses import replace
from pathlib import Path
from typing import Tuple

from mathutils import Vector

from core.curves import loop, smoothstep
from core.grid import Grid
from core.mesh import weld
from core.raster import raster
from head.looks import BROWN, SKIN

# trace units: the ear on the side sheet enlarged 8 times, 880 x 1360
W, H = 880, 1360
RIM = [
    (390, 150),
    (470, 148),
    (560, 175),
    (650, 245),
    (715, 340),
    (755, 450),
    (770, 570),
    (750, 700),
    (700, 810),
    (620, 930),
    (520, 1040),
    (400, 1140),
    (280, 1220),
    (190, 1250),
    (105, 1235),
    (50, 1160),
    (50, 1000),
    (95, 720),
    (180, 430),
    (290, 220),
]
CENTRE = (430, 640)
SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<path d="M300 420 Q340 285 430 278 Q525 290 590 400 Q540 345 460 338 Q390 345 320 415 Z" fill="#f3c8b9"/>
<path d="M200 640 Q250 440 330 405 Q400 350 460 345 Q590 350 620 560 Q615 640 572 712 Q545 620 470 595 Q468 700 483 770 Q450 900 380 932 Q250 960 160 1030 Q135 960 200 890 Q265 800 262 745 Q245 690 200 640 Z" fill="#ecb9aa"/>
<g fill="#6b2c24"><path d="M300 420 Q400 331 465 331 Q567 341 609 465 Q630 530 622 586 Q612 530 588 472 Q545 362 460 359 Q400 357 310 432 Z"/>
<path d="M290 512 Q335 482 368 496 Q335 500 298 524 Z"/><path d="M345 520 Q425 516 454 612 Q412 545 345 520 Z"/>
<path d="M215 650 Q288 725 280 792 Q266 852 200 918 Q162 962 167 1000 L160 1034 Q132 972 150 946 Q190 880 244 812 Q262 758 215 690 Z"/>
<path d="M160 1034 Q190 976 300 952 Q400 926 440 858 Q465 815 480 785 Q472 884 387 944 Q310 974 240 988 Q190 1004 160 1034 Z"/></g></svg>'''


def _yz(p: Tuple[float, float]) -> Tuple[float, float]:
    """Trace units to model units (side sheet: 682 px per unit, axis at 414, crown at 143)."""
    return (455 + p[0] / 8 - 414) / 682, 0.548 - (585 + p[1] / 8 - 143) / 682


def ears(tex: Path, n: int = 96, m: int = 14, th: float = 0.013) -> None:
    """Lens-shaped plate inside the traced rim; the folds are painted on its outer face."""
    mat = replace(SKIN, paint=raster(SVG, tex / "ear.png", 220))
    rim = [loop(RIM, i / n) for i in range(n)]
    for s in (-1, 1):
        V, U = [], []
        for face in (1, -1):
            for j in range(m) if face > 0 else range(m - 2, -1, -1):
                r = max(0.02, math.sin(math.pi / 2 * j / (m - 1)))
                for a, b in rim:
                    X, Y = CENTRE[0] + (a - CENTRE[0]) * r, CENTRE[1] + (b - CENTRE[1]) * r
                    y, z = _yz((X, Y))
                    base = 0.314 + 0.040 * smoothstep((z + 0.33) / 0.13) + 0.85 * (y - 0.08)
                    V.append(Vector((s * (base + face * th * math.sqrt(max(0, 1 - r * r))), y, z)))
                    U.append((X / W, 1 - Y / H) if face > 0 else (-1, -1))
        weld(f"ear{s}", V, Grid(2 * m - 1, n, around=True, caps=True), mat, BROWN, 0.0066, uv=U)
