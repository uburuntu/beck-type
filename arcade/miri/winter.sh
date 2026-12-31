#!/usr/bin/env bash
# Start with just the one Puffin Pocket handoff.
set -euo pipefail
source_file="$(realpath "${1:?supply a Puffin Pocket handoff}")"
out=${2:?choose a new directory}
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/type"
umask 077
mkdir "$out"
cd "$out"
mkdir check
glyphry unpack "$source_file" font >incoming.json
cmp font/RIGHTS.txt "$here/RIGHTS.txt"
cp font/RIGHTS.txt .
cp "$src"/{labels.json,trap.json,scene.svg.in,proof.html.in} .
glyphry sheet font >report.json
glyphry redraw font --sheet before.svg
cmp before.svg font/art/sheet.svg
python3 -B "$src/snow.py"

# Control. The same drawing board without the rest of the project.
glyphry init check/sheet "Puffin Pocket" --outline --empty --page -120 870 --space 247 --cap-height 685
glyphry propose check/sheet --sheet before.svg --cutout white --tabular 0123456789 >check/control.patch
glyphry apply check/sheet check/control.patch

# One shared part changes in ten drawings. Its neighbor on j stays independent.
cp -R font winter
if glyphry propose winter --sheet check/j-conflict.svg --from before.svg >check/unwanted.patch 2>check/rejected.json; then
  echo "The alternate sheet silently overwrote the star" >&2
  exit 1
fi
grep -q 'conflict' check/rejected.json
glyphry propose winter --sheet snow.svg --from before.svg >winter.patch
glyphry preview winter winter.patch --fonts trial >check/preview.json
glyphry clearance winter winter.patch --samples labels.json --proof check/gaps.svg >check/clearance.json
glyphry apply winter winter.patch
glyphry pack winter Winter.html
glyphry unpack Winter.html returned
glyphry build returned
python3 -B "$src/verify.py"
python3 -B "$src/compose.py"
