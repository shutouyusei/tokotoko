# Tokotoko, the app

```sh
app/make.sh   # builds build/Tokotoko.app from build/frames, which model/frames.py fills
app/test.sh   # runs the tests

# for a release, without the notes that Finder leaves on files
ditto -c -k --norsrc --noextattr --keepParent build/Tokotoko.app build/Tokotoko.zip
```

Needs macOS 14, the Command Line Tools and `rsvg-convert`; Xcode is not needed.

| Part | What it does |
|---|---|
| `Sources/Life/` | Her life without a screen or a clock, so that it can be tested |
| – `Ground` | A level floor in front, a slope behind it. Turns places into points on the screen and back |
| – `Walker`, `Clip` | Her body: where she is, and how one motion leads to the next |
| – `Hand` | Someone's hand that lifts her: keeps the same part of her under the pointer |
| – `Picture` | Which pictures there are, and their files |
| – `Mind` | Her will in four moods: introducing herself, keeping company, calling for a rest, and saying goodbye |
| – `Rhythm` | Work and rest by turns |
| `Sources/Frames/` | A picture and how it is packed: quick to unpack rather than small |
| `Sources/PackFrames/` | Packs the pictures when the app is built |
| `icon/` | The icon: a drawing with her face in it, which `model/icon.py` takes. The background colours are in `icon.svg` |
| `Sources/Demo/` | Takes the pictures for the films of the main README; see `docs/media/make.sh` |
| `Sources/Tokotoko/` | The app itself |
| – `Settings`, `Keeper` | What the user chose, and who sees to it: calls her and sends her home |
| – `LoginItem` | Has the app open at login, from the first start on |
| – `Companion` | Brings her onto the screen: runs the clock and draws her |
| – `Stage`, `Figure`, `FrameStore` | The clear window and its mouse, her picture and shadow, the pictures in memory |
| – `Menu` | The menu in the menu bar: what is wanted often |
| – `SettingsWindow`, `SettingsPanes` | The settings; opening the app once more shows them as well |

While she is away there is no window and no display clock, only a look at the time every five seconds.
