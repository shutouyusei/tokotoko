"""How she calls for a rest right in front of the screen, besides peeking. All of it happens around her face: her legs are out of view."""

from motion.acts import _act, _arms, _soles, idle
from motion.clip import Clip, State


def knock() -> Clip:
    """She pats the glass twice with her open hand, tilts her head to listen, and pats again."""

    def ready(tap: float, tilt: float = 0.0) -> State:
        """Her right hand beside her face; tap is how far it has come forward."""
        return {
            "move": (0.0, 0.06 - 0.04 * tap, -0.012 - 0.018 * tap),
            "hips": (8 + 2 * tap, 0, 0),
            "spine": (9, -2, 2 + 3 * tap),
            "chest": (5, -2, 2 + 4 * tap),
            "neck": (-6, tilt * 0.4, 0),
            "head": (-10 + 3 * tap, 3 + tilt, -2),
            "rightShoulder": (0, 10, 0),
            "rightUpperArm": (-58 - 16 * tap, 24, 0),
            "rightLowerArm": (-92 + 34 * tap, 4, 0),
            "rightHand": (-16 + 34 * tap, 0, 0),
            "leftUpperArm": (14, -6, 0),
            "leftLowerArm": (-16, 0, 0),
            **_soles(0),
        }

    keys = [
        (0.0, {}),
        (0.20, {"move": (0, 0.01, -0.045), "hips": (3, 0, 0), "head": (5, 0, 0), **_arms((5, -4, 0)), **_soles(0)}),
        (0.55, ready(0)),
        (0.67, ready(1)),
        (0.80, ready(0.1)),
        (0.92, ready(1)),
        (1.08, ready(0)),
        (1.35, ready(0, tilt=13)),
        (1.75, ready(0, tilt=13)),
        (1.98, ready(0)),
        (2.10, ready(1)),
        (2.23, ready(0.1)),
        (2.35, ready(1)),
        (2.52, ready(0)),
        (2.90, {"move": (0, 0, -0.012), "head": (2, 0, 0), "rightUpperArm": (6, -3, 0), **_soles(0)}),
        (3.12, {}),
    ]
    return _act(keys, 3.4, idle(), idle(), blinks=(0.30, 1.50), smile=(2.45, 3.1))


def beckon() -> Clip:
    """She throws both arms up and waves them, bouncing on her toes."""

    def up(swing: float, bounce: float = 0.0) -> State:
        """Both hands up beside her head, swinging to the same side."""
        return {
            "move": (0.012 * swing / 16, 0.0, 0.0026 * bounce - 0.010),
            "hips": (2, -0.12 * swing, 0),
            "spine": (2, 0.10 * swing, 0),
            "chest": (0, 0.14 * swing, 0),
            "head": (-4, 0.30 * swing, 0),
            "leftShoulder": (0, -12, 0),
            "rightShoulder": (0, 12, 0),
            "leftUpperArm": (-30, -62 + 0.4 * swing, 20),
            "rightUpperArm": (-30, 62 + 0.4 * swing, -20),
            "leftLowerArm": (-62, -16 + swing, 0),
            "rightLowerArm": (-62, 16 + swing, 0),
            "leftHand": (0, swing * 0.8, 0),
            "rightHand": (0, swing * 0.8, 0),
            **_soles(bounce),
        }

    keys = [
        (0.0, {}),
        (0.22, {"move": (0, 0.02, -0.055), "hips": (5, 0, 0), "head": (6, 0, 0), **_arms((14, -6, 0)), **_soles(0)}),
        (0.55, up(16, 13)),
        *((0.55 + 0.22 * i, up(16 if i % 2 == 0 else -18, 13 if i % 2 == 0 else 0)) for i in range(1, 9)),
        (2.72, {"move": (0, 0, -0.014), "head": (3, 0, 0), **_arms((5, -4, 0)), **_soles(0)}),
        (2.98, {}),
    ]
    return _act(keys, 3.2, idle(), idle(), blinks=(0.30,), smile=(0.85, 2.3))
