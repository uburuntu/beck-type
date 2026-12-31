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

## Draw together in Studio

Open an existing family in a browser or start with the example A. These
commands create a private family with four styles and one pending letter.

```sh
glyphry init lamp "Sugar Lamp" --styles Regular,Bold,Italic,BoldItalic
cd lamp
glyphry propose . changes.json > first.patch
glyphry studio . first.patch studio.html
```

Open the HTML locally. Switch between **Regular**, **Bold**, **Italic**
and **Bold Italic** to see the same letter in each style. Drag over
cells to paint or erase. Arrow keys and Space also work in the grid.
Each style and letter has its own Undo. Reset restores the state you
opened, including any proposal. For an existing project without a pending
edit, start with `glyphry studio . studio.html`.

- **Draw a new symbol.** Enter one character, set the blank grid width and
  choose **Open**. Complete each style. **Copy from** gives a blank style
  a separate copy you can refine. Select **Also copy spacing** to take
  the advance and shift with it. Matched styles follow their donor.
  Copying creates no link.
- **Fit the spacing.** Red marks the baseline. The blue guides show the
  start and end of the advance. A negative side bearing means ink extends
  beyond a guide. **Shift** moves the drawing. **Default** removes manual
  spacing. Adjust matched widths in the donor style.
- **Compare the results.** Enter a line under **Live lettering** and
  inspect it across the styles. The grid preview places letters using
  their advances and shifts. Use the shaped proof and the actual font
  in your project to judge the final result.
- **Pause mid-drawing.** Choose **Save draft** before closing the page.
  You can save with one style still blank. Reopen the same HTML and
  choose **Resume** to restore the grid, spacing, active style, sample,
  preview size and Undo history. Keep the `.draft.json` private.
  A new page works with the same source files and starting proposal.
  Only a reviewed patch goes to `glyphry apply`.
- **Review edits.** Check which style and Unicode character each change
  touches. A linked letter follows its donor. Choose **Detach and keep
  original** to give it its own drawing. Confirm the shared changes to
  download a patch. Missing cuts, crossed ink and mismatched tabular
  advances block a complete family patch.

Move the downloaded `reviewed.patch` into the project directory.
A page without an initial proposal downloads `family.patch` instead.

```sh
glyphry preview . reviewed.patch "A AA" try.svg
glyphry apply . reviewed.patch
```

Review the SVG before applying. Each patch pins both project files.
If either has changed, regenerate the page and repeat the edit. Each
HTML snapshot includes unpublished artwork. Keep it private.

[Replay the four-style browser test](family_studio_test.py) with
`python3 arcade/family_studio_test.py` from the repository root with
Playwright, Chromium and FontTools available. It checks live pixels, the
downloaded proposals, preview and export hashes, untouched styles,
coverage, spacing and a stale revision. Run
`python3 arcade/studio_draft_test.py` to [resume an owl on a phone](studio_draft_test.py)
and check the resulting fonts. For a full editable project, open the
[Sugar Lamp menu and its Studio revision](lamp/).

[![Editing the R in Sugar Lamp while comparing four styles](lamp/studio.png)](lamp/)

## Update related styles

When the [Berry Rally](rally/) artist redrew **O** in Regular, Italic
needed the same change on a slant. The artist had already given the
slanted **T** its own diagonal. Its drawing needed to stay independent.
Four of the original hand cuts looked exactly like automatic drawings
at one point. Only the artist knew which should keep following Regular.

Try the [artist’s rule](rally/cuts.json) and [three changes](rally/changes.json)
in a copy. Open the SVG and read the per-style report before applying.

```sh
work=$(mktemp -d)
cp -R arcade/rally/fonts "$work/sign"
glyphry derive "$work/sign" arcade/rally/cuts.json arcade/rally/changes.json > "$work/next.patch"
glyphry preview "$work/sign" "$work/next.patch" 'PIT-STOP / ПИТ-СТОП 07' "$work/next.svg"
glyphry apply "$work/sign" "$work/next.patch"
```

The `derivation` report for Italic lists **O** under `derived` and
Cyrillic **О** under `links`. **7** is a new local drawing. The unchanged
**T** and Cyrillic **Т** appear under `preserved` for an independent check.
Review advances separately in the ordinary style reports. The
[replay](rally/replay.py) restores upright T on the next pass and checks
that the entire Italic file stays byte-identical.

### See the related cuts while drawing

[![Three versions of a bee in Studio](comb/studio.png)](comb/)

For an accepted family open its checked rules directly. If you already
have a patch from `derive`, open the patch instead. It carries the rules.

```sh
glyphry studio arcade/comb/fonts --cuts arcade/comb/cuts.json bee.html
```

Enter **U+E071** in the letter field and choose **Open**. The [Comb Club
loading sign](comb/) keeps its bee there. In **Live lettering** type
**РОЙ / SWARM** followed by a space and choose **Insert U+E071**.
Studio shows `[U+E071]` in the input. The live preview draws the bee.
Use the actual character in a game.

1. In Regular change one cell of the wing. Watch Bold and Italic change
   with it. Review the three drawings together.
2. Touch up the bee in Italic. It will now keep its own drawing when
   Regular changes. **Undo** or **Reset** in Italic makes it follow
   Regular again.
3. Under **Review edits** confirm the changes. If a drawing has become
   independent, download the updated `cuts.json` and save it alongside
   the patch. Keep the old rules until you accept the edit. If you
   detached the last drawing, retire the old rules.
4. Preview and apply `family.patch` in a copy. On the next pass, open
   that copy with the updated rules. The CLI checks that every tracked
   drawing still matches. A patch from a previously opened proposal is
   called `reviewed.patch`.

[Replay the two Studio trials](derive_studio_test.py) with
`python3 arcade/derive_studio_test.py`. In Berry Rally, edit Regular
**O**, give Italic **O** its own drawing, then revise Regular again.
Both local Cyrillic links survive. The corrected Italic file stays
byte-identical. In Comb Club, compare the bee buttons with the source
ink in all three styles.

### Write a rule

Give each related style one source and an explicit list of characters
to follow. A new cut can include linked characters, hand drawings and
derived drawings in any combination.

```json
{
  "Bold": { "from": "Regular", "track": "EO", "embolden": 1 },
  "Italic": {
    "from": "Regular",
    "track": "EOT",
    "offsets": [2,2,2,2,2,2,1,1,1,0,0,0,0,0,0,0]
  },
  "BoldItalic": {
    "from": "Bold",
    "track": "EOT",
    "offsets": [2,2,2,2,2,2,1,1,1,0,0,0,0,0,0,0]
  }
}
```

For these rules, supply Regular **EOT** and a hand-cut Bold **T** in
your first changes file. Bold Italic takes its **T** from that hand
drawing. Include all new same-style links such as `"О": "O"` in every
style that should share the drawing. On later edits, `derive` includes
existing links whose ink will change. Review these in the patch.

- **Track** includes the exact characters whose drawings should come
  from the named source style. Enter a space literally if it should
  follow too. Omit all local links and hand cuts. Changing an existing
  rule requires the current rows to agree with it before any edit.
- **Embolden** adds ink to the right of each filled cell. **Offsets**
  move whole rows to the right. Count from the top. Both default to zero.
  Drawing width grows by `embolden` plus the largest offset. Use `pad` to
  specify how many columns to add for the lean when the source already
  has right-side space. Glyphry checks for clipped ink and a maximum
  width of 64. Set caret slope and spacing separately in `family.json`.
- **Review** the `check_strokes` section for each cut. `components` counts
  groups of edge-connected filled cells in the donor and result.
  `joined_rows` numbers rows from 1 at the top where a gap closed.
  Some joins are intentional. Look at the lettering at its final size.
- **Keep a correction.** Remove the character from that style's
  `track` string and include the hand drawing in the changes file.
  Keep the updated rule with the project. To rejoin, first restore the
  expected drawing and then add the character back to the rule.

`derive` reads the recipe when making a proposal and includes it in the
patch. Preview and apply check all tracked drawings again. A changed
recipe on disk will only affect a fresh proposal. Ordinary builds and
`propose` use the actual editable rows in `family.json`.

For a four-cut project, [build the Pennant Bay kite poster](pennant/).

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
