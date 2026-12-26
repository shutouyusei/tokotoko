"""Take the picture for the icon of the app. Usage: blender --background --factory-startup --python icon.py -- OUT.png"""

import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import build  # noqa: E402
from frames import ELEVATION  # noqa: E402
from head import look  # noqa: E402
from motion import clips  # noqa: E402
from render import shoot, studio  # noqa: E402
from rig import strike  # noqa: E402

FRAME = 26  # of the peek: she has tilted her head and looks at you
SIZE, UNIT = 1000, 640  # of the picture and of one of her units, in pixels
MIDDLE = (-0.128, -0.202)  # of her tilted head and her shoulders


def main() -> None:
    """Build her, and take one picture from close up."""
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    with tempfile.TemporaryDirectory() as model:
        build(Path(model))
    cam, frame = studio(samples=64), clips()["peek"].frames[FRAME]
    strike(bpy.data.objects["bones"], frame.pose, frame.hips)
    look(frame.eyes)
    shoot(cam, out, 0, ELEVATION, SIZE, SIZE, UNIT, *MIDDLE)


if __name__ == "__main__":
    main()
