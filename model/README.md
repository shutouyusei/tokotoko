# Model of her

Everything is built by Python inside Blender 5.2: no hand-made mesh files.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
$BLENDER --background --factory-startup --python model/build.py -- build            # build/tokotoko.blend
$BLENDER --background --factory-startup --python model/render.py -- build/views     # the same, plus pictures from every side
$BLENDER --background --factory-startup --python model/frames.py -- build/frames    # the pictures that the app shows
```

`render.py` also takes `--head` or `--body` (only these pictures), `--turn` (also 48 pictures of a full turn), `--poses`
(only the poses in `rig/poses.py`, each from four sides), or `--motion` (only the frames of all motions, from three sides).
`icon.py` takes the face in the app's icon: `-- app/icon/face.png`.
`frames.py` also takes `PART/PARTS`: four runs side by side, `0/4` to `3/4`, took three minutes on an M4.
Painted images are drawn as SVG and need `rsvg-convert`.

| Where | What |
|---|---|
| `core/` | tools that know nothing about her: curves, smooth closed surfaces, light grids, meshes with outlines, cloth, materials |
| `head/` | skull and face, hair, hair clip, ears, and what is painted on them |
| `body/` | legs and hands, shoes, overalls, hoodie |
| `rig/` | bones, which bones move which part, poses |
| `marks.py` | notes and lines that are drawn beside her, as in a comic |
| `motion/` | her motions, 30 frames in a second: standing, walking, sitting, waving, and what she does close to the screen (`nudge.py`); `parts.py` and `effects.py` are what they are put together from |

How it stays light: every part is computed on a fine grid, and only the rows and columns that its shape, paint and shadows
need are kept. The shading still uses the normals of the fine surface. `TOLERANCE` in `core/grid.py` sets how far the light
mesh may leave the fine one, for rows and for columns; a larger value gives fewer triangles.

The bare head is the smoothest surface through the guide points at the top of `head/face.py`, once for the front and once
for the profile. To change its shape, move a few points, and look at the head without hair from all sides.

How she bends: `rig/bones.py` holds the joints and `rig/weights.py` one rule for every kind of part. A new part must be added to a
list there, or the build stops. The front of the hoodie has two bones of its own, which `strike()` turns with the legs.
The normals for the shading turn with the bones as well, in the modifier `light`.

How she moves: `motion/acts.py`, `motion/held.py` (in someone's hand) and `motion/walk.py` say where her hips and feet are and how her upper body turns.
`motion/legs.py` bends the legs to match, and stops with an error when a foot is out of reach. `motion/sway.py` lets her hair
trail behind on springs. Every motion starts and ends standing at rest or seated as in `SEAT`, except the three parts of the
walk, which follow each other. Her hair carries over from the motion before. `look()` in `head/` opens and closes her eyes,
and her mouth and brows go with them; the drawings are in `head/eyes.py` and `head/paint.py`.

Colours of cloth and skin are `Swatch` values at the top of each file.
