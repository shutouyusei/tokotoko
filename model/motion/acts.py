"""What she does besides walking.

Every act starts and ends standing at rest, or seated as in SEAT, so that any other can follow. Only her hair carries over.
"""

from functools import cache
from math import cos, pi, sin
from typing import Callable, Dict, Optional, Sequence, Tuple

from motion.clip import Clip, Key, State, play
from motion.legs import on_ground
from motion.sway import with_sway
from rig.pose import Turn

LATE = {  # the ends of her limbs and her head trail behind her body
    "head": 0.05,
    "neck": 0.03,
    **{side + bone: t for side in ("left", "right") for bone, t in (("LowerArm", 0.04), ("Hand", 0.08))},
}
SEAT: State = {
    "move": (0.0, 0.40, -0.35),
    "hips": (-6, 0, 0),
    "spine": (6, 0, 0),
    "chest": (4, 0, 0),
    "head": (2, 6, 0),
    "leftUpperArm": (-8, 4, 0),
    "rightUpperArm": (-8, -4, 0),
    "leftSole": (0, 6, 0),
    "rightSole": (0, 6, 0),
}


def _act(
    keys: Sequence[Key],
    seconds: float,
    before: Clip,
    after: Clip,
    blinks: Sequence[float] = (),
    smile: Tuple[float, float] = (0, 0),
) -> Clip:
    """Something she does once, between two loops."""
    frames = play(keys, seconds, late=LATE, blinks=blinks, smile=smile)
    return Clip(with_sway(frames, before=before.frames, after=after.frames[0]))


def _loop(seconds: float, count: int, state: Callable[[float], State], blinks: Sequence[float]) -> Clip:
    """Something that goes on and on; state tells how she is at any time."""
    keys = [(seconds * i / count, state(seconds * i / count)) for i in range(count)]
    return Clip(with_sway(play(keys, seconds, loop=True, blinks=blinks), loop=True), loop=True)


def _arms(turn: Turn, fore: Turn = (0, 0, 0)) -> Dict[str, Turn]:
    """Both arms alike: turns of the left upper and lower arm, mirrored for the right."""
    flip = lambda t: (t[0], -t[1], -t[2])
    return {
        "leftUpperArm": turn,
        "leftLowerArm": fore,
        "rightUpperArm": flip(turn),
        "rightLowerArm": flip(fore),
    }


def _soles(pitch: float, outward: float = 0.0) -> Dict[str, Turn]:
    """Both feet on their heels (pitch below 0) or their balls."""
    sole = (pitch, outward, -max(0.0, pitch))
    return {side + part: v for side in ("left", "right") for part, v in (("Step", on_ground(0, pitch)), ("Sole", sole))}


@cache
def idle() -> Clip:
    """She stands, breathes and shifts her weight a little."""
    seconds = 4.0

    def state(t: float) -> State:
        s, breath = sin(2 * pi * t / seconds), (1 - cos(2 * pi * t / seconds)) / 2
        return {
            "move": (0.014 * s, 0.0, -0.010 * breath),
            "hips": (0.0, -1.2 * s, 0.0),
            "spine": (0.0, 1.6 * s, 0.0),
            "chest": (-2.4 * breath, 0.8 * s, 0.0),
            "head": (2.2 * breath, 2.4 * (sin(2 * pi * (t / seconds - 0.06)) + sin(2 * pi * 0.06)), 0.0),
            "leftShoulder": (0.0, -2.5 * breath, 0.0),
            "rightShoulder": (0.0, 2.5 * breath, 0.0),
            **_arms((1.5 * breath, -3.0 * breath, 0.0), (-3.0 * breath, 0.0, 0.0)),
        }

    return _loop(seconds, 16, state, blinks=(1.7,))


def sit_down() -> Clip:
    """She looks for her seat, bends her knees and plumps down."""
    keys = [
        (0.0, {}),
        (0.20, {"move": (0, -0.01, 0.017), "chest": (-3, 0, 0), "head": (6, 0, 14), **_arms((-6, -8, 0)), **_soles(9)}),
        (
            0.62,
            {
                "move": (0, 0.21, -0.13),
                "hips": (16, 0, 0),
                "spine": (10, 0, 0),
                "chest": (4, 0, 0),
                "head": (-12, 0, 6),
                **_arms((26, -8, 0), (-10, 0, 0)),
                **_soles(0, 3),
            },
        ),
        (
            0.94,
            {
                "move": (0, 0.41, -0.372),
                "hips": (2, 0, 0),
                "spine": (11, 0, 0),
                "chest": (7, 0, 0),
                "head": (6, 0, 0),
                **_arms((-14, -6, 0), (-8, 0, 0)),
                **_soles(0, 6),
            },
        ),
        (
            1.18,
            {
                **SEAT,
                "move": (0, 0.40, -0.340),
                "hips": (-12, 0, 0),
                "chest": (0, 0, 0),
                "head": (-3, 3, 0),
                **_arms((-2, -3, 0)),
                **_soles(-16, 6),
            },
        ),
        (1.50, SEAT),
    ]
    return _act(keys, 1.8, idle(), seated(), blinks=(0.84,))


@cache
def seated() -> Clip:
    """She sits, swings her feet forward by turns and sways her head as if to a tune."""
    seconds = 4.0

    def state(t: float) -> State:
        s, breath = sin(2 * pi * t / seconds), (1 - cos(2 * pi * t / seconds)) / 2
        lively = sin(pi * t / seconds) ** 0.8
        kick = {side: 24 * lively * (1 - sign * cos(2 * pi * t)) / 2 for side, sign in (("left", 1), ("right", -1))}
        return {
            **SEAT,
            "spine": (6, 1.5 * s, 0),
            "chest": (4 - 2 * breath, 2.0 * s, 0),
            "head": (2 + breath, 6 * cos(2 * pi * t / seconds * 2), 0),
            "leftShoulder": (0, -2 * breath, 0),
            "rightShoulder": (0, 2 * breath, 0),
            **{side + "Step": _kick(angle) for side, angle in kick.items()},
            **{side + "Sole": (-0.55 * angle, 6, 0) for side, angle in kick.items()},
        }

    return _loop(seconds, 32, state, blinks=(1.1, 3.1))


def _kick(angle: float) -> Turn:
    """Step of a foot that swings forward from the knee."""
    a, shin = angle * pi / 180, 0.287
    return (0.0, -shin * sin(a), shin * (1 - cos(a)) + 0.03 * min(1.0, angle / 6))


def stand_up() -> Clip:
    """She leans forward, pushes herself up and stretches."""
    keys = [
        (0.0, SEAT),
        (
            0.30,
            {
                **SEAT,
                "move": (0, 0.37, -0.36),
                "hips": (16, 0, 0),
                "spine": (14, 0, 0),
                "chest": (6, 0, 0),
                "head": (-10, 0, 0),
                **_arms((18, -4, 0), (-14, 0, 0)),
            },
        ),
        (
            0.58,
            {
                "move": (0, 0.13, -0.11),
                "hips": (14, 0, 0),
                "spine": (8, 0, 0),
                "head": (-10, 0, 0),
                **_arms((10, -10, 0), (-16, 0, 0)),
                **_soles(0, 3),
            },
        ),
        (
            0.86,
            {
                "move": (0, -0.012, 0.022),
                "spine": (-3, 0, 0),
                "chest": (-5, 0, 0),
                "head": (-3, 0, 0),
                **_arms((-6, -14, 0), (-8, 0, 0)),
                **_soles(11),
            },
        ),
        (1.14, {"move": (0, 0, -0.018), "chest": (2, 0, 0), "head": (3, 0, 0), **_soles(0)}),
        (1.34, {}),
    ]
    return _act(keys, 1.8, seated(), idle(), blinks=(0.92,))


def peek() -> Clip:
    """She leans toward the viewer, looks from one side, then from the other, and smiles."""

    def lean(tilt: float, head: Optional[Turn] = None) -> State:
        return {
            "move": (-0.006 * tilt, 0.10, -0.012),
            "hips": (13, 0, 0),
            "spine": (13, tilt * 0.5, 0),
            "chest": (8, tilt * 0.5, 0),
            "neck": (-8, tilt * 0.5, 0),
            "head": head or (-18, tilt * 1.3, tilt * 0.4),
            **_arms((34, -4, 0), (-24, 0, 0)),
            **_soles(0),
        }

    keys = [
        (0.0, {}),
        (
            0.24,
            {"move": (0, 0.02, -0.055), "hips": (4, 0, 0), "chest": (4, 0, 0), "head": (6, 0, 0), **_arms((6, -4, 0))},
        ),
        (0.66, lean(-7, head=(-23, -11, 0))),
        (0.90, lean(-7)),
        (1.60, lean(-8)),
        (2.05, lean(8)),
        (2.30, lean(8, head=(-13, 11, 3))),
        (2.55, lean(8)),
        (3.00, lean(7)),
        (
            3.45,
            {"move": (0, -0.006, 0.012), "chest": (-4, 0, 0), "head": (-2, 0, 0), **_arms((-6, -8, 0)), **_soles(7)},
        ),
        (3.75, {}),
    ]
    return _act(keys, 4.0, idle(), idle(), blinks=(1.22, 1.78), smile=(2.2, 3.0))


def wave() -> Clip:
    """She raises her right hand and waves."""

    def up(swing: float, bounce: float = 0.0) -> State:
        return {
            "move": (0.026, -0.004 * bounce, 0.0026 * bounce - 0.010),
            "hips": (0, -2, 0),
            "spine": (0, 4, 0),
            "chest": (-2, 2, 4),
            "head": (0, 6 + swing * 0.08, -2),
            "rightShoulder": (0, 14, 0),
            "rightUpperArm": (-30, 64, -20),
            "rightLowerArm": (-62, 16 + swing, 0),
            "rightHand": (0, swing * 0.8, 0),
            "leftUpperArm": (4, -5, 0),
            "leftLowerArm": (-10, 0, 0),
            **_soles(bounce),
        }

    keys = [
        (0.0, {}),
        (
            0.20,
            {
                "move": (0.01, 0, -0.035),
                "spine": (3, 0, 0),
                "head": (4, -2, 0),
                "rightUpperArm": (6, -4, 0),
                **_soles(0),
            },
        ),
        (0.56, up(16, 9)),
        (0.80, up(-18)),
        (1.04, up(16, 6)),
        (1.28, up(-18)),
        (1.52, up(16, 6)),
        (1.76, up(-18)),
        (2.00, up(14)),
        (2.46, {"move": (0, 0, -0.012), "head": (2, -1, 0), "rightUpperArm": (5, -3, 0), **_soles(0)}),
        (2.72, {}),
    ]
    return _act(keys, 3.0, idle(), idle(), blinks=(0.36,), smile=(0.7, 2.1))
