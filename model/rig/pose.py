"""Bends her. Angles are in degrees about the axes of the scene, as if all bones above stood straight.

x points to her left, y to her back, z up. A positive turn about x leans what stands forward and swings what hangs back;
about y it tips what stands to her left and swings what hangs to her right; about z it turns the front to her left.
"""

from math import radians
from typing import Dict, Tuple

import bpy
from mathutils import Euler, Quaternion, Vector

Turn = Tuple[float, float, float]
Move = Tuple[float, float, float]
Pose = Dict[str, Turn]
COAT_FOLLOWS = 0.42  # share of the turn of a leg that lifts the front of the hoodie
COAT_GIVES = Vector((0.045, -0.10, 0.05))  # how far it makes way for her left leg when that points straight ahead


def strike(rig: bpy.types.Object, pose: Pose, hips: Move = (0, 0, 0)) -> None:
    """Put her into a pose with her hips moved; bones that are not named stand as at rest, the hoodie follows by itself."""
    wrong = [name for name in pose if name not in rig.pose.bones or name.endswith("Coat")]
    if wrong:
        raise ValueError(f"a pose cannot turn {', '.join(wrong)}")
    turns = {name: Euler([radians(a) for a in turn]).to_quaternion() for name, turn in pose.items()}
    moves = {"hips": Vector(hips)}
    for side, out in (("left", 1), ("right", -1)):
        leg = turns.get(side + "UpperLeg", Quaternion())
        turns[side + "Coat"] = Quaternion().slerp(leg, COAT_FOLLOWS)
        ahead = max(0, -(leg @ Vector((0, 0, -1))).y)
        moves[side + "Coat"] = Vector((out * COAT_GIVES.x, COAT_GIVES.y, COAT_GIVES.z)) * ahead
    for p in rig.pose.bones:
        rest = p.bone.matrix_local.to_quaternion()
        p.rotation_quaternion = rest.inverted() @ turns.get(p.name, Quaternion()) @ rest
        p.location = rest.inverted() @ moves.get(p.name, Vector())
    bpy.context.view_layer.update()


def stand(rig: bpy.types.Object, pose: Pose) -> None:
    """Put her into a pose with the lower foot where her feet are at rest."""
    strike(rig, {})
    floor = _lowest("shoes")
    strike(rig, pose)
    strike(rig, pose, (0, 0, floor - _lowest("shoes")))


def _lowest(name: str) -> float:
    """Height of the lowest point of an object as it stands now, with its outline."""
    o = bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    return min((o.matrix_world @ v.co).z for v in o.data.vertices)
