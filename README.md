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

- **She is not in your way.** While you work she is gone. She comes for the break and goes home after it.
- **She does not give up.** Keep working through the break, and about a minute later she peeks in again,
  unless you have told her to sit.
- **Your screen has depth.** She is small in the distance and large up close, as if the desktop were a room behind glass.
- **She weighs next to nothing.** While she is away there is no window and nothing is drawn: 0.0 % CPU on an M4.
  While she is out she takes 5–17 % of one core.
- **She keeps to herself.** No account and no network access. Clicks beside her go to the window behind.

## Pick her up

<div align="center">
<img src="docs/media/pick-up.webp" width="720" alt="The pointer picks Mint up, puts her on a window, and she sits down there">
</div>

| | |
|---|---|
| **Drag** | Puts her anywhere on the screen. She walks on from there |
| **Double-click** | She sits down and stays, or gets up again |
| **Walking figure in the menu bar** | Time left, a break right now, settings; while she is out also a wave, a peek and a seat |

While her face is close to the screen she cannot be picked up: clicks go through her, so that you can go on working.

## Choose when she comes

<div align="center">
<img src="docs/media/settings.webp" width="720" alt="The settings: when she comes, minutes of work and rest, and her size">
</div>

| Setting | What she does |
|---|---|
| **Timer** (タイマー) | Comes for every break: after 25 minutes of work for 5 of rest. Work can be 5 to 120 minutes, rest 1 to 30 |
| **Always** (いつもいる) | Strolls about in the distance while you work, and peeks in when your hands rest for two minutes. No break timer |
| **Off** (オフ) | Stays at home |

The menus are in Japanese for now. These are the ones you will need:

| In the menu | Meaning |
|---|---|
| いま休憩する / 作業に戻る | Take a break now / Back to work |
| 座らせる / 歩かせる (while she is out) | Sit down / Walk |
| 手を振る / のぞきに来る (while she is out) | Wave / Come and peek |
| 出方 | When she comes: timer, always, off |
| 設定… / Tokotokoを終了 | Settings… / Quit |

## Install

1. Download `Tokotoko.zip` from the [latest release](../../releases/latest) (about 330 MB: she is made of 971 pictures),
   unpack it, and move the app to your Applications folder.
2. Open it. macOS will refuse the first time, because the app is not notarised by Apple.
3. Go to **System Settings → Privacy & Security**, scroll down, and choose **Open Anyway**. This is needed only once.

A walking figure appears in the menu bar, and Mint comes after 25 minutes.
To meet her at once, choose **いま休憩する** (take a break now) in the menu.

## Build it yourself

Everything is made from the code in this repository, Mint included. You need the Command Line Tools,
[Blender 5.2](https://www.blender.org/download/) and `rsvg-convert` (`brew install librsvg`). Xcode is not needed.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
    --python model/frames.py -- build/frames   # draws her 971 pictures; this takes a while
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
| [`docs/`](docs/) | Notes on requirements, tasks and design (in Japanese) |

The films on this page are not screen recordings. They show the app's own pictures and movements on a desktop
that was drawn for them; [`docs/media/make.sh`](docs/media/make.sh) makes them.

## Good to know

- With several displays, she walks only on the main one.
- Bringing your own character is planned. For now there is only Mint.

## Licence

- **Code**, all of `app/` and `model/`: [MIT](LICENSE).
- **Mint**, which means her looks, the pictures and the 3D model that the code makes of her, and the images in `docs/`:
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use her and change her as you like, and say where she is from.

The first drawings of her were made with Google Gemini; the model follows them.
