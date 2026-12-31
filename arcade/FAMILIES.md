# Give the game a second style

[![Pine Post gameplay with a letter for Pip Willow](post/desktop.png)](post/)

Look at the recipient and the street address. **Pip Willow** uses Bold.
**Moss Lane 2** uses Regular. The creator's first two exports had the
same internal name. A web page could choose them using two URLs, but
Chromium on Linux selected the heavy drawing for both styles by family
name. With the new exports, the two paths agree.

## Compare drawings without a compiler

From the repository root, use the [arcade setup](README.md). The built
CLI can show the source lettering in a terminal without Python.

```sh
glyphry show arcade/post/fonts 'Pine Post 02'
glyphry show arcade/rally/fonts 'ПИТ-СТОП'
```

Each terminal row represents two rows of pixels. Both Berry Rally cuts
advance 60 cells. The italic reaches one cell farther to the right.
Allow room past the advance for the last stroke. [See the pit
sign](rally/) at play size and on a [phone](rally/phone.png).

## Review one change across two styles

Use a fresh copy. The [first drawings](post/early.json) make a convenient
comparison with the current project. The file lists just the affected
letters in Regular and Bold, plus the 2 in Bold only.

```sh
work=$(mktemp -d)
cp -R arcade/post/fonts "$work/game"
cp arcade/post/early.json "$work/changes.json"
cd "$work"
glyphry build game
glyphry propose game changes.json > first.patch
glyphry preview game first.patch 'Pine Post 02 / Роса' first.svg --language ru
```

Open `first.svg`. Check both styles at 16, 32 and 64 px. Read the
`targets` under each style in the report. Check that Cyrillic Р follows
Latin P. Leave out either `"Р": "P"` in the changes file and propose
again to see the protection for unmentioned letters.

To keep the first version, apply the reviewed proposal in the copy.

```sh
glyphry apply game first.patch
glyphry build game
cd -
```

The `directory` in the report is relative to the project. The folder
contains `Sprigpost-Regular.ttf`, `Sprigpost-Bold.ttf`, `family.css`
and the notice. The CSS uses sibling URLs. Link the stylesheet and use
`font-family: "Sprigpost"` with `font-weight: 400` or `700`. Set
`font-synthesis: none` to check the actual faces.

Rebuilding uses an identical export if all its files still match. A
changed design gets a new directory. The previous export stays intact.
If a creator edited a generated file, move the edited folder aside before
rebuilding. The editable source for the entire family is `family.json`.
When that file or `project.json` changes, start a fresh proposal. The
SDK checks all the cuts and prepares the whole export before replacing
the source. An interruption can leave an extra complete export in `dist`.

## Start another family

```sh
glyphry init game 'Sky Pier' --styles Regular,Bold,Italic,BoldItalic
glyphry init --help
```

Include Regular and at least one of the other three styles. The generated
`changes.json` has an original A in every selected cut. Try the steps
in the new project's README. Count rows from one. Row 12 (index 11)
is the last row above the baseline. Draw the actual strokes for each style in its own `art` map. Each tile
has 16 equal rows. The baseline follows row 12. A link always stays
inside its style. A change to just one existing tile can name only that
style. When adding a character supply it across the family.

| Setting in a style | Meaning |
| --- | --- |
| `"slope": [1,3]` | The drawing leans one cell right for three cells up. This sets the angle and caret. Use only for italic cuts. |
| `"match_advances": "Regular"` | Use the Regular advance for each character, including space. The donor needs independent metrics. |
| `"spacing": {"1": [7,-1]}` | Set a seven-cell advance and shift the drawing one cell left. Other drawings keep their usual width plus one. |

Choose one spacing method per style. The SDK checks the left and right
edges of each row across all adjacent pairs. It rejects crossing ink.
It allows slanted strokes to occupy the same columns in different rows.
Check the resulting gaps visually. A redraw retains the original row
width. A spacing change can move that ink and change the advance.

### Propose spacing with the drawing

To adjust a digit in an independently spaced style, save this example as
`fit.json` next to the project. Use the key for the actual style and an
existing character. The pair means “advance seven cells and move the ink
one cell left.” Keep tabular digit advances equal within each style.

```json
{"Italic": {"spacing": {"1": [7, -1]}}}
```

```sh
glyphry propose . fit.json > fit.patch
glyphry preview . fit.patch "11 10" fit.svg
```

Review both neighboring letters and the `targets` in every style. A style
that borrows advances follows the new width and keeps its own ink origin.
Apply once with `glyphry apply . fit.patch` if the result looks right.

For a new glyph, nest the drawing map under `art` next to `spacing` in
the same proposal. A style without spacing changes can still use the
bare drawing map. To remove an existing override, propose
`{"Italic":{"spacing":{"1":null}}}`. Unrelated spacing entries retain
their original spelling and formatting. Rust callers constructing
`family::Proposal` directly can use `spacing: Default::default()` for
drawing-only patches.

Set `required` and `tabular` in `project.json`. Each cut must cover the
same characters and keep advances equal within its own tabular set.
Sprigpost digits advance seven cells in Regular and eight in Bold. Berry
Rally uses the same advances across styles. These are private drafts.
Check ownership, names and license terms before distributing.

## Reproduce both creator trials

With the locked Python dependencies and a local debug build, run

```sh
python3 arcade/families.py
```

[Replay](families.py) restores the early drawings in a temporary copy,
revises both styles, then changes only Bold 2. It compares exported
outlines and metrics, rejects stale input and incomplete changes,
protects hand-edited CSS and measures all 10,000 timer values per cut.
Add `--chromium /usr/bin/chromium` with Playwright and Fontconfig
available to test both an isolated local font directory and the actual
exported stylesheet. These checks exercised Linux. Windows and macOS
font menus remain untested.
