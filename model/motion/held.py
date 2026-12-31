"""What she does in someone's hand: she kicks and flails in the air, and lands on her feet when she is let go."""

from functools import cache
from math import cos, pi, sin

from motion.acts import _act, _arms, _loop, _soles, idle
from motion.clip import Clip, State

LEAN = 12  # degrees her body hangs forward


@cache
def dangle() -> Clip:
    """She hangs in the air and kicks, her arms going up and down by turns. The app lifts her off the ground."""
    seconds = 0.8

    def state(t: float) -> State:
        beat = 2 * pi * t / seconds
        s, c = sin(beat), cos(beat)
        arms = {}
        for side, sign in (("left", 1), ("right", -1)):
            up = sin(beat * 2 + sign * pi / 2)  # twice as fast as her legs
            arms[side + "UpperArm"] = (-22 + 12 * up, -sign * (58 + 44 * up), 0)
            arms[side + "LowerArm"] = (-30, -sign * (16 - 26 * up), 0)
            arms[side + "Hand"] = (0, sign * 24 * up, 0)
        legs = {}
        for side, sign in (("left", 1), ("right", -1)):
            kick = sign * s
            legs[side + "Step"] = (sign * (0.10 + 0.05 * kick), -0.10 - 0.28 * kick, 0.26 + 0.17 * sign * c)
            legs[side + "Sole"] = (22 - 32 * kick, 14, 0)
        return {
            "move": (0.0, 0.0, 0.02 * sin(beat * 2)),
            "hips": (LEAN, 7 * s, 9 * s),
            "spine": (0, -4 * s, -5 * s),
            "chest": (-4, -3 * s, -5 * s),
            "head": (-8 + 3 * sin(beat * 2), 9 * c, 0),
            **arms,
            **legs,
        }

    return _loop(seconds, 24, state, blinks=())


def land() -> Clip:
    """Her feet touch the ground, her knees give way, and she stands up again."""
    keys = [
        (
            0.0,
            {
                "move": (0, 0, 0.0),
                "hips": (5, 0, 0),
                "head": (4, 0, 0),
                **_arms((-14, -58, 0), (-20, -10, 0)),
                **_soles(10),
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
                **_arms((22, -34, 0), (-14, 0, 0)),
                **_soles(0),
            },
        ),
        (
            0.28,
            {
                "move": (0, 0.12, -0.22),
                "hips": (15, 0, 0),
                "spine": (8, 0, 0),
                "head": (-9, 0, 0),
                **_arms((16, -28, 0)),
            },
        ),
        (
            0.60,
            {"move": (0, -0.008, 0.012), "chest": (-4, 0, 0), "head": (-2, 0, 0), **_arms((-5, -10, 0)), **_soles(7)},
        ),
        (0.86, {}),
    ]
    return _act(keys, 1.0, dangle(), idle(), blinks=(0.12,))
