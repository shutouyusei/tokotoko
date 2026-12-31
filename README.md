<div align="center">

<img src="docs/media/turn.webp" height="220" alt="Mint, a girl with mint-green hair and a yellow hoodie, walking and turning round">

# Tokotoko

**A tiny girl who walks onto your desktop when it is time to stand up.**

macOS 14 or later · Apple silicon · free and open source

<img src="docs/media/visit.webp" width="860" alt="After 25 minutes of work, Mint walks onto the desktop from the right, comes close and peeks into the screen. Five minutes later she waves and walks away.">

</div>

An alarm tells you to take a break, and you click it away. Mint walks over, looks you in the eye, and comes back if you
keep typing.

*Tokotoko* (とことこ) is the Japanese word for the sound of small, quick steps.

## Meet Mint

<table align="center">
<tr align="center">
<td><img src="docs/media/peek.webp" height="230" alt="Mint leans forward and tilts her head"></td>
<td><img src="docs/media/wave.webp" height="230" alt="Mint waves with her eyes closed, smiling"></td>
<td><img src="docs/media/sit.webp" height="230" alt="Mint sits and swings her feet"></td>
</tr>
<tr align="center">
<td><b>She peeks</b><br>when your break begins</td>
<td><b>She waves</b><br>when it is over</td>
<td><b>She sits</b><br>when you double-click her</td>
</tr>
</table>

<table align="center">
<tr align="center">
<td><img src="docs/media/knock.webp" height="200" alt="Mint knocks on the glass, notes rise from her fist, and she tilts her head to listen"></td>
<td><img src="docs/media/beckon.webp" height="200" alt="Mint waves both arms beside her head, smiling, with notes all around"></td>
</tr>
<tr align="center">
<td><b>She knocks on the glass</b><br>to be noticed</td>
<td><b>She waves both arms</b><br>to get you out of your chair</td>
</tr>
</table>

- **She is not in your way.** While you work she is gone. She comes for the break and goes home after it.
- **She does not give up.** Keep working through the break, and about a minute later she is back: she peeks in, knocks on
  the glass, or waves both arms, never the same twice in a row, unless you have told her to sit.
- **Your screen has depth.** She is small in the distance and large up close, as if the desktop were a room behind glass.
- **She weighs next to nothing.** While she is away there is no window and nothing is drawn: 0.0 % CPU on an M4.
  While she is out she takes 5–17 % of one core.
- **She keeps to herself.** No account and no network access. Clicks beside her go to the window behind.

## Pick her up

<div align="center">
<img src="docs/media/pick-up.webp" width="720" alt="The pointer picks Mint up, she dangles with her eyes squeezed shut, lands on a window, and sits down there">
</div>

| | |
|---|---|
| **Drag** | Lifts her off the ground, where she dangles like a kitten and paddles her feet. Let go, and she lands on her feet and walks on from there |
| **Double-click** | She sits down and stays, or gets up again |
| **Walking figure in the menu bar** | Time left, *Take a Break Now*, settings; while she is out also *Wave*, *Come and Peek* and *Sit Down* |

While her face is close to the screen she cannot be picked up: clicks go through her, so that you can go on working.

## Choose when she comes

<div align="center">
<img src="docs/media/settings.webp" width="720" alt="The settings: when she comes, minutes of work and rest, and her size">
</div>

| Setting | What she does |
|---|---|
| **Timer** | Comes for every break: 5 minutes after 25 of work. Work can be 5 to 120 minutes long, a break 1 to 30 |
| **Always** | Strolls about in the distance while you work, and comes close when your hands rest for two minutes. No break timer |
| **Off** | Stays at home |

## Install

1. Download `Tokotoko.zip` from the [latest release](../../releases/latest) (about 325 MB: she is made of 1250 pictures),
   unpack it, and move the app to your Applications folder.
2. Open it. macOS will refuse the first time, because the app is not notarised by Apple.
3. Go to **System Settings → Privacy & Security**, scroll down, and choose **Open Anyway**. This is needed only once.

The first time, Mint walks in at once, waves, and stays for about a minute, and the settings open. From then on she comes
after every 25 minutes of work. Look for the walking figure in the menu bar: **Take a Break Now** brings her at any time.

Tokotoko also opens at login from then on. To change that, switch off **Open at login** under **Settings → General**.

## Build it yourself

Everything is made from the code in this repository, Mint included. You need the Command Line Tools,
[Blender 5.2](https://www.blender.org/download/) and `rsvg-convert` (`brew install librsvg`). Xcode is not needed.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
    --python model/frames.py -- build/frames   # draws her 1250 pictures; this takes a while
app/make.sh                                    # makes build/Tokotoko.app
open build/Tokotoko.app
```

## How it works

<div align="center">
<img src="docs/media/model.webp" width="780" alt="The 3D model of Mint from six sides">
</div>

Mint is a 3D model written in Python: her hair, clothes, bones and motions are all code that runs in Blender.
Nothing is rendered in 3D on your Mac. Blender draws every motion beforehand, and the walk from 16 directions;
the app, written in Swift, only picks the right picture and puts it in the right place.

| Folder | What is inside |
|---|---|
| [`app/`](app/README.md) | The app: Swift, no dependencies |
| [`model/`](model/README.md) | Mint: her model and her motions |
| [`docs/design/`](docs/design/) | The drawings that Mint was modelled on |

The films on this page are not screen recordings. They show the app's own pictures and movements on a desktop
that was drawn for them; [`docs/media/make.sh`](docs/media/make.sh) makes them.

## Good to know

- With several displays, she walks only on the main one.
- Bringing your own character is planned. For now there is only Mint.

## Licence

- **Code** in `app/` and `model/`: [MIT](LICENSE).
- **Mint**, which means her looks, the pictures and the 3D model that the code makes of her, and the images in `docs/` and
  `app/icon/`: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use her and change her as you like, and say where she is from.

The first drawings of her were made with Google Gemini; the model follows them.
