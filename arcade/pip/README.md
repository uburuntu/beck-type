# Pip Orchard

A stout orchard sign for a small game screen. Look at the cut shoulders in
`Poppy` and `Олег`. Two steps at the top left, one at the right, then the
opposite below. The bowls tilt like a seed while the stems stay upright.
The last two pixels on the right of `А` make a little foot. Try the heart
and star as inventory tokens.

## Redraw a tile

Open [art.json](art.json) and find a character. Paint with `#`, erase with
`.`. Keep each row the same length. Row 12 sits on the baseline, counting
from 1. Rows 13–16 are for tails. Capitals generally begin on row 4 and
lowercase on row 6. Leave rows 1–3 available for marks such as the two
square berries on Ё. The compiler adds one blank column after each tile.

A string such as `"О": "O"` shares the Latin drawing with the Russian letter.
To make the Russian form independent, copy the array from O over the
string value, then edit it. The project has separate text mappings either
way. Check the result in both languages after editing shared artwork.

Each figure fills an eight-column tile, including the long foot of 1.
Six digits advance 54 pixels at 16 px. Check the score at 16 and 32 px
with letter spacing set to zero. The original zero is more rectangular
than O but at native size the difference can be hard to spot. The
[alternate drawing](alt.json) adds a two-by-two seed inside the counter.
Use it as the entire value of `"0"` for stronger separation. Compare
`O0О 1Il 105080` and confirm the other digits and punctuation stay put.

## Scope and provenance

The 168 tiles cover printable ASCII, the Russian alphabet, «», – — … ♥ ★.
Use precomposed ё or a shaping engine that composes е and the diaeresis.
There are no separate combining mark drawings. Test other languages before
relying on them. This is a display face. In the native grid proof, the
one-pixel openings in е and в and the gap between the legs of ж are tight.
For extended labels start at 32 px.

All tiles were drawn from an empty grid by a Codex agent for this project.
No source font or tracing was used. [OFL.txt](OFL.txt) is a proposed font
notice using the standard SIL Open Font License 1.1 text from the repository's
vendor/inter/OFL.txt. The project owner should confirm attribution, rights
and the proposed license before distributing this original face.

## Add or revise through the CLI

With the [CLI installed](../README.md), run these inside a project copy.

```sh
glyphry propose . 0 alt.json > seed.patch
glyphry apply . seed.patch
glyphry inspect PipOrchard.ttf 'O0О 105080'
```

For a new token such as ♦ (U+2666), draw sixteen rows in a JSON array like alt.json.
Use `glyphry propose . ♦ leaf.json > leaf.patch` followed by
`glyphry apply . leaf.patch`. This updates art.json and the font.
Use a fresh patch file outside your original sources. For visual review,
copy the arcade folder and reopen its index.html after rebuilding.

## Weight review

The [three-size comparison](../proof/weight.png) shows the first drawings
above and the trial below. In the initial M and W, the one-pixel center
looked weak beside the two-pixel stems. The wider centers in the lower
trial keep the stroke weight steadier. The final M, Cyrillic М and W
therefore use one more column each. Lowercase ж lost two pixels on
each side to separate the strokes at 16 px. The lighter upper arms of
capital Ж looked too thin, so the final face retains the first capital.
