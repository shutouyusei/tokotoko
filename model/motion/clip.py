"""What a motion is made of: keys, the curves between them, and the finished frames."""

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from motion.legs import legs
from rig.pose import Move, Pose, Turn

FPS = 30
BLINK = ("half", "closed", "closed", "half")  # one frame each

# A state names turns of bones, and further "move" (of the hips), "leftStep" and "rightStep" (of the ankles, both in units
# from their place at rest) and "leftSole" and "rightSole" (see legs()). What it does not name is as at rest.
State = Mapping[str, Turn]
Key = Tuple[float, State]  # seconds, state


@dataclass(frozen=True)
class Mark:
    """A drawing beside her, from marks.py; it faces the viewer."""

    name: str
    x: float  # units from the middle of the picture, to the right and up
    y: float
    size: float = 0.3  # length of its edge
    turn: float = 0.0  # degrees, anticlockwise
    flip: bool = False


@dataclass(frozen=True)
class Frame:
    """All that is needed to draw her once."""

    pose: Pose
    hips: Move
    eyes: str = "open"
    ahead: float = 0.0  # units she has moved ahead since the frame before
    fists: bool = False
    marks: Tuple[Mark, ...] = ()


@dataclass(frozen=True)
class Clip:
    """A motion; a loop goes on with its first frame after the last."""

    frames: Tuple[Frame, ...]
    loop: bool = False


def curve(times: Sequence[float], values: Sequence[Turn], at: np.ndarray, period: float = 0.0) -> np.ndarray:
    """Smooth curve through the values, which rests at every turning point and never overshoots."""
    t, y = np.array(times, dtype=float), np.array(values, dtype=float)
    if period:
        t, y = np.concatenate([t - period, t, t + period]), np.concatenate([y] * 3)
        at = at % period
    if len(t) == 1:
        return np.repeat(y, len(at), axis=0)
    h = np.diff(t)[:, None]
    rise = np.diff(y, axis=0) / h
    slope = np.zeros_like(y)
    before, after = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    on = rise[:-1] * rise[1:] > 0  # elsewhere the curve turns around
    inverse = lambda x: np.divide(1, x, out=np.zeros_like(x), where=on)
    slope[1:-1] = np.divide(
        before + after, before * inverse(rise[:-1]) + after * inverse(rise[1:]), out=np.zeros_like(rise[1:]), where=on
    )
    i = np.clip(np.searchsorted(t, at, side="right") - 1, 0, len(t) - 2)
    h, u = h[i], np.clip((at - t[i])[:, None] / h[i], 0, 1)
    return (
        y[i] * (1 + 2 * u) * (1 - u) ** 2
        + h * slope[i] * u * (1 - u) ** 2
        + y[i + 1] * u * u * (3 - 2 * u)
        + h * slope[i + 1] * u * u * (u - 1)
    )


def play(
    keys: Sequence[Key],
    seconds: float,
    *,
    loop: bool = False,
    late: Optional[Mapping[str, float]] = None,
    blinks: Sequence[float] = (),
    smile: Tuple[float, float] = (0, 0),
) -> List[Frame]:
    """The frames between the keys.

    Args:
        keys: States at certain times; between them every value goes its own smooth way.
        late: Seconds by which some of the names trail behind the others.
        blinks: When she blinks.
        smile: From when to when her eyes smile; they close and open through a blink.
    """
    late = late or {}
    at = np.arange(round(seconds * FPS) + (0 if loop else 1)) / FPS
    names = dict.fromkeys(name for _, state in keys for name in state)
    values = {
        name: curve(
            [t for t, _ in keys], [s.get(name, (0, 0, 0)) for _, s in keys], at - late.get(name, 0), seconds * loop
        )
        for name in names
    }
    states = [{name: tuple(map(float, v[i])) for name, v in values.items()} for i in range(len(at))]
    return [frame(state, eyes) for state, eyes in zip(states, _eyes(len(at), blinks, smile))]


def frame(state: State, eyes: str = "open", ahead: float = 0.0) -> Frame:
    """Bend the legs so that the feet stand where the state wants them."""
    turns: Dict[str, Turn] = {n: v for n, v in state.items() if not n.endswith(("move", "Step", "Sole"))}
    return Frame({**turns, **legs(state)}, state.get("move", (0, 0, 0)), eyes, ahead)


def _eyes(count: int, blinks: Sequence[float], smile: Tuple[float, float]) -> List[str]:
    """How her eyes are in every frame."""
    first, last = (round(t * FPS) for t in smile)
    spans = [(round(t * FPS), BLINK) for t in blinks]
    if last > first:
        spans.append((first, ("half", *["smile"] * (last - first - 2), "half")))
    out = ["open"] * count
    for start, looks in spans:
        if start < 0 or start + len(looks) > count or any(eyes != "open" for eyes in out[start : start + len(looks)]):
            raise ValueError(f"her eyes are not free for {len(looks)} frames from frame {start}")
        out[start : start + len(looks)] = looks
    return out
