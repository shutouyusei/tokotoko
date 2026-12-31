"""How she moves: every motion as a row of poses, thirty in a second."""

from typing import Dict

from motion import acts, held, walk
from motion.clip import FPS, Clip, Frame
from motion.nudge import beckon, knock

__all__ = ["FPS", "Clip", "Frame", "clips"]


def clips() -> Dict[str, Clip]:
    """All motions by name."""
    return {
        "idle": acts.idle(),
        "walk_start": walk.walk_start(),
        "walk": walk.walk(),
        "walk_stop": walk.walk_stop(),
        "sit_down": acts.sit_down(),
        "seated": acts.seated(),
        "stand_up": acts.stand_up(),
        "dangle": held.dangle(),
        "land": held.land(),
        "peek": acts.peek(),
        "knock": knock(),
        "beckon": beckon(),
        "wave": acts.wave(),
    }
