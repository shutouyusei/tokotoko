"""Makes Blender objects from points: light meshes that carry the shading of the fine surface, with an outline."""

import math
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple, Union

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

from core.curves import smoothstep, spline
from core.grid import BEND, HIDDEN, SWAY, Face, Grid, thin
from core.materials import Paint, line_material, srgb, surface

Shape = Union[Grid, Sequence[Face]]
Paints = Union[None, Paint, Sequence[Paint]]
Bind = Callable[[str, np.ndarray], Dict[str, np.ndarray]]  # weight of every bone at the points of a part
BIND: ContextVar[Bind] = ContextVar("bind")  # what packed() was given, for the parts made inside it
LINE = 0.0072  # widest outline
MERGE = 3e-5  # points closer than this are one


def fine_normals(points: np.ndarray, faces: Sequence[Face]) -> np.ndarray:
    """Smooth outward normal at every point."""
    me = bpy.data.meshes.new("fine")
    me.from_pydata(points.tolist(), [], faces)
    _clean(me)
    found = np.array(nearest_normals(me, points))
    bpy.data.meshes.remove(me)
    return found


def nearest_normals(me: bpy.types.Mesh, points: Sequence) -> List[Vector]:
    """Normal of the vertex of the mesh that lies closest to each point."""
    tree = KDTree(len(me.vertices))
    for v in me.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    return [me.vertices[tree.find(p)[1]].normal.copy() for p in points]


def sides(both: bool) -> Sequence[Tuple[int, str]]:
    """Sign of x and ending of the name: of the part alone, or of the part on her left and its mirror image."""
    return ((1, "_l"), (-1, "_r")) if both else ((1, ""),)


def _clean(me: bpy.types.Mesh) -> None:
    """Merge points that coincide and turn all faces outward."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=MERGE)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()


def _face_out(me: bpy.types.Mesh) -> None:
    """Turn an open surface around if its faces look against the fine normals."""
    fine = me.attributes["sn"].data
    if sum(p.area * p.normal.dot(fine[p.vertices[0]].vector) for p in me.polygons) < 0:
        me.flip_normals()


def weld(
    name: str,
    points: Sequence,
    shape: Shape,
    mats: Paints,
    line: Optional[str] = None,
    th: float = LINE,
    *,
    uv: Optional[Sequence] = None,
    sh: Optional[Sequence[float]] = None,
    width: Optional[Sequence[float]] = None,
    blush: Optional[Sequence[float]] = None,
    cells: Optional[np.ndarray] = None,
    ends: Tuple[int, int] = (0, 0),
    normals: Optional[Sequence] = None,
    profile: Optional[Sequence] = None,
    care: Optional[Sequence[float]] = None,
    pick: Optional[Callable[[np.ndarray], int]] = None,
) -> None:
    """Make one part of her.

    Args:
        points: Points of the fine surface.
        shape: Grid of the points, which is then thinned, or a list of faces, which is used as it is.
        mats: One material, several, or None for a part that is itself a line.
        line: Colour of the outline, or of the part when mats is None.
        th: Width of the outline; width scales it at every point.
        sh: Above 0.5 the point lies in a cast shadow.
        cells: Material of every cell of the grid, or GAP, or HIDDEN; ends are the materials of its caps.
        normals: Normals for the shading, if not those of the fine surface.
        profile: Places of the points while she is seen from the side.
        care: Weight of the errors of the light mesh: below 1 where hardly anyone looks, above 1 where curves are tight or eyes rest.
        pick: Material by the centre of a face.
    """
    P = np.array([tuple(p) for p in points], dtype=float)
    n = len(P)
    column = lambda given, usual: np.full(n, usual) if given is None else np.array(given, dtype=float)
    S, W, B = column(sh, 0.0), column(width, 1.0), column(blush, 0.0)
    U = np.zeros((n, 2)) if uv is None else np.array(uv, dtype=float)
    Q = None if profile is None else np.array([tuple(p) for p in profile], dtype=float)
    grid = shape if isinstance(shape, Grid) else None
    if grid:
        cells = grid.cells() if cells is None else cells
        faces, index = grid.faces(np.where(cells == HIDDEN, 0, cells), ends=ends)
    else:
        faces, index = list(shape), [0] * len(shape)
    N = fine_normals(P, faces) if normals is None else np.array(normals)
    if grid:
        values = [U, N * BEND, W[:, None] * th, B[:, None] * BEND] + ([] if Q is None else [Q])
        values += [share[:, None] * SWAY for share in BIND.get()(name, P).values()]
        faces, index = grid.faces(
            cells, thin(grid, P, S, np.concatenate(values, axis=1), cells, column(care, 1.0)), ends
        )
    if pick:
        index = [pick(P[list(f)].mean(axis=0)) for f in faces]
    used = np.unique(np.concatenate([np.array(f) for f in faces]))
    place = np.zeros(n, dtype=int)
    place[used] = np.arange(len(used))
    me = bpy.data.meshes.new(name)
    me.from_pydata(P[used].tolist(), [], [tuple(int(place[i]) for i in f) for f in faces])
    corner = np.zeros(len(me.loops), dtype=int)
    me.loops.foreach_get("vertex_index", corner)
    me.uv_layers.new(name="UV").data.foreach_set("uv", U[used][corner].ravel())
    _store(me, "sh", "FLOAT", S[used])
    _store(me, "blush", "FLOAT", B[used])
    _store(me, "width", "FLOAT", W[used] * th / LINE if line and mats is not None else np.zeros(len(used)))
    _store(me, "sn", "FLOAT_VECTOR", N[used])
    _store(me, "ink", "FLOAT_COLOR", np.tile(srgb(line or "#000000"), (len(used), 1)))
    if Q is not None:
        _store(me, "profile", "FLOAT_VECTOR", Q[used])
    _dress(me, mats, index)
    _clean(me)
    _face_out(me)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if Q is not None:
        _profile_key(o)
    if mats is not None:
        _outline(o, bool(line))
    me.attributes.remove(me.attributes["width"])


def _store(me: bpy.types.Mesh, name: str, kind: str, values: np.ndarray, domain: str = "POINT") -> None:
    field = {"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[kind]
    me.attributes.new(name, kind, domain).data.foreach_set(field, np.asarray(values, dtype=np.float32).ravel())


def _dress(me: bpy.types.Mesh, mats: Paints, index: Sequence[int]) -> None:
    """Give the faces their materials and palette rows; the material of the lines is always the last one."""
    paints = [] if mats is None else list(mats) if isinstance(mats, (list, tuple)) else [mats]
    looks = [surface(p) for p in paints] or [(line_material(), 0)]
    slots: List[bpy.types.Material] = list(dict.fromkeys([m for m, _ in looks] + [line_material()]))
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", [slots.index(looks[i][0]) for i in index])
    _store(me, "swatch", "FLOAT", np.array([looks[i][1] for i in index]), "FACE")


def _outline(o: bpy.types.Object, drawn: bool) -> None:
    """Outline as a slightly larger shell, turned inside out; the vertex group 'line' scales its width."""
    group = o.vertex_groups.new(name="line")
    for i, d in enumerate(o.data.attributes["width"].data):
        group.add([i], d.value, "REPLACE")
    if drawn:
        s = o.modifiers.new("line", "SOLIDIFY")
        s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.use_quality_normals = LINE, 1, True, False, True
        s.material_offset = 99  # beyond the end means the last material
        s.vertex_group, s.thickness_vertex_group = "line", 0.0


def _profile_key(o: bpy.types.Object) -> None:
    """Shape key 'profile', used only while she is seen from the side."""
    o.shape_key_add(name="Basis")
    key = o.shape_key_add(name="profile")
    key.value = 0
    places = np.zeros(len(o.data.vertices) * 3, dtype=np.float32)
    o.data.attributes["profile"].data.foreach_get("vector", places)
    key.data.foreach_set("co", places)
    o.data.attributes.remove(o.data.attributes["profile"])


@contextmanager
def packed(name: str, bind: Bind) -> Iterator[None]:
    """Join everything made inside into one object, and its thin lines into a second one, both ready to be moved by bones."""
    before, outside = set(bpy.data.objects), BIND.set(bind)
    try:
        yield
    finally:
        BIND.reset(outside)
    made = [o for o in bpy.data.objects if o not in before]
    solid, lines = [o for o in made if o.vertex_groups], [o for o in made if not o.vertex_groups]
    for o in made:
        _weigh(o, bind)
    _join(name, solid)
    _join(f"{name}_lines", lines)


def _weigh(o: bpy.types.Object, bind: Bind) -> None:
    """Store the weight of every bone as a vertex group that carries its name."""
    places = np.zeros(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", places)
    for bone, share in bind(o.name, places.reshape(-1, 3)).items():
        group = o.vertex_groups.new(name=bone)
        for i in np.flatnonzero(share > 1e-4):
            group.add([int(i)], float(share[i]), "REPLACE")


def _join(name: str, parts: List[bpy.types.Object]) -> None:
    if not parts:
        return
    first = max(parts, key=lambda o: (bool(o.data.shape_keys), len(o.modifiers), len(o.data.vertices)))
    with bpy.context.temp_override(
        active_object=first, object=first, selected_objects=parts, selected_editable_objects=parts
    ):
        bpy.ops.object.join()
    first.name = first.data.name = name
    me, line = first.data, line_material()
    old = list(me.materials)
    slots = [m for m in dict.fromkeys(old) if m != line] + [line]
    index = [slots.index(old[p.material_index]) for p in me.polygons]
    me.materials.clear()
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", index)


def ribbon(
    name: str,
    P: Sequence,
    w: Callable,
    t: Callable,
    mat: Optional[Paint],
    line: Optional[str],
    up: Vector,
    n: int = 56,
    m: int = 18,
    th: float = LINE,
    shade: Optional[Callable] = None,
    tips: bool = True,
    both: bool = False,
    care: float = 1.0,
) -> None:
    """Tapered lens swept along a spline; w and t are half width and half thickness; both adds its mirror image."""
    V, SH = [], []
    k = len(P) - 1
    pts = [Vector(spline(P, k * j / (n - 1))) for j in range(n)]
    for j, p in enumerate(pts):
        tg = (pts[min(j + 1, n - 1)] - pts[max(j - 1, 0)]).normalized()
        sd = tg.cross(up).normalized()
        nn = sd.cross(tg).normalized()
        q = j / (n - 1)
        for i in range(m):
            a = 2 * math.pi * i / m
            V.append(p + sd * w(q) * math.cos(a) + nn * t(q) * math.sin(a))
            SH.append(shade(q, math.cos(a)) if shade else 0.0)
    LW = [
        1 - 0.75 * max(smoothstep(1 - q / 0.12), smoothstep((q - 0.72) / 0.28)) if tips else 1.0
        for q in (j / (n - 1) for j in range(n))
        for _ in range(m)
    ]
    for s, tag in sides(both):
        weld(
            name + tag,
            [(s * p.x, p.y, p.z) for p in V],
            Grid(n, m, around=True, caps=True),
            mat,
            line,
            th,
            sh=SH,
            width=LW,
            care=[care] * len(V),
        )


def fin(
    name: str,
    E1: Sequence,
    E2: Sequence,
    nrm: Vector,
    t: Callable,
    mat: Paint,
    line: str,
    shade: Callable,
    sink: Optional[Callable[[Vector], Vector]] = None,
    n: int = 64,
    m: int = 18,
) -> None:
    """Lens-shaped blade between two edge splines that meet at the tip; nrm is its thin direction.

    sink moves it to its usual place; it stands at the edges only while she is seen from the side.
    """
    V, SH = [], []
    for j in range(n):
        q = j / (n - 1)
        p1, p2 = Vector(spline(E1, (len(E1) - 1) * q)), Vector(spline(E2, (len(E2) - 1) * q))
        c, h = (p1 + p2) / 2, (p1 - p2) / 2
        for i in range(m):
            a = 2 * math.pi * i / m
            V.append(c + h * math.cos(a) + nrm * t(q) * math.sin(a))
            SH.append(shade(q, math.cos(a)))
    LW = [
        smoothstep((j / (n - 1) - 0.12) / 0.12) - 0.75 * smoothstep((j / (n - 1) - 0.6) / 0.4)
        for j in range(n)
        for _ in range(m)
    ]
    weld(
        name,
        [sink(p) for p in V] if sink else V,
        Grid(n, m, around=True, caps=True),
        mat,
        line,
        sh=SH,
        width=LW,
        profile=V if sink else None,
        care=[2.0] * len(V),
    )


def ellipsoid(
    name: str,
    c: Sequence[float],
    r: Sequence[float],
    mat: Paint,
    rot: Optional[Matrix] = None,
    line: Optional[str] = None,
    th: float = LINE,
    care: float = 2.0,
) -> None:
    """Ellipsoid with centre c and radii r along the axes of rot."""
    nu, nv = 32, 18
    R = rot or Matrix.Identity(3)
    V = []
    for j in range(nv):
        e = -math.pi / 2 + 0.04 + (math.pi - 0.08) * j / (nv - 1)
        for i in range(nu):
            a = 2 * math.pi * i / nu
            V.append(
                R @ Vector((r[0] * math.cos(e) * math.cos(a), r[1] * math.cos(e) * math.sin(a), r[2] * math.sin(e)))
                + Vector(c)
            )
    weld(name, V, Grid(nv, nu, around=True, caps=True), mat, line, th, care=[care] * len(V))
