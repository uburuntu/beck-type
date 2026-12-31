#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh stage.sh
mkdir -p captures
for size in 480x288 960x576; do
    godot --audio-driver Dummy --resolution "$size" -- --check
done
python3 pixels.py
