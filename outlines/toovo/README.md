# Moon Café

[![A sleepy crescent curled around a hot drink above TOOVO and ТООВО](sign.png)](sign.html.in)

The two O forms share a sparkle and a deliberate join. The new T should
stop just short of that sparkle. Only the Latin pair needs to move.

## Locate the contact

From this folder, measure the existing [lettering](project/) and open
an offline editor. Work on a copy if you plan to apply an edit.

```sh
glyphry clearance project --samples labels.json --proof first.svg
glyphry spacing project --samples labels.json pairs.html
```

[![An exclamation point on TO, a chain on OO and a close-up of the overlap](before.png)](fitted.png)

Select **TO**. Try −142, then −89. The lens shows the nearest edges
of the compiled curves. A single dot marks a contact or shared ink.
Switch to **OO** and open it to see the broken join warning. Undo that
change and save the TO adjustment with **Review edits**.

| Latin TO | Distance in font units | At 24 px |
| --- | ---: | ---: |
| −164 | Overlap | Overlap |
| −142 | 2.85 | 0.07 px |
| −89 | 46.09 | 1.11 px |

The last pair still has 47 units of horizontal overlap between its
bounding boxes. This is a diagonal gap. Check it again at the size
you will use. Screen pixels, shadows and paint can affect the result.

## Check the patch

Use the saved file in place of `fit.json`, or recreate it like this.

```sh
printf '%s\n' '{"TO":-89}' > values.json
glyphry kern project values.json > fit.json
glyphry clearance project fit.json --samples labels.json --proof detail.svg
glyphry preview project fit.json --fonts trial
```

![The first T gains space, both joined O pairs and the Cyrillic heading keep their fit](gap.svg)

[Labels](labels.json) request a 40-unit minimum and name the intentional
joins. Open either join and the report marks it as `opened_join`.
The browser estimates editable pairs. The Rust check reads the shaped
positions of the compiled font, including tabular characters and
overhanging ink from more distant letters. It reports all flagged
occurrences. The SVG highlights one detail per label. Concerns are
advisory. The editor separately blocks downloads for moved, guarded
score digits. The font and labels are embedded in the editor, while
only pair edits and the source fingerprint leave in the patch.

Run `python3 outlines/toovo/replay.py --proofs shots` at the repository
root with Glyphry, Playwright and Chromium installed. The [browser
replay](replay.py) verifies the [320 px editor](phone.png), the patch,
the original seven mappings, the fixed Cyrillic label and the new
sign width. The sign, curves and measurements came from an agent trial.
The lettering is a [private draft](project/RIGHTS.txt).
