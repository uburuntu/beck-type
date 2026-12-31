#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p fonts
for pair in pip/PipOrchard port/PortPicnic; do
    cp "../$pair.ttf" fonts/
    cp "../${pair%/*}/OFL.txt" "fonts/${pair#*/}-OFL.txt"
done
