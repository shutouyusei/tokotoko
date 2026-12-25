"""Painted layers of the clothes: seams and pocket of the overalls, scribble on the sleeve patch."""

from typing import Sequence, Tuple

from mathutils import Vector

PX, X0, Z0 = 2000, -0.45, -0.60  # pixels per unit and the upper left corner of the denim layer


def denim_uv(p: Vector) -> Tuple[float, float]:
    """Place on the denim image, which is laid on from the front."""
    return (p.x - X0) * PX / 1800, 1 + (p.z - Z0) * PX / 1800


def _p(x: float, z: float) -> str:
    return f"{(x - X0) * PX:.1f} {(Z0 - z) * PX:.1f}"


def _path(points: Sequence[Tuple[float, float]], close: bool = False) -> str:
    return '<path d="M' + " L".join(_p(*q) for q in points) + (' Z"/>' if close else '"/>')


def denim_svg() -> str:
    """Front view of the overalls, transparent where the cloth shows."""
    pocket = [(-0.108, -0.808), (0.108, -0.808), (0.110, -0.940), (0, -0.988), (-0.110, -0.940)]
    strong = [
        _path(pocket, True),
        _path([(-0.40, -1.032), (0.40, -1.032)]),
        _path([(-0.40, -1.101), (0.40, -1.101)]),
        f'<path d="M{_p(0.046, -1.104)} L{_p(0.046, -1.205)} Q{_p(0.044, -1.258)} {_p(-0.004, -1.272)}"/>',
    ]
    fine = [
        _path([(-0.004, -0.716), (-0.004, -0.808)]),
        _path([(0.005, -0.716), (0.005, -0.806)]),
        _path([(0, -0.828), (0, -0.968)]),
        _path([(0, -0.99), (0, -1.032)]),
        _path([(-0.078, -0.733), (-0.012, -0.733)]),
        _path([(0.013, -0.733), (0.078, -0.733)]),
        _path([(-0.086, -0.829), (-0.008, -0.829)]),
        _path([(0.008, -0.829), (0.086, -0.829)]),
        _path([(-0.090, -0.836), (-0.090, -0.925)]),
        _path([(0.090, -0.836), (0.090, -0.925)]),
        _path([(-0.086, -0.930), (-0.010, -0.964)]),
        _path([(0.010, -0.964), (0.086, -0.930)]),
    ]
    fine += [_path([(s * x, -1.034), (s * x, -1.100)]) for s in (-1, 1) for x in (0.112, 0.120, 0.136)]
    fine += [f'<path d="M{_p(s * 0.165, -1.13)} Q{_p(s * 0.185, -1.20)} {_p(s * 0.235, -1.225)}"/>' for s in (-1, 1)]
    shade = [
        _path(
            [
                (s * 0.46, -0.60),
                (s * 0.134, -0.70),
                (s * 0.136, -0.95),
                (s * 0.146, -1.08),
                (s * 0.150, -1.20),
                (s * 0.158, -1.335),
                (s * 0.46, -1.40),
            ],
            True,
        )
        for s in (-1, 1)
    ]
    crease = [
        f'<path d="M{_p(s * 0.002, -1.325)} Q{_p(s * 0.06, -1.300)} {_p(s * 0.130, -1.282)} Q{_p(s * 0.07, -1.318)} {_p(s * 0.022, -1.345)} Z"/>'
        for s in (-1, 1)
    ]
    crease.append(
        f'<path d="M{_p(-0.10, -1.112)} Q{_p(0, -1.125)} {_p(0.10, -1.112)} L{_p(0.10, -1.103)} L{_p(-0.10, -1.103)} Z"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1800" viewBox="0 0 1800 1800"><g fill="#7191ab" opacity=".85">{"".join(shade)}</g><g fill="#7191ab">{"".join(crease)}</g>'
        f'<g fill="none" stroke="#2d3f4e" stroke-linecap="round" stroke-linejoin="round"><g stroke-width="8.5">{"".join(strong)}</g><g stroke-width="5" stroke="#4d6a82">{"".join(fine)}</g></g></svg>'
    )


PATCH = """<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256"><g fill="none" stroke="#f4efb4" stroke-width="17" stroke-linecap="round" stroke-linejoin="round">
<path d="M60 58 H128 M150 74 H196 M58 112 H190 M92 150 H200 M62 188 H118 M140 196 H188 M132 112 V150"/></g></svg>"""
