"""Everything below the head: limbs, sneakers and clothes, measured from docs/design."""

from pathlib import Path

from body.hoodie import hoodie
from body.limbs import hands, legs, shirt
from body.overalls import overalls
from body.shoes import shoes
from core.mesh import packed
from rig import on_body

__all__ = ["build_body"]


def build_body(tex: Path) -> None:
    """Create the objects of the body in the current scene; images go to the folder tex."""
    with packed("limbs", on_body):
        legs()
        hands()
    with packed("shoes", on_body):
        shoes()
    with packed("outfit", on_body):
        shirt()
        overalls(tex)
        hoodie(tex)
