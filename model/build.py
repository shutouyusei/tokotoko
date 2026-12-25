"""Build her and save the model. Usage: blender --background --factory-startup --python build.py -- OUT_DIR"""

import logging
import sys
from pathlib import Path
from typing import List

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from body import build_body  # noqa: E402
from head import build_head  # noqa: E402
from rig import skeleton  # noqa: E402

logger = logging.getLogger("tokotoko")


def build(out: Path) -> List[bpy.types.Object]:
    """Make her in an empty scene, save her as OUT_DIR/tokotoko.blend with all images inside, and return the objects of the body."""
    tex = out / "tex"
    tex.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_head(tex)
    head = set(bpy.data.objects)
    build_body(tex)
    skeleton()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for image in bpy.data.images:
        image.pack()  # also the palette, which has no file
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "tokotoko.blend"), compress=True)
    logger.info(
        "DONE %d objects, %d materials, %d triangles with outlines",
        len(bpy.data.objects),
        len(bpy.data.materials),
        triangles(),
    )
    return [o for o in bpy.data.objects if o.type == "MESH" and o not in head]


def triangles() -> int:
    """What the graphics card has to draw."""
    graph, count = bpy.context.evaluated_depsgraph_get(), 0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        me = o.evaluated_get(graph).to_mesh()
        count += sum(len(p.vertices) - 2 for p in me.polygons)
        o.evaluated_get(graph).to_mesh_clear()
    return count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
