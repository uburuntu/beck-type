#!/bin/sh
# Refresh the named symbols after a Glyphry edit. Keep the accepted source untouched.
set -eu
if [ "$#" != 2 ]; then
    echo "Usage: sh stage.sh MALLOW_PROJECT PORT_PICNIC_PROJECT" >&2
    exit 2
fi
dest=$(dirname "$0")/fonts
mkdir -p "$dest"
tmp=$(mktemp -d "$dest/.stage.XXXXXX")
trap 'rm -f "$tmp"/icons.json "$tmp"/MallowCache.ttf "$tmp"/RIGHTS.txt "$tmp"/PortPicnic.ttf "$tmp"/PortPicnic-OFL.txt; rmdir "$tmp"' EXIT
glyphry icons "$1" > "$tmp/icons.json"
cp "$1/MallowCache.ttf" "$1/RIGHTS.txt" "$2/PortPicnic.ttf" "$tmp/"
cp "$2/OFL.txt" "$tmp/PortPicnic-OFL.txt"
python3 - "$tmp" <<'PY'
import hashlib, json, pathlib, sys
src = pathlib.Path(sys.argv[1])
data = json.loads((src / "icons.json").read_text())
if data["sha256"] != hashlib.sha256((src / "MallowCache.ttf").read_bytes()).hexdigest():
    sys.exit("The font and icon map differ. Run glyphry build on the accepted project before staging.")
PY
mv "$tmp"/* "$dest/"
