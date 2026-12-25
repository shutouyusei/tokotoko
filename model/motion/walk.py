"""Her walk: short quick steps with a bounce."""

from functools import cache
from math import cos, pi, sin
from typing import Callable, Dict, List, Tuple

import numpy as np

from motion.acts import idle
from motion.clip import FPS, Clip, Frame, State, curve, frame
from motion.legs import on_ground
from motion.sway import with_sway
from rig.pose import Turn

SECONDS = 0.8  # for two steps
ON_GROUND = 0.58  # share of that time in which a foot stands
STRIDE = 0.25  # how far ahead of her place at rest a foot comes down, and how far behind it leaves the ground
STRIKE, PUSH = -20, 32  # pitch of the sole when the heel comes down and when the toes leave
SPEED = 2 * STRIDE / (ON_GROUND * SECONDS)
MIDDLE = ON_GROUND / 2  # when a foot stands right under her


@cache
def walk() -> Clip:
    """Two steps, the left foot first."""
    return Clip(with_sway(_steps(), loop=True), loop=True)


def walk_start() -> Clip:
    """From rest until the walk begins: her left foot steps out while she stands on the right one."""
    share = MIDDLE + 0.5  # her left foot passes the right one
    seconds = 2 * (1 - share) * SECONDS  # so that she speeds up evenly
    frames = _change(seconds, lambda t: (share + (1 - share) * t * t, _ease(t / 0.8)), 0.5, 0.0)
    return Clip(with_sway(frames[:-1], before=idle().frames, after=walk().frames[-1]))


def walk_stop() -> Clip:
    """From the first frame of the walk to rest: she slows down on her left foot and sets the right one beside it."""
    seconds = 2 * MIDDLE * SECONDS
    frames = _change(seconds, lambda t: (MIDDLE * t * (2 - t), 1 - _ease((t - 0.3) / 0.7)), 0.0, SPEED / FPS)
    return Clip(with_sway(frames, before=_steps() * 3, after=idle().frames[0]))


def _steps() -> List[Frame]:
    """The frames of the walk, with stiff hair."""
    count = round(SECONDS * FPS)
    return [frame(_state(i / count), ahead=SPEED / FPS) for i in range(count)]


def _change(seconds: float, at: Callable[[float], Tuple[float, float]], standing: float, ahead: float) -> List[Frame]:
    """Between rest and walk, with stiff hair; both ends are included.

    Args:
        at: Share p of both steps, and how much of the walk there is, after a share of the time.
        standing: The p at which the foot came down on which she stands meanwhile; it must not slip.
        ahead: Units she has moved ahead when she gets to the first frame.
    """
    count = round(seconds * FPS)
    frames, before = [], 0.0
    for i in range(count + 1):
        p, much = at(i / count)
        foot = STRIDE * (1 - 2 * (p - standing) / ON_GROUND) * much
        state = {name: tuple(much * v for v in value) for name, value in _state(p).items()}
        frames.append(frame(state, ahead=before - foot if i else ahead))
        before = foot
    return frames


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _state(p: float) -> State:
    """Her state after the share p of both steps; at 0 her left heel comes down."""
    wave = lambda late=0.0: 2 * pi * (p - late)
    ahead = cos(wave())  # 1 when the left leg is in front
    over = sin(wave(0.04))  # 1 when she stands on the left leg
    dip = (1 + cos(2 * wave(0.055))) / 2  # 1 when both feet are on the ground
    state: Dict[str, Turn] = {
        "move": (0.038 * over, 0.0, -0.008 - 0.044 * dip),
        "hips": (5 + 1.5 * dip, -2.5 * over, -7 * ahead),
        "spine": (2.0, 3.0 * over, 4 * ahead),
        "chest": (-1.0, 2.5 * over, 10 * cos(wave(0.03))),
        "neck": (-2.0, -1.0 * over, -3 * cos(wave(0.03))),
        "head": (-4 + 3.0 * cos(2 * wave(0.12)), 2.5 * sin(wave(0.12)), -4 * cos(wave(0.05))),
    }
    for side, sign, phase in (("left", 1, p % 1), ("right", -1, (p + 0.5) % 1)):
        step, sole = _foot(phase)
        state[side + "Step"], state[side + "Sole"] = step, sole
        back = sign * cos(wave(0.02))  # each arm swings against the leg on its side
        late = sign * cos(wave(0.09))
        state[side + "Shoulder"] = (0.0, -sign * 2 * dip, 3 * back)
        state[side + "UpperArm"] = (26 * back - 2, -sign * (5 + 3 * dip), 0.0)
        state[side + "LowerArm"] = (-24 + 14 * late, 0.0, 0.0)
        state[side + "Hand"] = (8 * sign * cos(wave(0.15)), 0.0, 0.0)
    return state


def _foot(p: float) -> Tuple[Turn, Turn]:
    """Step and sole of a foot after the share p of both steps since its heel came down."""
    if p < ON_GROUND:
        u = p / ON_GROUND
        pitch = _through(((0, STRIKE), (0.16, 0), (0.55, 0), (1, PUSH)), u)
        return on_ground(STRIDE * (1 - 2 * u), pitch), (pitch, 0.0, -max(0.0, pitch))
    u = (p - ON_GROUND) / (1 - ON_GROUND)
    pitch = _through(((0, PUSH), (0.18, 40), (0.72, -10), (1, STRIKE)), u)
    first, last = on_ground(-STRIDE, PUSH), on_ground(STRIDE, STRIKE)
    glide = SPEED * SECONDS * (1 - ON_GROUND)  # the ground still carries the foot along as it leaves and as it lands
    y = _hermite(first[1], last[1], glide, glide, u)
    z = _through(((0, first[2]), (0.16, first[2] + 0.050), (0.30, first[2] + 0.052), (0.66, 0.075), (1, last[2])), u)
    return (0.0, y, z), (pitch, 0.0, -PUSH * (1 - _ease(u / 0.6)))


def _through(keys: Tuple[Tuple[float, float], ...], at: float) -> float:
    """Value of the smooth curve through (time, value) keys."""
    return float(curve([t for t, _ in keys], [(v,) for _, v in keys], np.array([at]))[0, 0])


def _hermite(a: float, b: float, da: float, db: float, u: float) -> float:
    """From a to b with the given slopes at both ends."""
    return a * (1 + 2 * u) * (1 - u) ** 2 + da * u * (1 - u) ** 2 + b * u * u * (3 - 2 * u) + db * u * u * (u - 1)
