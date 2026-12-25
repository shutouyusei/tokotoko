"""Bones, what they move, and poses."""

from rig.bones import forward, skeleton
from rig.pose import Pose, stand, strike
from rig.poses import POSES, SEATED
from rig.weights import on_body, on_head

__all__ = [
    "POSES",
    "SEATED",
    "Pose",
    "forward",
    "on_body",
    "on_head",
    "skeleton",
    "stand",
    "strike",
]
