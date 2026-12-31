"""What she does in someone's hand: she hangs there and paddles her feet, and lands on them when she is let go."""

from dataclasses import replace
from functools import cache
from math import cos, degrees, pi, radians, sin
from typing import Dict

from mathutils import Quaternion, Vector

from motion.acts import idle
from motion.clip import Clip, Frame, State
from motion.legs import quaternion
from motion.parts import act, arms, loop, soles
from rig.bones import BONES
from rig.pose import Turn

SECONDS = 1.6  # after which she hangs as before
HELD = Vector((0, 0.01, 0.75))  # where she is held, from her hips: the rest of her swings below it
STRETCH = 0.98  # share of the length of her leg to which she stretches it at most


def _squeeze(frame: Frame) -> Frame:
    """The same frame with her eyes squeezed shut."""
    return replace(frame, eyes="tight")


def _swing(t: float, times: int, late: float = 0.0, phase: float = 0.0) -> float:
    """Goes from -1 to 1 and back so many times while she hangs; what is late trails behind by so many seconds."""
    return sin(2 * pi * times * (t - late) / SECONDS + phase)


def _foot(side: str, hips: Quaternion, move: Vector, thigh: float, knee: float) -> Dict[str, Turn]:
    """A foot that hangs from her hips, with its toes down.

    Args:
        hips: Turn of her hips, and move, how far they have moved: the leg goes with them.
        thigh: Degrees the thigh is lifted forward, and knee, how far the knee bends.
    """
    hip, low, ankle = (Vector(BONES[side + bone].head) for bone in ("UpperLeg", "LowerLeg", "Foot"))
    upper, lower = (low - hip).length, (ankle - low).length
    lift, shin = radians(thigh), radians(knee - thigh)
    leg = ankle - hip
    leg += Vector((0, lower * sin(shin) - upper * sin(lift), upper * (1 - cos(lift)) + lower * (1 - cos(shin))))
    leg *= min(1.0, STRETCH * (upper + lower) / leg.length)
    middle = Vector(BONES["hips"].head)
    step = middle + move + hips @ (hip + leg - middle) - ankle
    return {side + "Step": tuple(step), side + "Sole": (knee - thigh + 18 + degrees(hips.to_euler().x), 8, 0)}


@cache
def dangle() -> Clip:
    """She hangs like a kitten: she swings to and fro, her hands droop, her eyes are squeezed shut, and her
    feet paddle. The app lifts her up."""

    def state(t: float) -> State:
        hips = (6 + 3 * _swing(t, 2), 11 * _swing(t, 1), 5 * _swing(t, 1, 0.1))
        turn = quaternion(hips)
        move = HELD - turn @ HELD
        out: Dict[str, Turn] = {
            "move": tuple(move),
            "hips": hips,
            "spine": (4, -5 * _swing(t, 1, 0.08), 0),
            "chest": (3, -3 * _swing(t, 1, 0.04), 0),
            "head": (-2 + 2 * _swing(t, 2), 5 * _swing(t, 1, 0.25), 0),
            "leftShoulder": (0, -13, 0),
            "rightShoulder": (0, 13, 0),
        }
        for side, sign, phase in (("left", 1, 0.0), ("right", -1, pi)):
            out[side + "UpperArm"] = (-34 + 5 * _swing(t, 2, 0, phase), -sign * (40 + 9 * _swing(t, 2, 0, phase)), 0)
            out[side + "LowerArm"] = (-52, sign * (8 - 8 * _swing(t, 2, 0.08, phase)), 0)
            out[side + "Hand"] = (0, sign * (24 - 12 * _swing(t, 2, 0.16, phase)), 0)
            thigh, knee = 34 + 15 * _swing(t, 3, 0, phase), 58 + 20 * _swing(t, 3, 0.11, phase)
            out |= _foot(side, turn, move, thigh, knee)
        return out

    clip = loop(SECONDS, 48, state, blinks=())
    return replace(clip, frames=tuple(map(_squeeze, clip.frames)))


def land() -> Clip:
    """Her feet touch the ground, her knees give way, and she opens her eyes and stands up again."""
    keys = [
        (
            0.0,
            {
                "move": (0, 0, 0.0),
                "hips": (5, 0, 0),
                "head": (4, 0, 0),
                "leftShoulder": (0, -10, 0),
                "rightShoulder": (0, 10, 0),
                **arms((-32, -42, 0), (-48, 6, 0)),
                **soles(10),
            },
        ),
        (
            0.15,
            {
                "move": (0, 0.13, -0.25),
                "hips": (17, 0, 0),
                "spine": (9, 0, 0),
                "chest": (4, 0, 0),
                "head": (-8, 0, 0),
                **arms((22, -34, 0), (-14, 0, 0)),
                **soles(0),
            },
        ),
        (
            0.28,
            {
                "move": (0, 0.12, -0.22),
                "hips": (15, 0, 0),
                "spine": (8, 0, 0),
                "head": (-9, 0, 0),
                **arms((16, -28, 0)),
            },
        ),
        (
            0.60,
            {"move": (0, -0.008, 0.012), "chest": (-4, 0, 0), "head": (-2, 0, 0), **arms((-5, -10, 0)), **soles(7)},
        ),
        (0.86, {}),
    ]
    clip, blink = act(keys, 1.0, dangle(), idle(), blinks=(0.12,)), 5  # frames until her eyes are closed as usual
    return replace(clip, frames=(*map(_squeeze, clip.frames[:blink]), *clip.frames[blink:]))
