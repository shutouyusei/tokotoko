#!/bin/sh
# Builds build/Tokotoko.app.
# Usage: app/make.sh [FRAMES]   (the folder that model/frames.py has filled; build/frames if none is named)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
build=$here/../build
frames=$(cd "${1:-$build/frames}" && pwd)

swift build -c release --package-path "$here"

# Put together and signed away from the Desktop: Finder adds data there that signing refuses.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
inside=$work/Tokotoko.app/Contents
mkdir -p "$inside/MacOS" "$inside/Resources"
cp "$here/.build/release/Tokotoko" "$inside/MacOS/"
strip -S "$inside/MacOS/Tokotoko" # notes for debuggers, which name the folders of whoever builds it
cp "$here/Info.plist" "$inside/"
"$here/.build/release/PackFrames" "$frames" "$inside/Resources/frames"

# The icon in all the sizes that the system asks for.
icons=$work/Tokotoko.iconset
mkdir "$icons"
rsvg-convert "$here/icon/icon.svg" -o "$work/icon.png"
for size in 16 32 128 256 512; do
    double=$((size * 2))
    sips -z $size $size "$work/icon.png" --out "$icons/icon_${size}x$size.png" >/dev/null
    sips -z $double $double "$work/icon.png" --out "$icons/icon_${size}x$size@2x.png" >/dev/null
done
iconutil --convert icns "$icons" --output "$inside/Resources/Tokotoko.icns"

xattr -cr "$work/Tokotoko.app"
codesign --force --sign - "$work/Tokotoko.app"

mkdir -p "$build"
rm -rf "$build/Tokotoko.app"
ditto "$work/Tokotoko.app" "$build/Tokotoko.app"
echo "$build/Tokotoko.app"
