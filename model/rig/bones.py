"""Her skeleton. The names are those of VRM 1.0, except the helpers for the hair (ahoge, hair, leftHair, rightHair) and leftCoat, rightCoat.

VRM bones rest with the arms stretched out sideways; hers hang down, so motions from elsewhere must be converted first.
"""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import bpy
from mathutils import Matrix, Vector

Pt = Tuple[float, float, float]


@dataclass(frozen=True)
class Bone:
    """A bone turns about its head; its tail only gives it a length to look at."""

    parent: Optional[str]
    head: Pt
    tail: Pt


MIDDLE = {
    "hips": Bone(None, (0, -0.02, -1.235), (0, -0.02, -1.08)),
    "spine": Bone("hips", (0, -0.02, -1.08), (0, -0.01, -0.86)),
    "chest": Bone("spine", (0, -0.01, -0.86), (0, 0.01, -0.58)),
    "neck": Bone("chest", (0, 0.01, -0.58), (0, 0.015, -0.43)),
    "head": Bone("neck", (0, 0.015, -0.43), (0, 0.015, 0.49)),
    "ahoge": Bone("head", (0.004, -0.205, 0.492), (-0.046, -0.205, 0.667)),
    "hair": Bone("head", (0, 0.30, 0.02), (0, 0.44, -0.43)),
}
LEFT = {
    "Shoulder": Bone("chest", (0.05, 0.04, -0.60), (0.225, 0.08, -0.625)),
    "UpperArm": Bone("Shoulder", (0.225, 0.08, -0.625), (0.36, 0.092, -0.89)),
    "LowerArm": Bone("UpperArm", (0.36, 0.092, -0.89), (0.50, 0.10, -1.155)),
    "Hand": Bone("LowerArm", (0.50, 0.10, -1.155), (0.60, 0.11, -1.245)),
    "UpperLeg": Bone("hips", (0.155, -0.02, -1.235), (0.174, -0.01, -1.635)),
    "LowerLeg": Bone("UpperLeg", (0.174, -0.01, -1.635), (0.194, 0.018, -1.92)),
    "Foot": Bone("LowerLeg", (0.194, 0.018, -1.92), (0.166, -0.13, -2.06)),
    "Toes": Bone("Foot", (0.166, -0.13, -2.06), (0.148, -0.245, -2.08)),
    "Hair": Bone("head", (0.42, 0.06, 0.02), (0.52, 0.08, -0.40)),
    # lifts the front of the hoodie when the leg comes up
    "Coat": Bone("hips", (0.155, -0.02, -1.235), (0.27, -0.28, -1.32)),
}


def _beside(name: str, bone: Bone, side: str) -> Tuple[str, Bone]:
    """The bone on her left or right."""
    flip = lambda p: p if side == "left" else (-p[0], p[1], p[2])
    parent = side + bone.parent if bone.parent in LEFT else bone.parent
    return side + name, Bone(parent, flip(bone.head), flip(bone.tail))


BONES: Dict[str, Bone] = {**MIDDLE, **dict(_beside(n, b, side) for side in ("left", "right") for n, b in LEFT.items())}


def skeleton() -> bpy.types.Object:
    """The bones as an armature, and every object that has weights tied to it."""
    data = bpy.data.armatures.new("bones")
    rig = bpy.data.objects.new("bones", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, bone in BONES.items():
        b = data.edit_bones.new(name)
        b.head, b.tail = bone.head, bone.tail
        b.parent = data.edit_bones[bone.parent] if bone.parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in rig.pose.bones:
        p.rotation_mode = "QUATERNION"
    turn = _turn_normals(rig)
    for o in bpy.data.objects:
        if o.type == "MESH" and any(g.name in BONES for g in o.vertex_groups):
            _tie(o, rig, turn)
    return rig


def _tie(o: bpy.types.Object, rig: bpy.types.Object, turn: bpy.types.NodeTree) -> None:
    """Bones move the object first, then its normals turn, and its outline comes last."""
    o.parent = rig
    o.modifiers.new("bones", "ARMATURE").object = rig
    o.modifiers.new("light", "NODES").node_group = turn
    for i, name in enumerate(("bones", "light")):
        o.modifiers.move(o.modifiers.find(name), i)


def _turn_normals(rig: bpy.types.Object) -> bpy.types.NodeTree:
    """Turns the normals for the shading ('sn') with the bones: the sum over the bones of weight times turned normal."""
    tree = bpy.data.node_groups.new("turn_normals", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    new, link = tree.nodes.new, tree.links.new

    def attribute(name: str, kind: str) -> bpy.types.NodeSocket:
        node = new("GeometryNodeInputNamedAttribute")
        node.data_type = kind
        node.inputs["Name"].default_value = name
        return node.outputs["Attribute"]

    rest, total = attribute("sn", "FLOAT_VECTOR"), None
    for name in BONES:
        bone, back, moved = (
            new("GeometryNodeBoneInfo"),
            new("FunctionNodeInvertMatrix"),
            new("FunctionNodeMatrixMultiply"),
        )
        aimed, part = new("FunctionNodeTransformDirection"), new("ShaderNodeVectorMath")
        bone.inputs["Armature"].default_value, bone.inputs["Bone Name"].default_value = rig, name
        link(bone.outputs["Rest Pose"], back.inputs[0])
        link(bone.outputs["Pose"], moved.inputs[0])
        link(back.outputs[0], moved.inputs[1])
        link(rest, aimed.inputs["Direction"])
        link(moved.outputs[0], aimed.inputs["Transform"])
        part.operation = "MULTIPLY_ADD"
        link(aimed.outputs["Direction"], part.inputs[0])
        link(attribute(name, "FLOAT"), part.inputs[1])
        if total:
            link(total, part.inputs[2])
        total = part.outputs[0]
    store = new("GeometryNodeStoreNamedAttribute")
    store.data_type, store.domain = "FLOAT_VECTOR", "POINT"
    store.inputs["Name"].default_value = "sn"
    link(new("NodeGroupInput").outputs[0], store.inputs["Geometry"])
    link(total, store.inputs["Value"])
    link(store.outputs[0], new("NodeGroupOutput").inputs[0])
    return tree


def turned(rig: bpy.types.Object, name: str) -> Matrix:
    """How far a bone has moved and turned from its place at rest."""
    p = rig.pose.bones[name]
    return p.matrix @ p.bone.matrix_local.inverted()


def forward(rig: bpy.types.Object, name: str) -> Vector:
    """Where the front of a bone looks."""
    return turned(rig, name).to_3x3() @ Vector((0, -1, 0))
