"""Materials of the anime look: painted hair, soft cloth and skin whose colours stand in one palette, and the outline."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple, Union

import bpy
from mathutils import Vector

Colour = Tuple[float, float, float, float]
Layers = Tuple[Tuple[str, float, str, float, float], ...]

KEY = (-0.24, 0.50, 0.83)  # light direction as the viewer sees it: right, up, toward the viewer
# tone, amount, cosine where it starts and where it is full; 'key' faces the light, 'eye' faces the viewer; wide ranges leave no edges
SKIN: Layers = (
    ("light", 0.80, "key", 0.45, 1.0),
    ("shade", 0.78, "key", 0.86, -0.10),
    ("shade", 0.26, "eye", 0.55, 0.0),
)
CLOTH: Layers = (
    ("light", 0.70, "key", 0.50, 1.0),
    ("shade", 0.85, "key", 0.72, -0.12),
    ("shade", 0.25, "eye", 0.45, 0.0),
)
BLUSH = "#f9b9a6"
TONES = ("base", "light", "shade", "cast")
PALETTE = 32  # rows of the palette image


@dataclass(frozen=True)
class Swatch:
    """Colours of a surface: plain, turned to the light, turned away from it, and in the shadow of another part."""

    base: str
    light: str
    shade: str
    cast: str
    paint: Optional[str] = None  # image laid over the colours
    skin: bool = False


Paint = Union[bpy.types.Material, Swatch]
Socket = bpy.types.NodeSocket
Value = Union[Socket, str, float]  # a socket, or a plain value: a colour as #rrggbb, or a number


def srgb(h: str) -> Colour:
    """Linear colour of #rrggbb."""
    c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


class Nodes:
    """Short names for the shader nodes of one new material that glows in its final colour."""

    def __init__(self, name: str) -> None:
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        self.new, self.link = self.tree.nodes.new, self.tree.links.new

    def attribute(self, key: str, output: str = "Fac") -> Socket:
        """Value that the mesh stores under this name."""
        a = self.new("ShaderNodeAttribute")
        a.attribute_name = key
        return a.outputs[output]

    def facing(self, name: str, direction: Vector) -> Socket:
        """Cosine between the fine normals and a direction; aim() finds the node by its name."""
        unit, dot = self.new("ShaderNodeVectorMath"), self.new("ShaderNodeVectorMath")
        unit.operation, dot.operation, dot.name = "NORMALIZE", "DOT_PRODUCT", name
        self.link(self.attribute("sn", "Vector"), unit.inputs[0])
        self.link(unit.outputs[0], dot.inputs[0])
        dot.inputs[1].default_value = direction
        return dot.outputs["Value"]

    def ramp(self, src: Socket, lo: float, hi: float, amount: float = 1.0) -> Socket:
        """0 at lo, amount at hi, smooth between."""
        r = self.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        ends = ((lo, 0.0), (hi, amount)) if lo < hi else ((hi, amount), (lo, 0.0))  # smoothstep needs a rising range
        for (x, y), side in zip(ends, ("Min", "Max")):
            r.inputs[f"From {side}"].default_value, r.inputs[f"To {side}"].default_value = x, y
        self.link(src, r.inputs["Value"])
        return r.outputs[0]

    def mix(self, amount: Value, a: Value, b: Value, blend: str = "MIX") -> Socket:
        """Mix two colours."""
        x = self.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", blend
        for sock, v in ((x.inputs[0], amount), (x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, Socket):
                self.link(v, sock)
            else:
                sock.default_value = srgb(v) if isinstance(v, str) else v
        return x.outputs[2]

    def image(self, image: bpy.types.Image, extension: str, at: Optional[Socket] = None) -> Sequence[Socket]:
        """Colour and alpha of an image, at the UV of the part or at a given place."""
        i = self.new("ShaderNodeTexImage")
        i.image, i.extension = image, extension
        if at is not None:
            i.interpolation = "Closest"
            self.link(at, i.inputs[0])
        return i.outputs

    def finish(self, colour: Socket) -> bpy.types.Material:
        """The material, glowing in this colour."""
        glow, out = self.new("ShaderNodeEmission"), self.new("ShaderNodeOutputMaterial")
        self.link(colour, glow.inputs[0])
        self.link(glow.outputs[0], out.inputs[0])
        return self.material


def toon(
    name: str,
    base: str,
    tint: str,
    paint: Optional[str] = None,
    light: Optional[Tuple[float, float, float]] = None,
    threshold: float = 0.0,
) -> bpy.types.Material:
    """Flat colour, or a painted image in its place, times a tint where 'sh' exceeds 0.5 or the light misses."""
    n = Nodes(name)
    dark = n.ramp(n.attribute("sh"), 0.485, 0.515)
    colour = base
    if paint:
        colour = n.image(bpy.data.images.load(paint), "REPEAT")[0]
        colour.node.name = "paint"
    shaded = n.mix(dark, "#ffffff", tint)
    if light:
        lit = n.ramp(n.facing("lamp", Vector(light).normalized()), threshold - 0.02, threshold + 0.02)
        shaded = n.mix(lit, tint, shaded)
    return n.finish(n.mix(1.0, colour, shaded, "MULTIPLY"))


def line_material() -> bpy.types.Material:
    """The one material of all outlines and thin lines; 'ink' holds the colour, back faces are not drawn."""
    found = bpy.data.materials.get("line")
    if found:
        return found
    n = Nodes("line")
    n.material.use_backface_culling = True
    return n.finish(n.attribute("ink", "Color"))


def surface(paint: Paint) -> Tuple[bpy.types.Material, int]:
    """Material of a part and its row in the palette."""
    if not isinstance(paint, Swatch):
        return paint, 0
    name = ("skin" if paint.skin else "cloth") + (
        f"_{bpy.path.display_name_from_filepath(paint.paint)}" if paint.paint else ""
    )
    return bpy.data.materials.get(name) or _soft(
        name, SKIN if paint.skin else CLOTH, paint.paint, paint.skin
    ), _palette_row(paint)


def _palette_row(swatch: Swatch) -> int:
    """Row of the palette image that holds these colours; a new one is added when needed."""
    image = _palette()
    rows: Dict[str, int] = {k: v for k, v in zip(image.get("rows", "").split("|"), range(PALETTE)) if k}
    key = " ".join(getattr(swatch, t) for t in TONES)
    if key not in rows:
        if len(rows) == PALETTE:
            raise ValueError("the palette is full")
        rows[key] = len(rows)
        image["rows"] = "|".join(rows)
        start = rows[key] * len(TONES) * 4
        pixels: List[float] = [
            c for t in TONES for c in (*(int(getattr(swatch, t)[i : i + 2], 16) / 255 for i in (1, 3, 5)), 1.0)
        ]
        image.pixels[start : start + len(pixels)] = pixels
    return rows[key]


def _palette() -> bpy.types.Image:
    return bpy.data.images.get("palette") or bpy.data.images.new("palette", len(TONES), PALETTE)


def _soft(name: str, layers: Layers, paint: Optional[str], blush: bool) -> bpy.types.Material:
    """Palette colours with soft form shadows; where 'sh' exceeds 0.5 the cast shadow replaces them, and the painted image lies on top."""
    n = Nodes(name)
    row = n.new("ShaderNodeMath")
    row.operation = "MULTIPLY_ADD"
    row.inputs[1].default_value, row.inputs[2].default_value = 1 / PALETTE, 0.5 / PALETTE
    n.link(n.attribute("swatch"), row.inputs[0])
    tone = {}
    for k, t in enumerate(TONES):
        at = n.new("ShaderNodeCombineXYZ")
        at.inputs[0].default_value = (k + 0.5) / len(TONES)
        n.link(row.outputs[0], at.inputs[1])
        tone[t] = n.image(_palette(), "EXTEND", at.outputs[0])[0]
    # until aim() is called the viewer stands in front of her, at negative y
    facing = {"key": n.facing("key", Vector((KEY[0], -KEY[2], KEY[1]))), "eye": n.facing("eye", Vector((0, -1, 0)))}
    colour = n.mix(n.attribute("blush"), tone["base"], BLUSH) if blush else tone["base"]
    for t, amount, k, lo, hi in layers:
        colour = n.mix(n.ramp(facing[k], lo, hi, amount), colour, tone[t])
    colour = n.mix(n.ramp(n.attribute("sh"), 0.47, 0.53), colour, tone["cast"])
    if paint:
        image, alpha = n.image(bpy.data.images.load(paint), "CLIP")[:2]
        image.node.name = "paint"
        colour = n.mix(alpha, colour, image)
    return n.finish(colour)


def aim(right: Vector, up: Vector, back: Vector) -> None:
    """Turn the light with the viewer; the three axes are those of the camera."""
    key = (right * KEY[0] + up * KEY[1] + back * KEY[2]).normalized()
    for m in bpy.data.materials:
        for name, v in (("key", key), ("eye", back)):
            node = m.node_tree and m.node_tree.nodes.get(name)
            if node:
                node.inputs[1].default_value = v
