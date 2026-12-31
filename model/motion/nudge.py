"""How she calls for a rest right in front of the screen, besides peeking. All of it happens around her face: her legs are out of view."""

from dataclasses import replace
from math import cos, pi, radians, sin
from typing import Callable, Optional, Sequence, Tuple

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from motion.acts import _act, _arms, _soles, idle
from motion.clip import FPS, Clip, Frame, Mark, State, curve
from motion.legs import quaternion, turn_of
from motion.sway import places
from rig.bones import BONES

FIST = Vector((-0.74, 0, -0.67)), Vector((-0.67, 0, 0.74))  # where her right hand and its back point at rest
FOREARM = (Vector(BONES["rightLowerArm"].tail) - Vector(BONES["rightLowerArm"].head)).normalized()
TWIST = 68.0  # degrees her forearm turns round to bring the back of her hand forward; her wrist does the rest
Show = Callable[[float], Optional[Mark]]  # the mark at a time, or None while it is not there


def _marked(frames: Sequence[Frame], shows: Sequence[Show]) -> Tuple[Frame, ...]:
    """The same frames with the marks that are to be seen in each."""
    return tuple(
        replace(f, marks=tuple(mark for mark in (show(i / FPS) for show in shows) if mark))
        for i, f in enumerate(frames)
    )


def _burst(start: float, seconds: float, mark: Mark) -> Show:
    """A mark that jumps out in its place and is gone."""

    def show(t: float) -> Optional[Mark]:
        q = (t - start) / seconds
        return replace(mark, size=mark.size * (0.7 + 0.3 * min(1.0, 2 * q))) if 0 <= q < 1 else None

    return show


def _rise(start: float, seconds: float, mark: Mark, drift: float, out: float = 0.0) -> Show:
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


def _to_glass(frame: Frame, tap: float, share: float) -> Frame:
    """The same frame with the back of her right fist to the viewer.

    Args:
        tap: 0 with her fist upright, 1 when its back hits the glass.
        share: How far she has turned her hand round, from 0 to 1.
    """
    tilt = radians(-4 + 48 * tap)  # of the fist towards the viewer
    up, back = Vector((0.10, -sin(tilt), cos(tilt))).normalized(), Vector((0, -cos(tilt), -sin(tilt)))
    axes = lambda u, b: Matrix((u, b, u.cross(b))).transposed()
    wanted = (axes(up, back) @ axes(*FIST).transposed()).to_quaternion()
    lower = quaternion(frame.pose["rightLowerArm"]) @ Quaternion(FOREARM, radians(TWIST * share))
    fore = places({**frame.pose, "rightLowerArm": turn_of(lower)}, frame.hips)["rightLowerArm"][0]
    hand = quaternion(frame.pose["rightHand"]).slerp(fore.inverted() @ wanted, share)
    return replace(frame, pose={**frame.pose, "rightLowerArm": turn_of(lower), "rightHand": turn_of(hand)})


def knock() -> Clip:
    """She knocks on the glass twice, tilts her head to listen, and knocks again; notes rise from her fist."""

    def ready(tap: float, tilt: float = 0.0) -> State:
        """Her right fist beside her face; tap is how far it has come forward."""
        return {
            "move": (0.0, 0.06 - 0.04 * tap, -0.012 - 0.018 * tap),
            "hips": (8 + 2 * tap, 0, 0),
            "spine": (9, -2, 2 + 3 * tap),
            "chest": (5, -2, 2 + 4 * tap),
            "neck": (-6, tilt * 0.4, 0),
            "head": (-10 + 3 * tap, 3 + tilt, -2),
            "rightShoulder": (0, 10, 0),
            "rightUpperArm": (-64, 18 + 8 * tap, -20),
            "rightLowerArm": (-100 + 14 * tap, 15 - 15 * tap, 0),
            "rightHand": (0, 0, 0),  # see _to_glass()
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
    clip = _act(keys, 3.4, idle(), idle(), blinks=(0.30, 1.50), smile=(2.45, 3.1))
    hits = (0.67, 0.92, 2.10, 2.35)
    marks = [_burst(t, 0.20, Mark("hit", -0.46, 0.26, 0.56, 38)) for t in hits]
    marks += [  # the second of two takes a way farther out
        _rise(
            t, 1.05, Mark(*(("note", -0.70), ("pair", -0.84))[i % 2], 0.42, 0.30), drift=0.03, out=(0.04, -0.12)[i % 2]
        )
        for i, t in enumerate(hits)
    ]
    taps = [(0.55, 0, 1), *((t + d, tap, 1) for t in hits for d, tap in ((-0.12, 0), (0, 1), (0.13, 0)))]
    turns = [(0.0, 0, 0), (0.25, 0, 0), *taps, (2.55, 0, 1), (2.85, 0, 0), (3.4, 0, 0)]
    way = curve([t for t, *_ in turns], [(tap, share, 0) for _, tap, share in turns], np.arange(len(clip.frames)) / FPS)
    frames = [replace(_to_glass(f, *way[i][:2]), fists=10 <= i < 82) for i, f in enumerate(clip.frames)]
    return replace(clip, frames=_marked(frames, marks))


def beckon() -> Clip:
    """She throws both arms up and waves them, laughing and bouncing on her toes; notes rise from her hands."""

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
    clip = _act(keys, 3.2, idle(), idle(), blinks=(0.30,), smile=(0.85, 2.3))
    marks = [
        _burst(0.60 + 0.44 * i, 0.30, Mark("swish", side * 0.90, 0.42, 0.34, side * 12, side < 0))
        for i in range(4)
        for side in (-1, 1)
    ]
    marks += [
        _rise(0.75 + 0.40 * i, 1.0, Mark(("pair", "note")[i % 2], side * 0.72, 0.62, 0.28), drift=side * 0.08)
        for i, side in enumerate((1, -1, 1, -1))
    ]
    frames = [replace(f, eyes="laugh") if f.eyes == "smile" else f for f in clip.frames]
    return replace(clip, frames=_marked(frames, marks))
