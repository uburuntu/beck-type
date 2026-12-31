# Crest Kiln · revise four wind arrows

![Crest Kiln weather display with the revised wind arrows](dashboard.png)

A fresh creator worked from the installed guide and a blank grid. The
nine-pixel capitals and figures share stepped shoulders. A diagonal cut
distinguishes zero and a snowflake doubles as a condition icon. Only
the weather symbols, figures and compass labels shown here are covered.
Original trial artwork, pending ownership review in [RIGHTS.txt](RIGHTS.txt).

## Reopen the handoff

From the repository root with the [CLI and Python environment](../)
ready, use a fresh copy. The saved art and font are the initial version.

```sh
cp -R arcade/crest weather
glyphry propose weather weather/arrows.json > arrows.patch
glyphry apply weather weather/colon.patch
glyphry preview weather arrows.patch '❄ 07:35 −12°C ↑→↓←' pending.svg
glyphry apply weather arrows.patch
glyphry proof weather/CrestKiln.ttf '❄ 07:35 −12°C ↑→↓←' result.svg
cmp pending.svg result.svg
```

| After editing the colon | After revising the arrows |
| --- | --- |
| ![Initial arrows](before.svg) | ![New arrows](after.svg) |

The short sample at 16 px checks whether the feathers and points stay
distinct. At that size the narrow notch in the arrowhead is subtle.
The dashboard uses 64 px for directions. Chromium selected Crest Kiln
alone for each direction pair, digits, snowflake and the combined line.

## What failed

The creator painted diamond dots in the studio and prepared four
separate arrow patches. The first CLI rejected their JSON array.
Applying them in order left three changes behind when the last arrow
conflicted with a newer left arrow. The new CLI accepts both that array
and a single proposal from [arrows.json](arrows.json). A second run
showed no changes to either file on conflict. Applying against a compatible
copy changed four drawings, kept the hand-edited colon and preserved
all advances and the 26 other drawings.

Run `python3 arcade/crest/replay.py` to exercise both paths. It also
forces the TTF replacement to fail and checks that the old source
comes back. The checked-in SVGs are rebuilt with `--save`.
