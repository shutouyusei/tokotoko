"""What the motions are put together from."""

from typing import Callable, Dict, Sequence, Tuple

from motion.clip import Clip, Key, State, play
from motion.legs import on_ground
from motion.sway import with_sway
from rig.pose import Turn

LATE = {  # the ends of her limbs and her head trail behind her body
    "head": 0.05,
    "neck": 0.03,
    **{side + bone: t for side in ("left", "right") for bone, t in (("LowerArm", 0.04), ("Hand", 0.08))},
}


def act(
    keys: Sequence[Key],
    seconds: float,
    before: Clip,
    after: Clip,
    blinks: Sequence[float] = (),
    smile: Tuple[float, float] = (0, 0),
) -> Clip:
    """Something she does once, between two loops."""
    frames = play(keys, seconds, late=LATE, blinks=blinks, smile=smile)
    return Clip(with_sway(frames, before=before.frames, after=after.frames[0]))


def loop(seconds: float, count: int, state: Callable[[float], State], blinks: Sequence[float]) -> Clip:
    """Something that goes on and on; state tells how she is at any time."""
    keys = [(seconds * i / count, state(seconds * i / count)) for i in range(count)]
    return Clip(with_sway(play(keys, seconds, loop=True, blinks=blinks), loop=True), loop=True)


def arms(turn: Turn, fore: Turn = (0, 0, 0)) -> Dict[str, Turn]:
    """Both arms alike: turns of the left upper and lower arm, mirrored for the right."""
    flip = lambda t: (t[0], -t[1], -t[2])
    return {
        "leftUpperArm": turn,
        "leftLowerArm": fore,
        "rightUpperArm": flip(turn),
        "rightLowerArm": flip(fore),
    }


def soles(pitch: float, outward: float = 0.0) -> Dict[str, Turn]:
    """Both feet on their heels (pitch below 0) or their balls."""
    sole = (pitch, outward, -max(0.0, pitch))
    return {side + part: v for side in ("left", "right") for part, v in (("Step", on_ground(0, pitch)), ("Sole", sole))}
