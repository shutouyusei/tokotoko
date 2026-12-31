"""Take the pictures that the app shows. Usage: blender --background --factory-startup --python frames.py -- OUT_DIR [PART/PARTS]

OUT_DIR gets MOTION/DIRECTION_FRAME.png, the direction in degrees, and clips.json, which tells the app how far she comes with
every frame. With PART/PARTS, for example 0/4, only a share of the pictures is taken, so that several runs can go side by side.
"""

import json
import logging
import sys
import tempfile
from pathlib import Path
from typing import Tuple

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from body import clench  # noqa: E402
from build import build  # noqa: E402
from head import look  # noqa: E402
from marks import Marks  # noqa: E402
from motion import clips  # noqa: E402
from render import shoot, studio  # noqa: E402
from rig import strike  # noqa: E402

DIRECTIONS = 16  # sides from which the walk is seen; everything else is seen from the front
ELEVATION, MIDDLE = 8, -0.80
SIZE, UNIT = (600, 800), 260  # of a picture and of one of her units, in pixels
NEAR = ("peek", "knock", "beckon")  # what she does right in front of the screen
CLOSE = 5 / 3  # is shown larger than anything else, and is taken so much larger

logger = logging.getLogger("tokotoko")


def sides(motion: str) -> Tuple[float, ...]:
    """The directions from which a motion is seen, in degrees."""
    return tuple(i * 360 / DIRECTIONS for i in range(DIRECTIONS)) if motion == "walk" else (0,)


def main() -> None:
    """Build her, and take this run's share of the pictures."""
    args = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(args[0]).resolve()
    part, parts = map(int, args[1].split("/")) if len(args) > 1 else (0, 1)
    if not 0 <= part < parts:
        raise SystemExit(f"there is no part {part} of {parts}: they count from 0")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as model:
        build(Path(model))
        cam = studio(samples=24)
        marks = Marks(cam, Path(model))
    bones, motions, taken = bpy.data.objects["bones"], clips(), 0
    frames = [(name, i, frame) for name, clip in motions.items() for i, frame in enumerate(clip.frames)]
    for name, i, frame in frames[part::parts]:
        strike(bones, frame.pose, frame.hips)
        look(frame.eyes)
        clench(frame.fists)
        marks.show(frame.marks)
        zoom = CLOSE if name in NEAR else 1
        width, height = (round(side * zoom) for side in SIZE)
        for side in sides(name):
            path = out / name / f"{side:g}_{i:03d}.png"
            shoot(cam, path, side, ELEVATION, width, height, UNIT * zoom, 0, MIDDLE)
            taken += 1
    about = {
        name: {"loop": clip.loop, "ahead": [round(f.ahead, 5) for f in clip.frames]} for name, clip in motions.items()
    }
    (out / "clips.json").write_text(json.dumps(about))
    logger.info("TOOK %d pictures", taken)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
