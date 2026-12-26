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
cp "$here/Info.plist" "$inside/"
"$here/.build/release/PackFrames" "$frames" "$inside/Resources/frames"
xattr -cr "$work/Tokotoko.app"
codesign --force --sign - "$work/Tokotoko.app"

mkdir -p "$build"
rm -rf "$build/Tokotoko.app"
ditto "$work/Tokotoko.app" "$build/Tokotoko.app"
echo "$build/Tokotoko.app"
