"""Bends her legs so that her feet stand where they should."""

from math import acos, atan2, degrees, hypot, radians
from typing import Mapping

from mathutils import Euler, Quaternion, Vector

from rig.bones import BONES
from rig.pose import Pose, Turn

NONE = (0.0, 0.0, 0.0)
SLACK = 0.002  # units by which a foot may miss its place
# a foot with its toes up turns about the end of the heel, one with its heel up about the joint of the toes
HEEL = Vector((0, 0.131, -2.126))
BALL = Vector((0, *BONES["leftToes"].head[1:]))
ANKLE = Vector((0, *BONES["leftFoot"].head[1:]))


def quaternion(turn: Turn) -> Quaternion:
    """Turn in degrees as a quaternion."""
    return Euler([radians(a) for a in turn]).to_quaternion()


def turn_of(q: Quaternion) -> Turn:
    """Quaternion as a turn in degrees."""
    return tuple(degrees(a) for a in q.to_euler())


def on_ground(ahead: float, pitch: float) -> Turn:
    """Step of a foot that touches the ground, moved ahead and tipped onto its heel (pitch below 0) or its ball."""
    pivot = HEEL if pitch < 0 else BALL
    step = pivot + Quaternion((1, 0, 0), radians(pitch)) @ (ANKLE - pivot) - ANKLE
    return (0.0, step.y - ahead, step.z)


def legs(state: Mapping[str, Turn]) -> Pose:
    """Turns of the leg bones.

    Args:
        state: Uses the names hips, move, leftStep, rightStep, leftSole and rightSole. The three values of a sole are its pitch
            (above 0 the heel comes up), how far it points outward, and the bend of the toes (below 0 they bend up).
    """
    hips, at = quaternion(state.get("hips", NONE)), Vector(BONES["hips"].head)
    moved = at + Vector(state.get("move", NONE))
    out: Pose = {}
    for side, sign in (("left", 1), ("right", -1)):
        hip, knee, ankle = (Vector(BONES[side + bone].head) for bone in ("UpperLeg", "LowerLeg", "Foot"))
        pitch, outward, toes = state.get(side + "Sole", NONE)
        aim = Quaternion((0, 0, 1), radians(sign * outward))
        reach = ankle + Vector(state.get(side + "Step", NONE)) - (moved + hips @ (hip - at))
        bend = _bend(knee - hip, ankle - knee, reach.length, side)
        shin = Quaternion((1, 0, 0), bend)
        straight = aim @ (knee - hip + shin @ (ankle - knee))
        thigh = straight.rotation_difference(reach) @ aim
        foot = aim @ Quaternion((1, 0, 0), radians(pitch))
        out[side + "UpperLeg"] = turn_of(hips.inverted() @ thigh)
        out[side + "LowerLeg"] = (degrees(bend), 0.0, 0.0)
        out[side + "Foot"] = turn_of((thigh @ shin).inverted() @ foot)
        out[side + "Toes"] = (toes, 0.0, 0.0)
    return out


def _bend(thigh: Vector, shin: Vector, reach: float, side: str) -> float:
    """How far the knee bends, in radians, so that hip and ankle are this far apart."""
    # the product of both bones, as the knee bends by k, is size * cos(k - lead), apart from their share in x
    along, across = thigh.y * shin.y + thigh.z * shin.z, thigh.z * shin.y - thigh.y * shin.z
    size, lead = hypot(along, across), atan2(across, along)
    longest = (thigh + Quaternion((1, 0, 0), max(0, lead)) @ shin).length
    wanted = (min(reach, longest) ** 2 - thigh.length_squared - shin.length_squared) / 2 - thigh.x * shin.x
    if reach > longest + SLACK or wanted < -size:
        raise ValueError(f"her {side} foot cannot be {reach:.3f} away from her hip")
    return max(0.0, lead + acos(min(1, wanted / size)))
