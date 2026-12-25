"""Poses to look at how she bends. Those in SEATED hang from her hips, in all others she stands on the floor."""

from typing import Dict

from rig.pose import Pose

SEATED = ("sit",)
POSES: Dict[str, Pose] = {
    "step": {
        "hips": (4, 0, -5),
        "chest": (0, 0, 9),
        "head": (-3, 0, -4),
        "leftUpperLeg": (-30, 0, 0),
        "leftLowerLeg": (10, 0, 0),
        "leftFoot": (-4, 0, 0),
        "rightUpperLeg": (18, 0, 0),
        "rightLowerLeg": (28, 0, 0),
        "rightFoot": (6, 0, 0),
        "rightToes": (-22, 0, 0),
        "leftUpperArm": (28, 6, 0),
        "leftLowerArm": (-12, 0, 0),
        "rightUpperArm": (-30, -6, 0),
        "rightLowerArm": (-24, 0, 0),
    },
    "sit": {
        "hips": (-6, 0, 0),
        "spine": (6, 0, 0),
        "chest": (4, 0, 0),
        "head": (2, 7, 0),
        "leftUpperLeg": (-78, 0, 6),
        "leftLowerLeg": (76, 0, 0),
        "leftFoot": (8, 0, 0),
        "rightUpperLeg": (-78, 0, -6),
        "rightLowerLeg": (70, 0, 0),
        "rightFoot": (14, 0, 0),
        "leftUpperArm": (-8, 4, 0),
        "rightUpperArm": (-8, -4, 0),
    },
    "peek": {
        "hips": (10, 0, 0),
        "spine": (12, -4, 0),
        "chest": (8, -4, 0),
        "neck": (-8, -4, 0),
        "head": (-14, -10, 0),
        "leftUpperLeg": (-10, 0, 0),
        "rightUpperLeg": (-10, 0, 0),
        "leftUpperArm": (26, 0, 0),
        "rightUpperArm": (26, 0, 0),
        "leftLowerArm": (-20, 0, 0),
        "rightLowerArm": (-20, 0, 0),
    },
    "wave": {
        "spine": (0, 3, 0),
        "head": (0, 6, 0),
        "rightShoulder": (0, 12, 0),
        "rightUpperArm": (-30, 62, -20),
        "rightLowerArm": (-62, 14, 0),
        "leftUpperArm": (4, 0, 0),
    },
}
