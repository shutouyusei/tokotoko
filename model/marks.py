"""Drawn marks around her, as in a comic: notes that rise where she knocks, and lines where she hits or waves."""

from math import radians
from pathlib import Path
from typing import Dict, List, Sequence

import bpy

from core.raster import raster
from motion.clip import Mark

SIDE = 256  # pixels of a drawing; its edge is one unit long at size 1
TEAL, CORAL, GOLD = "#3f9086", "#f08a7c", "#f2b632"
NOTE = (
    "M92 176 L92 66 Q150 74 172 118 Q180 150 162 172 Q166 128 116 116 L116 186"
    " Q116 216 82 218 Q48 218 46 192 Q48 168 78 168 Q86 170 92 176 Z"
)
PAIR = (
    "M78 178 L78 72 L192 48 L192 164 Q192 192 160 194 Q130 192 130 170 Q132 150 158 148 Q164 148 170 150 L170 94 L100 108"
    " L100 196 Q100 222 68 224 Q38 222 38 200 Q40 178 66 176 Q72 176 78 178 Z"
)


def _filled(path: str, colour: str) -> str:
    """A shape with a white edge, so that it stands out from any desktop."""
    return f'<path d="{path}" fill="{colour}" stroke="#fff" stroke-width="26" stroke-linejoin="round" paint-order="stroke"/>'


def _lines(paths: Sequence[str], colour: str, width: int) -> str:
    """Loose strokes with a white edge."""
    d = " ".join(paths)
    return "".join(
        f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'
        for c, w in (("#fff", width + 18), (colour, width))
    )


DRAWINGS: Dict[str, str] = {
    "note": _filled(NOTE, TEAL),
    "pair": _filled(PAIR, CORAL),
    "hit": _lines(
        ["M128 74 L128 30", "M82 92 L50 56", "M174 92 L206 56", "M64 134 L22 126", "M192 134 L234 126"], GOLD, 16
    ),
    "swish": _lines(["M92 70 Q136 128 92 186", "M150 44 Q214 128 150 212"], TEAL, 16),
}


def _sheet(name: str, folder: Path) -> bpy.types.Mesh:
    """A flat square with one of the drawings on it."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIDE}" height="{SIDE}" viewBox="0 0 256 256">{DRAWINGS[name]}</svg>'
    material = bpy.data.materials.new(f"mark_{name}")
    material.use_nodes, material.surface_render_method = True, "BLENDED"
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    nodes.clear()
    image, glow, clear, mix, out = (
        nodes.new(f"ShaderNode{kind}")
        for kind in ("TexImage", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial")
    )
    image.image = bpy.data.images.load(str(raster(svg, folder / f"mark_{name}.png", SIDE)))
    image.image.pack()  # the folder may go
    link(image.outputs["Color"], glow.inputs["Color"])
    link(image.outputs["Alpha"], mix.inputs["Fac"])
    link(clear.outputs[0], mix.inputs[1])
    link(glow.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs["Surface"])
    me = bpy.data.meshes.new(f"mark_{name}")
    me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UV").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1))
    me.materials.append(material)
    return me


class Marks:
    """The marks in front of a camera."""

    def __init__(self, cam: bpy.types.Object, folder: Path) -> None:
        self._cam = cam
        self._sheets = {name: _sheet(name, folder) for name in DRAWINGS}
        self._shown: List[bpy.types.Object] = []

    def show(self, marks: Sequence[Mark]) -> None:
        """Show these marks and no others."""
        for o in self._shown:
            bpy.data.objects.remove(o)
        self._shown = []
        for i, mark in enumerate(marks):
            o = bpy.data.objects.new("mark", self._sheets[mark.name])
            o.parent = self._cam
            o.location = (mark.x, mark.y, -1 + 0.01 * i)
            o.rotation_euler = (0, 0, radians(mark.turn))
            o.scale = (mark.size * (-1 if mark.flip else 1), mark.size, 1)
            bpy.context.scene.collection.objects.link(o)
            self._shown.append(o)
