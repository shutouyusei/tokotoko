"""Lets what hangs loose on her head trail behind: every lock is a weight on a spring."""

from dataclasses import dataclass, replace
from math import pi, radians
from typing import Dict, List, Optional, Sequence, Tuple

from mathutils import Quaternion, Vector

from motion.clip import FPS, Frame
from motion.legs import quaternion, turn_of
from rig.bones import BONES, Pt
from rig.pose import Move, Pose

STEPS = 8  # of the simulation in one frame
SETTLE = 12  # frames in which the locks pass over into the next motion
WIND = 0.035  # how far the air pushes a lock back, as a share of its length, at one unit in a second
Place = Tuple[Quaternion, Vector]


@dataclass(frozen=True)
class Spring:
    """How a lock hangs."""

    beat: float  # swings in a second
    damping: float  # 1 comes to rest without swinging
    give: float  # share of the swing that is seen; a stiff lock gives little
    hang: float  # share of the way to straight down when her head tilts
    most: float  # degrees it may leave its place
    inward: float = 90.0  # degrees it may come closer to her neck
    out: Pt = (0, 0, 0)  # where outward is


SPRINGS: Dict[str, Spring] = {
    "ahoge": Spring(2.0, 0.24, 0.35, 0.0, 24),
    "hair": Spring(1.9, 0.30, 0.7, 0.45, 16, 5, (0, 1, 0)),
    "leftHair": Spring(2.0, 0.28, 0.7, 0.45, 15, 4, (1, 0, 0)),
    "rightHair": Spring(2.0, 0.28, 0.7, 0.45, 15, 4, (-1, 0, 0)),
}


def places(pose: Pose, hips: Move) -> Dict[str, Place]:
    """Turn and place of the head of every bone."""
    out: Dict[str, Place] = {}
    for name, bone in BONES.items():
        turn, head = quaternion(pose.get(name, (0, 0, 0))), Vector(bone.head)
        if bone.parent is None:
            out[name] = (turn, head + Vector(hips))
            continue
        above, at = out[bone.parent]
        out[name] = (above @ turn, at + above @ (head - Vector(BONES[bone.parent].head)))
    return out


def with_sway(
    frames: Sequence[Frame], loop: bool = False, before: Sequence[Frame] = (), after: Optional[Frame] = None
) -> Tuple[Frame, ...]:
    """The same frames with the loose locks turned.

    Args:
        before: What she did until then; a loop has gone on for a while.
        after: The frame to come, with its locks turned: these end up as they are there.
    """
    past = [*frames] * 3 if loop else [*before]
    held = [(places(f.pose, f.hips), f.ahead * FPS) for f in (*past, *frames)]
    poses, span = [dict(f.pose) for f in frames], min(SETTLE, len(frames) - 1)
    for name, spring in SPRINGS.items():
        turns = _swing(name, spring, [(p["head"][0], p[name][1], wind) for p, wind in held])[len(past) :]
        for i, (pose, turn) in enumerate(zip(poses, turns)):
            share = max(0.0, 1 - (len(frames) - 1 - i) / span) if after else 0.0
            if share:
                turn = turn.slerp(quaternion(after.pose[name]), share * share * (3 - 2 * share))
            pose[name] = turn_of(turn)
    return tuple(replace(f, pose=pose) for f, pose in zip(frames, poses))


def _swing(name: str, spring: Spring, held: Sequence[Tuple[Quaternion, Vector, float]]) -> List[Quaternion]:
    """Turn of one lock in every frame; held are the turn of her head, the place of the lock and the wind."""
    lock = Vector(BONES[name].tail) - Vector(BONES[name].head)
    goals = [at + _hanging(turn, lock, spring) + Vector((0, WIND * wind * lock.length, 0)) for turn, at, wind in held]
    tip, speed, dt = goals[0].copy(), Vector(), 1 / FPS / STEPS
    stiff, drag = (2 * pi * spring.beat) ** 2, 4 * pi * spring.beat * spring.damping
    out = []
    for i, (turn, at, _) in enumerate(held):
        for s in range(1, STEPS + 1):
            goal = goals[max(0, i - 1)].lerp(goals[i], s / STEPS)
            speed += ((goal - tip) * stiff - speed * drag) * dt
            tip += speed * dt
        found = _limit((turn @ lock).rotation_difference(goals[i].lerp(tip, spring.give) - at), turn, lock, spring)
        out.append(turn.inverted() @ found @ turn)
    return out


def _hanging(turn: Quaternion, lock: Vector, spring: Spring) -> Vector:
    """Where the lock comes to rest while her head is turned like this."""
    stiff = turn @ lock
    plumb = stiff.rotation_difference(Vector((0, 0, -1)))
    level = lock.rotation_difference(Vector((0, 0, -1)))  # at rest it does not hang straight down either
    share = min(1.0, max(0.0, plumb.angle - level.angle) / plumb.angle) if plumb.angle > 1e-6 else 0.0
    return Quaternion().slerp(plumb, spring.hang * share) @ stiff


def _limit(turn: Quaternion, head: Quaternion, lock: Vector, spring: Spring) -> Quaternion:
    """Keep a lock out of her neck and near its place."""
    axis, angle = turn.to_axis_angle()
    if angle < 1e-6:
        return turn
    inward = -(turn @ (head @ lock) - head @ lock).dot(head @ Vector(spring.out)) / lock.length
    most = radians(spring.most)
    if inward > 0:
        most = min(most, radians(spring.inward) * angle / max(inward, 1e-6))
    return Quaternion(axis, most * _soft(angle / most))


def _soft(x: float) -> float:
    """Follows x at first and never exceeds 1."""
    return x / (1 + x * x) ** 0.5
