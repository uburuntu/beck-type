#!/usr/bin/env bash
# Pass a new output directory. The working copy of the project lives in font/.
set -euo pipefail
out=${1:?usage: bash arcade/puffin/replay.sh NEW_DIRECTORY}
src="$(cd "$(dirname "$0")/src" && pwd)"
umask 077
mkdir "$out"
cd "$out"
glyphry doctor >toolchain.json
glyphry init font "Puffin Pocket" --outline --empty --page -120 870 --space 247 --cap-height 685
cp font/RIGHTS.txt .
python3 "$src/puffin.py" 01-original.svg
python3 "$src/adjust.py" fit.json
cp "$src/samples.json" samples.json
cp "$src/j-hand.svg" 02-hand.svg
python3 "$src/puffin.py" 03-polished.svg --revision
python3 "$src/puffin.py" 04-quotes.svg --revision --quotes

echo 'Check the page and fit the first 135 drawings'
glyphry board font 01-original.svg --cutout white --proof board.html >board.json
glyphry propose font --sheet 01-original.svg --cutout white --tabular 0123456789 --kern fit.json >01.patch
glyphry preview font 01.patch --fonts original >01-preview.json
glyphry apply font 01.patch >01-approved.json
cmp original/PuffinPocket.ttf font/PuffinPocket.ttf

echo 'Cut a star over j'
glyphry redraw font j 02-before.svg >02-index.json
glyphry propose font j 02-hand.svg >02.patch
glyphry preview font 02.patch --fonts hand >02-preview.json
glyphry apply font 02.patch >02-approved.json
cmp hand/PuffinPocket.ttf font/PuffinPocket.ttf

echo 'Polish the shared buttons without changing j'
glyphry redraw font --sheet 03-before.svg >03-index.json
cmp 03-before.svg 01-original.svg
glyphry propose font --sheet 03-polished.svg --from 03-before.svg >03.patch
glyphry sheet font 03.patch --samples samples.json --proof review.html >revisions.json
glyphry apply font 03.patch >03-approved.json
glyphry build font >03-rebuilt.json
glyphry compare original/PuffinPocket.ttf hand/PuffinPocket.ttf >j-change.json || test "$?" = 1
glyphry compare hand/PuffinPocket.ttf font/PuffinPocket.ttf >button-change.json || test "$?" = 1
glyphry compare-text hand/PuffinPocket.ttf font/PuffinPocket.ttf --samples samples.json >shaping.json
glyphry clearance font --kerned --min-gap 26 >adjusted.json
glyphry clearance font --all-pairs --min-gap 26 >all.json

echo 'Fit four additional pairs, including one beside a fixed-width digit'
printf '%s\n' '{"тт":5,"fT":5}' >extra.json
glyphry propose font --sheet 04-quotes.svg --from 03-polished.svg --kern extra.json >04.patch
glyphry clearance font 04.patch --all-pairs --min-gap 26 --proof four.svg >four.json
glyphry preview font 04.patch --fonts final >04-preview.json
glyphry compare font/PuffinPocket.ttf final/PuffinPocket.ttf >quote-change.json || test "$?" = 1
glyphry apply font 04.patch >04-approved.json
glyphry build font >rebuilt.json
cmp final/PuffinPocket.ttf font/PuffinPocket.ttf
glyphry clearance font --samples samples.json --proof fit.svg >fit-report.json
glyphry redraw font j j-final.svg >j-final.json
cmp 02-hand.svg j-final.svg
glyphry proof final/PuffinPocket.ttf "Puffin Pocket & Ёжка Жужжай" proof.svg >proof.json
python3 "$src/verify.py" .
python3 "$src/assemble.py" .
echo "Puffin Pocket is ready in $out/index.html"
