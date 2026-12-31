#!/bin/sh
# Makes the films and pictures of the README anew, after her looks, her motions or the desktop have changed.
# (All but settings.webp, the real settings window, and model.webp, pictures from model/render.py.)
# Usage: docs/media/make.sh   (needs build/frames from model/frames.py, rsvg-convert, ImageMagick and img2webp)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$here/../..
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT

# film NAME WIDTH QUALITY: turns the pictures of a film into an endless animation, 15 a second
film() {
    mkdir -p "$work/small/$1"
    magick mogrify -path "$work/small/$1" -resize "$2x" "$work/$1/*.png"
    img2webp -loop 0 -lossy -q "$3" -m 4 -d 67 "$work/small/$1"/*.png -o "$here/$1.webp" >/dev/null
}

rsvg-convert "$here/desktop.svg" -o "$work/desktop.png"
swift build -c release --package-path "$root/app" --product Demo
"$root/app/.build/release/Demo" "$root/build/frames" "$work/desktop.png" "$work"
film visit 1200 80
film pick-up 1000 78

# sprite NAME CROP PICTURE...: the same from her pictures alone, with a clear background
sprite() {
    name=$1 crop=$2
    shift 2
    mkdir -p "$work/sprite/$name"
    count=0
    for picture; do
        count=$((count + 1))
        magick "$root/build/frames/$picture.png" -crop "$crop" +repage -resize x360 \
            "$work/sprite/$name/$(printf %03d $count).png"
    done
    img2webp -loop 0 -lossy -q 82 -m 4 -d 67 "$work/sprite/$name"/*.png -o "$here/$name.webp" >/dev/null
}

# every other picture of a motion
motion() { awk -v name="$1" -v count="$2" 'BEGIN { for (i = 0; i < count; i += 2) printf "%s/0_%03d ", name, i }'; }

# She walks on the spot and turns round once: a new side after every sixth picture.
turn=$(awk 'BEGIN { for (i = 0; i < 96; i += 2) printf "walk/%g_%03d ", int(i / 6) * 22.5, i % 24 }')
# shellcheck disable=SC2046,SC2086  # one word for every picture
{
    sprite turn 420x770+90+0 $turn
    sprite wave 420x770+90+0 $(motion wave 91)
    sprite sit 420x770+90+0 $(motion seated 120)
    sprite peek 700x1283+150+0 $(motion peek 121)
    sprite knock 860x760+70+0 $(motion knock 103)
    sprite beckon 860x760+70+0 $(motion beckon 97)
}
