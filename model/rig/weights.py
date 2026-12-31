"""Which bones move which part.

Parts of the same kind share a rule in which the weight depends only on the place, so what lies on each other stays together.
"""

from typing import Dict, Sequence

import numpy as np

from rig.bones import BONES

Weights = Dict[str, np.ndarray]
ELBOW, WRIST = (np.array(BONES[f"left{bone}"].head) for bone in ("LowerArm", "Hand"))
ARM, HAND = np.array((0.47, 0.03, -0.88)), np.array((0.74, 0.0, -0.67))  # where the sleeve and the hand point
ANKLE, FOOT = np.array((0.186, 0.0)), np.array((-0.156, -0.988))  # seen from above: PLACE in body/shoes.py
HAIR = (
    "hair_sheet",
    "hair_nape",
    "lock_edge-1",
    "lock_edge1",
    "hang_edge-1",
    "hang_edge1",
    "flick_r",
    "flick_l",
    "flick_b",
)
STIFF = ("skull", "ear-1", "ear1", "bar", "core", *(f"{part}{i}" for part in ("petal", "vein") for i in range(5)))
COAT = ("coat", "coat_fold", "rib", "rib_top", "rib_seam", "zip", "pocket", "pocket_edge", "cord", "tip")
BIB = ("bib", "bib_top")
CHEST = (
    *("shirt", "shirt_top", "shirt_rib", "strap", "clasp", "hook", "button-1", "button1"),
    *("hood", "hood_fold", "hood_rim", "hood_seam"),
)
TROUSERS = ("short", "turnup", "turnup_top", "turnup_low")
SLEEVE = ("sleeve", "badge", "badge_edge", "armhole0", "armhole1")
CUFF = ("cuff", "cuff_top", "cuff_low")
HANDS = (
    *("hand", "finger0", "finger1", "finger2", "finger3"),
    *("fist", "fist_thumb", "knuckle0", "knuckle1", "knuckle2", "knuckle3", "crease0", "crease1", "crease2"),
)
LEG = (
    *("leg", "sock", "sock_top", "shoe", "shoe_top", "sole", "sole_top", "heel", "toe", "toe_edge", "tongue"),
    *("lace0", "lace1", "lace2", "knot", "bow-1", "bow1", "tail-1", "tail1"),
)


def ease(t: np.ndarray) -> np.ndarray:
    """Smooth step from 0 to 1."""
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def chain(bones: Sequence[str], past: Sequence[np.ndarray]) -> Weights:
    """Weights along a row of bones; past tells for every joint how far a point lies beyond it, from 0 to 1."""
    out, left = {}, np.ones_like(past[0])
    for bone, beyond in zip(bones, [*past, np.zeros_like(past[0])]):
        out[bone] = left * (1 - beyond)
        left = left * beyond
    return out


def give(weights: Weights, bone: str, share: np.ndarray) -> Weights:
    """Hand a share of all weights over to one more bone."""
    out = {b: w * (1 - share) for b, w in weights.items()}
    out[bone] = out.get(bone, 0) + share
    return out


def torso(P: np.ndarray) -> Weights:
    """Hips, spine and chest by height; the shoulders lift what lies on them."""
    x, z = P[:, 0], P[:, 2]
    out = chain(("hips", "spine", "chest"), [ease((z + 1.17) / 0.18), ease((z + 0.97) / 0.22)])
    on = 0.75 * ease((abs(x) - 0.13) / 0.20) * ease((z + 0.84) / 0.18)
    return give(give(out, "leftShoulder", on * (x > 0)), "rightShoulder", on * (x < 0))


def coat(P: np.ndarray) -> Weights:
    """Hoodie: its lower front rides up with the legs."""
    around = np.degrees(np.arctan2(abs(P[:, 0]), -P[:, 1]))
    lift = ease((-0.86 - P[:, 2]) / 0.38) * (1 - ease((around - 58) / 42))
    return give(give(torso(P), "leftCoat", lift * (P[:, 0] > 0)), "rightCoat", lift * (P[:, 0] < 0))


def bib(P: np.ndarray) -> Weights:
    """Overalls above the legs: the belly folds in where a leg comes up."""
    fold = 0.45 * ease((-1.08 - P[:, 2]) / 0.16) * ease((0.02 - P[:, 1]) / 0.16)
    left = ease((P[:, 0] + 0.09) / 0.18)
    share = fold * (1 - left)
    return give(give(torso(P), "leftUpperLeg", fold * left / np.maximum(1 - share, 1e-6)), "rightUpperLeg", share)


def trousers(P: np.ndarray, side: str) -> Weights:
    """Wide legs of the overalls: the cloth lags a little behind the leg, most of all at her seat."""
    seat = ease((P[:, 2] + 1.34) / 0.14) * ease((P[:, 1] + 0.02) / 0.14)
    return give({side + "UpperLeg": np.ones(len(P))}, "hips", 0.15 + 0.45 * seat)


def leg(P: np.ndarray, side: str) -> Weights:
    """Leg, sock and shoe; the shaft of the shoe goes with the lower leg."""
    z, ahead = P[:, 2], (P[:, :2] - ANKLE) @ FOOT
    toes = ease((ahead - 0.09) / 0.08) * ease((-1.94 - z) / 0.08)  # not the laces, which lie higher
    past = [ease((-1.555 - z) / 0.16), ease((-1.865 - z) / 0.10), toes]
    return chain([side + b for b in ("UpperLeg", "LowerLeg", "Foot", "Toes")], past)


def arm(P: np.ndarray, side: str) -> Weights:
    """Sleeve and everything on it."""
    along = (P - ELBOW) @ (ARM / np.linalg.norm(ARM))
    return chain([side + "UpperArm", side + "LowerArm"], [ease((along + 0.09) / 0.18)])


def hand(P: np.ndarray, side: str) -> Weights:
    """Hand and fingers, which turn in the cuff."""
    along = (P - WRIST) @ (HAND / np.linalg.norm(HAND))
    return chain([side + "LowerArm", side + "Hand"], [ease((along + 0.03) / 0.06)])


def hair(P: np.ndarray) -> Weights:
    """The lower half of the hair hangs free, on both sides and at the back; the bangs stay on the forehead."""
    around = np.degrees(np.arctan2(abs(P[:, 0]), -P[:, 1]))
    free = 0.95 * ease((0.02 - P[:, 2]) / 0.42) * ease((around - 48) / 34)
    back = ease((around - 100) / 55)
    out = {"head": 1 - free, "hair": free * back}
    for side, on in (("left", P[:, 0] > 0), ("right", P[:, 0] <= 0)):
        out[side + "Hair"] = free * (1 - back) * on
    return out


def on_head(part: str, P: np.ndarray) -> Weights:
    """Head, hair and clip."""
    z = P[:, 2]
    if part in HAIR:
        return hair(P)
    if part == "neck":
        return chain(("chest", "neck", "head"), [ease((z + 0.62) / 0.10), ease((z + 0.49) / 0.14)])
    if part == "ahoge":
        return chain(("head", "ahoge"), [ease((z - 0.485) / 0.06)])
    if part in STIFF:
        return {"head": np.ones(len(P))}
    raise ValueError(f"no rule says which bones move the part {part}")


def on_body(part: str, P: np.ndarray) -> Weights:
    """Limbs, shoes and clothes; the parts on her left and right end in _l and _r."""
    side = {"_l": "left", "_r": "right"}.get(part[-2:], "")
    name = part[:-2] if side else part
    for names, rule in ((COAT, coat), (BIB, bib), (CHEST, torso)):
        if name in names:
            return rule(P)
    Q = P * ((-1, 1, 1) if side == "right" else (1, 1, 1))
    for names, rule in ((TROUSERS, trousers), (SLEEVE, arm), (HANDS, hand), (LEG, leg)):
        if side and name in names:
            return rule(Q, side)
    if side and name in CUFF:
        return {side + "LowerArm": np.ones(len(P))}
    raise ValueError(f"no rule says which bones move the part {part}")
