#!/bin/sh
# Runs the tests; the Command Line Tools need to be told where Swift Testing is.
set -eu
tools=$(xcode-select -p)/Library/Developer
exec swift test --package-path "$(dirname "$0")" \
    -Xswiftc -F -Xswiftc "$tools/Frameworks" \
    -Xlinker -F -Xlinker "$tools/Frameworks" \
    -Xlinker -rpath -Xlinker "$tools/Frameworks" -Xlinker -rpath -Xlinker "$tools/usr/lib"
