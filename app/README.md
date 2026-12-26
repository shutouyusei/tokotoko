# Tokotoko, the app

A prototype: the character of `model/` walks over the desktop of the main screen.

```sh
app/make.sh FRAMES   # builds build/Tokotoko.app; FRAMES is a folder with the rendered motions
open build/Tokotoko.app
app/test.sh          # tests of Sources/Life and Sources/Frames
```

Needs macOS 14 and the Command Line Tools; Xcode is not needed.

| Part | What it does |
|---|---|
| `Sources/Life/Ground.swift` | The ground: a level floor in front, a slope behind it. Turns places into points on the screen and back |
| `Sources/Life/Walker.swift` | Her body: where she is, and how one motion leads to the next |
| `Sources/Life/Mind.swift` | Her will in three moods: keeping company, calling for a rest, and saying goodbye |
| `Sources/Life/Rhythm.swift` | Work and rest by turns |
| `Sources/Life/Clip.swift` | The list of motions and what the model says about their frames |
| `Sources/Frames/` | A picture and how it is packed: quick to unpack rather than small |
| `Sources/PackFrames/` | Packs the rendered pictures when the app is built |
| `Sources/Tokotoko/` | The clear window over the screen, the pictures, the mouse, the menu and the settings |

`Keeper.swift` decides when she is there: when it is time to rest (the usual setting), always, or never.
While she is away there is no window and no display clock, only a look at the time every five seconds.

She is shown as pictures rendered beforehand. Whether they are replaced by the 3D model itself is still open.
