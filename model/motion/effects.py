"""When the marks beside her come and go, and how they move; marks.py draws them."""

from dataclasses import replace
from math import pi, sin
from typing import Callable, Optional, Sequence, Tuple

from motion.clip import FPS, Frame, Mark

Show = Callable[[float], Optional[Mark]]  # the mark at a time, or None while it is not there


def marked(frames: Sequence[Frame], shows: Sequence[Show]) -> Tuple[Frame, ...]:
    """The same frames with the marks that are to be seen in each."""
    return tuple(
        replace(f, marks=tuple(mark for mark in (show(i / FPS) for show in shows) if mark))
        for i, f in enumerate(frames)
    )


def burst(start: float, seconds: float, mark: Mark) -> Show:
    """A mark that jumps out in its place and is gone."""

    def show(t: float) -> Optional[Mark]:
        q = (t - start) / seconds
        return replace(mark, size=mark.size * (0.7 + 0.3 * min(1.0, 2 * q))) if 0 <= q < 1 else None

    return show


def rise(start: float, seconds: float, mark: Mark, drift: float, out: float = 0.0) -> Show:
    """A mark that pops up, floats upward and out to a side, swaying by its drift, and shrinks away."""

    def show(t: float) -> Optional[Mark]:
        q = (t - start) / seconds
        if not 0 <= q < 1:
            return None
        size = min(1.0, 0.4 + 4 * q) * min(1.0, 5 * (1 - q))
        sway = sin(2 * pi * q)
        return replace(
            mark,
            x=mark.x + out * q + drift * sway,
            y=mark.y + 0.62 * (1 - (1 - q) ** 1.3),
            size=max(0.02, mark.size * size),
            turn=14 * sway,
        )

    return show
