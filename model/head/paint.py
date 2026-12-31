"""Draws what is painted on the face and on the hair, as SVG."""

import math
import random
from typing import Callable, List, Sequence, Tuple

from core.curves import Pt, Surf, spline
from head.eyes import eye

FACE_PX = 1862  # texture pixels per model unit; x=0,z=0 is the texture centre


def _f(x: float, z: float) -> str:
    return f"{1024 + x * FACE_PX:.1f} {1024 - z * FACE_PX:.1f}"


def _mouth(look: str) -> str:
    """A smile, a laugh that shows her teeth, or a mouth that wails while her eyes are squeezed shut."""
    line = 'fill="none" stroke="#6b2f28" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"'
    if look == "laugh":
        lips, tongue = "M-92 -34 Q0 -12 92 -34 C92 28 48 66 0 66 C-48 66 -92 28 -92 -34 Z", 58
        teeth = '<path d="M-100 -50 L100 -50 L92 -14 Q0 8 -92 -14 Z" fill="#fff"/>'
    elif look == "tight":
        lips, tongue = "M-70 40 C-78 -4 -40 -34 0 -34 C40 -34 78 -4 70 40 Q34 22 0 24 Q-34 22 -70 40 Z", 30
        teeth = ""
    else:
        return (
            f'<path d="M{_f(-0.078, -0.339)} Q{_f(-0.050, -0.365)} {_f(-0.012, -0.369)}" {line}/>'
            f'<path d="M{_f(0.012, -0.369)} Q{_f(0.050, -0.365)} {_f(0.078, -0.339)}" {line}/>'
        )
    return (
        f'<clipPath id="lips"><path d="{lips}"/></clipPath><g transform="translate({_f(0, -0.352)})">'
        f'<path d="{lips}" fill="#d9706a"/><g clip-path="url(#lips)">'
        f'<ellipse cy="{tongue}" rx="58" ry="34" fill="#f5a69b"/>{teeth}</g><path d="{lips}" {line}/></g>'
    )


def face_svg(shadows: Sequence[Sequence[Tuple[float, float]]], look: str) -> str:
    """Face seen from the front; shadows are (x, z) polygons cast by the hair, look is one of EYES."""
    sh = "".join('<path d="M' + " L".join(_f(x, z) for x, z in poly) + ' Z"/>' for poly in shadows)
    s = FACE_PX / 2048
    eyes = "".join(
        f'<g transform="translate({_f(k * 0.1945, -0.169).replace(" ", ",")}) scale({s})">{eye(k, look)}</g>'
        for k in (-1, 1)
    )
    blush = "".join(
        f'<ellipse cx="{1024 + k * 0.222 * FACE_PX}" cy="{1024 + 0.305 * FACE_PX}" rx="172" ry="135" fill="url(#bl)"/>'
        for k in (-1, 1)
    )
    hatch = "".join(
        f'<path d="M{_f(x + 0.009, -0.283)} L{_f(x - 0.009, -0.314)}"/>'
        for x in (-0.245, -0.222, -0.199, 0.196, 0.219, 0.242, 0.265)
    )
    brow = "".join(
        f'<path d="M{_f(k * 0.134, 0.056)} Q{_f(k * 0.215, 0.099)} {_f(k * 0.296, 0.032)} Q{_f(k * 0.215, 0.081)} {_f(k * 0.134, 0.056)} Z"/>'
        for k in (-1, 1)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="0 0 2048 2048"><defs>
<radialGradient id="bl"><stop offset="0" stop-color="#ff9f8c" stop-opacity=".5"/><stop offset=".5" stop-color="#ffa898" stop-opacity=".28"/><stop offset=".84" stop-color="#ffb0a0" stop-opacity="0"/></radialGradient>
<linearGradient id="iris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b7470"/><stop offset=".45" stop-color="#3f9086"/><stop offset=".75" stop-color="#74bd9f"/><stop offset="1" stop-color="#a4dab7"/></linearGradient>
<linearGradient id="ring" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#184a48"/><stop offset=".6" stop-color="#21605b"/><stop offset="1" stop-color="#4f9b86"/></linearGradient>
<linearGradient id="lash" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3d1c17"/><stop offset=".6" stop-color="#4a221b"/><stop offset="1" stop-color="#7c3a2e"/></linearGradient></defs>
<g fill="#fad8ca">{sh}</g>{blush}<g stroke="#ea9c8d" stroke-width="5" stroke-linecap="round">{hatch}</g>{eyes}<g fill="#8a6a5c">{brow}</g>
<ellipse cx="{1024 + 0.001 * FACE_PX:.1f}" cy="{1024 + 0.268 * FACE_PX:.1f}" rx="6" ry="7.5" fill="#6b3a33"/><path d="M{_f(0.004, -0.247)} l5 -14" stroke="#fff" stroke-width="8" stroke-linecap="round"/>
{_mouth(look)}</svg>'''


W, H = 4096, 2048


def _h(a: float, z: float) -> str:
    return f"{(a / 360 + 0.5) * W:.1f} {(1 - (z + 0.6) / 1.2) * H:.1f}"


def _stroke(p0: Pt, c: Pt, p1: Pt, w: float, col: str) -> str:
    """Hairline that is thickest in the middle and vanishes at both ends."""
    return f'<path d="M{_h(*p0)} Q{_h(c[0] - w, c[1])} {_h(*p1)} Q{_h(c[0] + w, c[1])} {_h(*p0)} Z" fill="{col}"/>'


def _curve(P: Sequence[Pt], w: float, col: str) -> str:
    """Longer drawn line through several (azimuth, height) points, tapered at both ends."""
    n, L, R = 40, [], []
    for i in range(n + 1):
        q = i / n
        a, z = spline(P, (len(P) - 1) * q)
        d = w / 2 * min(1, 5 * q, 3 * (1 - q))
        L.append(_h(a - d, z))
        R.append(_h(a + d, z))
    return f'<path d="M{" L".join(L + R[::-1])} Z" fill="{col}"/>'


def _gloss(a: float, z: float, w: float, h: float, n: int, rnd: random.Random) -> str:
    """Painted highlight: rounded upright strokes of uneven length that merge into one patch."""
    out = []
    for i in range(n):
        c, q = a - w / 2 + w * (i + 0.5) / n, h / 2 * rnd.uniform(0.62, 1.0)
        rx, cz = w / n * rnd.uniform(0.50, 0.80), z + h * rnd.uniform(-0.12, 0.12)
        x, y = (c / 360 + 0.5) * W, (1 - (cz + 0.6) / 1.2) * H
        out.append(
            f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx / 360 * W:.1f}" ry="{q / 1.2 * H:.1f}" transform="rotate({rnd.uniform(-7, 7):.1f} {x:.1f} {y:.1f})"/>'
        )
    return "".join(out)


def hair_svg(sf: Surf, rho: Callable[[float, float], float], look: str) -> str:
    """Hair paint in (azimuth, height) space; rho tells how far the sheet is pulled in, look is one of EYES."""
    rnd = random.Random(7)

    def f(x: float, z: float) -> Tuple[float, float]:
        a = 0.0
        for _ in range(12):
            a = (a + sf.fx(x, z, rho(a, z))[0]) / 2
        return a, z

    def g(y: float, z: float) -> Tuple[float, float]:
        """Azimuth of the point of the sheet that a viewer at her left sees at (y, z)."""
        a = 80.0
        for _ in range(20):
            _, _, fr, bk = sf.at(z)
            a = (a + math.degrees(math.acos(max(-1, min(1, ((fr + bk) / 2 - y) / ((bk - fr) / 2 * rho(a, z))))))) / 2
        return a, z

    iv = lambda x, y, z: sf.inv(x, y, z)[:2]
    b = lambda x, z: (180 - sf.fx(x, z)[0], z)
    line, mark = "#35655f", "#a5c4be"
    body: List[str] = []
    for s in (-1, 1):
        # crown creases next to the parting, front then back
        for p0, c1, p1, c2 in (
            (f(s * 0.066, 0.449), f(s * 0.166, 0.470), f(s * 0.235, 0.366), f(s * 0.150, 0.425)),
            (f(s * 0.025, 0.505), f(s * 0.095, 0.528), f(s * 0.125, 0.506), f(s * 0.08, 0.508)),
            (b(s * 0.055, 0.490), b(s * 0.12, 0.508), b(s * 0.195, 0.445), b(s * 0.12, 0.478)),
        ):
            body.append(
                f'<path d="M{_h(*p0)} Q{_h(*c1)} {_h(*p1)} Q{_h(*c2)} {_h(*p0)} Z" fill="{mark}"/><path d="M{_h(*p0)} Q{_h(*c1)} {_h(*p1)}" fill="none" stroke="{line}" stroke-width="5" stroke-opacity=".8"/>'
            )
        # flow lines
        for p0, c1, p1, w in (
            (f(s * 0.115, 0.345), f(s * 0.165, 0.24), f(s * 0.150, 0.12), 0.5),
            ((s * 122, 0.16), (s * 124, 0.0), (s * 141, -0.09), 1.0),
            ((s * 118, 0.02), (s * 121, -0.06), (s * 129, -0.14), 0.7),
            ((s * 151, 0.43), (s * 148, 0.34), (s * 150, 0.24), 0.5),
            ((s * 28, 0.539), (s * 34, 0.52), (s * 40, 0.488), 1.6),
            ((s * 84, 0.540), (s * 86, 0.52), (s * 88, 0.485), 1.6),
            ((s * 134, 0.539), (s * 134, 0.52), (s * 137, 0.490), 1.6),
            ((s * 109, 0.42), (s * 112, 0.27), (s * 110, 0.14), 0.5),
        ):
            body.append(_stroke(p0, c1, p1, w, line))
        body.append(_stroke(b(s * 0.035, 0.47), b(s * 0.085, 0.42), b(s * 0.135, 0.31), 1.6, mark))
        body.append(
            f'<path d="M{_h(180 - s * 29, 0.02)} Q{_h(180 - s * 25, -0.12)} {_h(180 - s * 17, -0.185)} Q{_h(180 - s * 26, -0.15)} {_h(180 - s * 29, 0.02)} Z" fill="{mark}"/>'
        )
        body.append(
            _stroke(
                (180 - s * 16.5, 0.02 + s * 0.02), (180 - s * 17.5, -0.10), (180 - s * 7, -0.22 + s * 0.04), 0.8, line
            )
        )
    wx, wz = _h(*f(0.05, -0.045)).split()
    body.append(f'<ellipse cx="{wx}" cy="{wz}" rx="150" ry="170" fill="url(#warm)"/>')
    # strand lines rising from the notches of the bangs and from the front of the ear locks
    for v, c, p1, w in (
        (f(-0.044, 0.006), f(-0.075, 0.07), f(-0.100, 0.150), 0.55),
        (f(0.022, -0.022), f(-0.010, 0.04), f(-0.022, 0.085), 0.5),
    ):
        body.append(_stroke(v, c, p1, w * 1.7, line))
    for s in (-1, 1):
        v4, tm, spl = iv(s * 0.301, -0.285, 0.035), iv(s * 0.368, -0.070, -0.085), iv(s * 0.402, 0.040, -0.200)
        body.append(_stroke(v4, f(s * 0.272, 0.11), f(s * 0.216, 0.19), 1.0, line))
        # the two long lines that frame the lock in front of the ear, from its edges up to the crown
        body.append(
            _curve(
                [tm]
                + [
                    (s * a, z)
                    for a, z in (g(-0.068, 0.0), g(-0.079, 0.11), g(-0.108, 0.26), g(-0.152, 0.376), g(-0.21, 0.42))
                ],
                0.75,
                line,
            )
        )
        body.append(
            _curve(
                [(s * 100, -0.112)]
                + [
                    (s * a, z)
                    for a, z in (g(0.133, -0.03), g(0.126, 0.06), g(0.097, 0.215), g(0.038, 0.362), g(-0.08, 0.462))
                ],
                0.75,
                line,
            )
        )
        body.append(_stroke(spl, (spl[0] + s * 2.1, spl[1] + 0.035), (spl[0] + s * 3, spl[1] + 0.070), 0.9, line))
    # the S-shaped strand near the parting
    p0, p1 = f(-0.046, 0.398), f(0.072, 0.104)
    body.append(
        f'<path d="M{_h(*p0)} Q{_h(*f(-0.112, 0.19))} {_h(*p1)} Q{_h(*f(-0.03, 0.175))} {_h(*f(-0.040, 0.37))} Z" fill="#c2ddd3"/>'
    )
    body.append(
        _stroke(p0, f(-0.115, 0.19), p1, 0.7, line) + _stroke(f(-0.036, 0.36), f(-0.040, 0.175), p1, 0.55, line)
    )
    gloss = "".join(
        _gloss(*g, rnd)
        for g in (
            (-73, 0.335, 24, 0.15, 5),
            (74, 0.335, 24, 0.15, 5),
            (-49, 0.29, 13, 0.12, 3),
            (50, 0.29, 13, 0.12, 3),
            (-28, 0.258, 9, 0.072, 4),
            (-14.5, 0.25, 5, 0.062, 2),
            (3.5, 0.25, 7, 0.055, 4),
            (14, 0.250, 5, 0.055, 2),
            (26, 0.252, 7, 0.062, 3),
            (-112, 0.275, 8, 0.085, 3),
            (110, 0.27, 8, 0.085, 3),
            (133, 0.325, 23, 0.13, 5),
            (-134, 0.325, 24, 0.13, 5),
            (157, 0.255, 6.5, 0.080, 2),
            (-155, 0.255, 7.5, 0.085, 3),
            (169, 0.25, 5, 0.060, 2),
            (-171, 0.25, 5, 0.065, 2),
        )
    )
    # brows drawn over the bangs, as on the sheet; with her eyes squeezed shut their outer ends hang
    near, low, arch, under, end = (
        (0.128, 0.100, 0.082, 0.060, 0.012) if look == "tight" else (0.134, 0.056, 0.099, 0.081, 0.032)
    )
    brow = "".join(
        f'<path d="M{_h(*f(s * near, low))} Q{_h(*f(s * 0.215, arch))} {_h(*f(s * 0.296, end))} Q{_h(*f(s * 0.215, under))} {_h(*f(s * near, low))} Z" fill="#54857c"/>'
        for s in (-1, 1)
    )
    wrap = "".join(
        f'<g transform="translate({dx} 0)">{"".join(body)}<g fill="#ecf8e3">{gloss}</g>{brow}</g>' for dx in (-W, 0, W)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><linearGradient id="h" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#d1e6d8"/><stop offset=".55" stop-color="#d0e5d8"/><stop offset=".78" stop-color="#bfd9d1"/><stop offset=".92" stop-color="#a8cac5"/></linearGradient>
<radialGradient id="warm"><stop offset="0" stop-color="#e6e4d2" stop-opacity=".8"/><stop offset="1" stop-color="#e6e4d2" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" fill="url(#h)"/>{wrap}</svg>'''
