#!/usr/bin/env bash
# The inputs are a previous artist's handoff and an unused directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$(realpath "${1:?supply the Puffin Pocket HTML}")
out=${2:?choose a new directory}
umask 077
mkdir "$out"
cd "$out"
glyphry unpack "$kit" base >incoming.json
cp -R base ua
cp "$here/labels.json" .
glyphry redraw ua --sheet before.svg
python3 -B "$here/extend.py" before.svg uk.svg
glyphry propose ua --sheet uk.svg --from before.svg >drawings.patch
glyphry optical ua --review drawings.patch --inherit "$here/sides.json" --min-gap 26 \
  --samples labels.json --proof spacing.png --patch edit.patch >inheritance.json
glyphry sheet ua edit.patch --samples labels.json --proof names.html >review.json
glyphry preview ua edit.patch --fonts trial >trial.json
glyphry apply ua edit.patch >accepted.json
cmp trial/PuffinPocket.ttf ua/PuffinPocket.ttf
cmp base/art/u006A.svg ua/art/u006A.svg
glyphry pack ua Karpaty.html >packed.json
glyphry unpack Karpaty.html returned >restored.json
diff -qr ua returned
python3 -B "$here/verify_font.py" "$(command -v glyphry)" base returned labels.json proof
python3 -B "$here/proof.py" returned/PuffinPocket.ttf returned/RIGHTS.txt proof
python3 -B "$here/build_game.py" returned/PuffinPocket.ttf returned/RIGHTS.txt game
