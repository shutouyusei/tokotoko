"""Her head: skull, hair, hair clip, ears and neck, measured from docs/design."""

from pathlib import Path

import bpy

from core.mesh import packed
from core.raster import raster
from head.clip import clip
from head.ear import ears
from head.eyes import EYES
from head.face import neck, skull
from head.hair import hair
from head.hair_shape import DOME, bangs, hair_shadows, rho_at
from head.paint import face_svg, hair_svg
from rig import on_head

__all__ = ["EYES", "build_head", "look"]


def build_head(tex: Path) -> None:
    """Create the objects of the head in the current scene; images go to the folder tex."""
    teeth = bangs()
    shadows = hair_shadows(teeth)
    faces = {eyes: raster(face_svg(shadows, eyes), tex / f"face_{eyes}.png", 2048) for eyes in EYES}
    with packed("head", on_head):
        skull(faces["open"])
        neck()
        ears(tex)
    strands = {
        eyes: raster(hair_svg(DOME, lambda a, z: rho_at(teeth, a, z), eyes), tex / f"hair_{eyes}.png", 3072)
        for eyes in ("open", "tight")  # all others have the hair of the first: only her brows differ
    }
    for path in (*faces.values(), *strands.values()):  # all stay in the file, although the materials show only one
        bpy.data.images.load(path, check_existing=True).use_fake_user = True
    with packed("hair", on_head):
        hair(teeth, strands["open"])
    with packed("clip", on_head):
        clip(teeth)


def look(eyes: str) -> None:
    """Open or close her eyes; one of EYES. Her mouth and her brows go with them."""
    if eyes not in EYES:
        raise ValueError(f"she cannot look {eyes}")
    strands = "tight" if eyes == "tight" else "open"
    for material, image in (("skin_face_open", f"face_{eyes}.png"), ("hair", f"hair_{strands}.png")):
        bpy.data.materials[material].node_tree.nodes["paint"].image = bpy.data.images[image]
