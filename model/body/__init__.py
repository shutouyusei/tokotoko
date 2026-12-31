"""Everything below the head: limbs, sneakers and clothes, measured from docs/design."""

from pathlib import Path

import bpy

from body.hoodie import hoodie
from body.limbs import fists, hands, legs, shirt
from body.overalls import overalls
from body.shoes import shoes
from core.mesh import packed
from rig import on_body

__all__ = ["build_body", "clench"]


def build_body(tex: Path) -> None:
    """Create the objects of the body in the current scene; images go to the folder tex."""
    with packed("limbs", on_body):
        legs()
    with packed("hands", on_body):
        hands()
    with packed("fists", on_body):
        fists()
    clench(False)
    with packed("shoes", on_body):
        shoes()
    with packed("outfit", on_body):
        shirt()
        overalls(tex)
        hoodie(tex)


def clench(fists: bool) -> None:
    """Show her hands as fists, or open."""
    for o in bpy.data.objects:
        kind = o.name.split("_")[0]  # their lines are objects of their own
        if kind in ("hands", "fists"):
            o.hide_render = (kind == "fists") != fists
