"""Build her and take pictures. Usage: blender --background --factory-startup --python render.py -- OUT_DIR [--poses | --motion | [--head | --body] [--turn]]"""

import logging
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from body import clench  # noqa: E402
from build import build  # noqa: E402
from core.materials import aim  # noqa: E402
from head import look  # noqa: E402
from marks import Marks  # noqa: E402
from motion import Frame, clips  # noqa: E402
from rig import POSES, SEATED, forward, stand, strike  # noqa: E402

# name, azimuth, elevation, width, height, pixels per unit, axis x and crown y in pixels (same framing as the reference crops)
MATCHED = (
    ("front", 0, 0, 980, 876, 657.4, 484, 135),
    ("a34", 22, 0, 972, 891, 691, 475, 143),
    ("side", 90, 0, 891, 891, 682, 414, 143),
    ("back", 180, 0, 856, 794, 571.8, 424, 131),
)
WHOLE = (
    ("bfront", 0, 0, 858, 1700, 580, 430, 120),
    ("ba34", 22, 0, 858, 1700, 580, 430, 120),
    ("bside", 90, 0, 858, 1700, 580, 430, 120),
    ("bback", 180, 0, 858, 1700, 580, 429, 120),
)
WHOLE_FREE = (
    ("bm45", -45, 0),
    ("bp45", 45, 0),
    ("bup", 25, 25),
    ("blow", 25, -15),
    ("bb34", 145, 8),
    ("bb35", -140, 8),
)
FREE = (("m45L", -45, 0), ("m20", 20, 0), ("m45R", 45, 0), ("up", 25, 30), ("low", 25, -20), ("b34", 145, 10))

PROFILE_FROM, PROFILE_FULL = 55, 85  # degrees; the profile shape fades in between them and is gone again at 145


def shoot(
    cam: bpy.types.Object, path: Path, az: float, el: float, w: int, h: int, ppu: float, cx: float, cz: float
) -> None:
    """One picture from an azimuth and elevation in degrees, w x h pixels; (cx, cz) is the place in the middle of it."""
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y, cam.data.ortho_scale = w, h, max(w, h) / ppu
    a, e = math.radians(az), math.radians(el)
    front = forward(bpy.data.objects["bones"], "head")
    ahead = math.degrees(math.atan2(front.x, -front.y))
    turn = abs((az - ahead + 180) % 360 - 180)  # how far she looks past the viewer
    for k in bpy.data.shape_keys:
        k.key_blocks["profile"].value = max(
            0, min(1, (turn - PROFILE_FROM) / (PROFILE_FULL - PROFILE_FROM), (145 - turn) / 40)
        )
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector((math.cos(a), math.sin(a), 0)) * cx + Vector((0, 0, cz)) + d * 6
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    right = Vector((math.cos(a), math.sin(a), 0))
    aim(right, d.cross(right), d)
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def shoot_poses(cam: bpy.types.Object, out: Path) -> None:
    """Every pose from four sides."""
    bones = bpy.data.objects["bones"]
    for name, pose in POSES.items():
        (strike if name in SEATED else stand)(bones, pose)
        for tag, az, el in (("front", 0, 0), ("left", 35, 5), ("side", 90, 0), ("back", 160, 10)):
            shoot(cam, out / f"{name}_{tag}.png", az, el, 700, 1000, 330, 0, -0.75)
    strike(bones, {})


def show(frame: Frame, marks: Marks) -> None:
    """Put her into a frame of a motion, with all that is to be seen in it."""
    strike(bpy.data.objects["bones"], frame.pose, frame.hips)
    look(frame.eyes)
    clench(frame.fists)
    marks.show(frame.marks)


def shoot_motion(cam: bpy.types.Object, out: Path) -> None:
    """Every frame of every motion from three sides, as azimuth_frame.png in a folder of its name."""
    marks = Marks(cam, out / "tex")
    for name, clip in clips().items():
        for i, f in enumerate(clip.frames):
            show(f, marks)
            for az in (0, 35, 90):
                shoot(cam, out / name / f"{az}_{i:03d}.png", az, 8, 600, 800, 260, 0, -0.80)
    show(Frame({}, (0, 0, 0)), marks)


def studio(samples: int = 48) -> bpy.types.Object:
    """Set the scene up for pictures with a clear background, and return the camera."""
    s = bpy.context.scene
    s.render.film_transparent, s.render.engine = True, "BLENDER_EEVEE"
    s.render.dither_intensity = 0.0  # noise that cannot be seen but makes the pictures twice as large
    s.view_settings.view_transform, s.eevee.taa_render_samples = "Standard", samples
    data = bpy.data.cameras.new("cam")
    data.type = "ORTHO"
    cam = bpy.data.objects.new("cam", data)
    s.collection.objects.link(cam)
    s.camera = cam
    return cam


def main() -> None:
    """Build her and take the pictures that the command line asks for."""
    args = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(args[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    body = build(out)
    cam = studio()
    if "--poses" in args:
        shoot_poses(cam, out)
        return
    if "--motion" in args:
        shoot_motion(cam, out)
        return
    views = [] if "--body" in args else [(MATCHED, FREE, (690, 435, 0.05), True)]
    views += [] if "--head" in args else [(WHOLE, WHOLE_FREE, (980, 330, -0.72), False)]
    for matched, free, (px, ppu_free, mid), alone in views:  # the head alone, then all of her
        for o in body:
            o.hide_render = alone
        for n, az, el, w, h, ppu, x0, y0 in matched:
            shoot(cam, out / f"{n}.png", az, el, w, h, ppu, (w / 2 - x0) / ppu, 0.548 - (h / 2 - y0) / ppu)
        for n, az, el in free:
            shoot(cam, out / f"{n}.png", az, el, px, px, ppu_free, 0, mid)
    if "--turn" in args:
        size, ppu, mid = (420, 270, 0.03) if "--head" in args else (560, 190, -0.72)
        for o in body:
            o.hide_render = "--head" in args
        for i in range(48):
            shoot(cam, out / "turn" / f"{i:02d}.png", i * 7.5, 4, size, size, ppu, 0, mid)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
