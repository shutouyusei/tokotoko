#!/bin/sh
# Builds build/Tokotoko.app.
# Usage: app/make.sh FRAMES   (a folder with clips.js and MOTION/SIDE_FRAME.webp, rendered from model/)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
frames=$(cd "${1:?folder with the rendered frames}" && pwd)
build=$here/../build

swift build -c release --package-path "$here"

# Put together and signed away from the Desktop: Finder adds data there that signing refuses.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
inside=$work/Tokotoko.app/Contents
mkdir -p "$inside/MacOS" "$inside/Resources/frames"
cp "$here/.build/release/Tokotoko" "$inside/MacOS/"
cp "$here/Info.plist" "$inside/"
sed -e 's/^const CLIPS=//' -e 's/;[[:space:]]*$//' "$frames/clips.js" > "$inside/Resources/frames/clips.json"
(
    cd "$frames"  # only the walk is shown from all sides
    "$here/.build/release/PackFrames" . "$inside/Resources/frames" \
        walk/*.webp idle/0_*.webp seated/0_*.webp peek/0_*.webp wave/0_*.webp \
        walk_start/0_*.webp walk_stop/0_*.webp sit_down/0_*.webp stand_up/0_*.webp
)
xattr -cr "$work/Tokotoko.app"
codesign --force --sign - "$work/Tokotoko.app"

mkdir -p "$build"
rm -rf "$build/Tokotoko.app"
ditto "$work/Tokotoko.app" "$build/Tokotoko.app"
echo "$build/Tokotoko.app"
