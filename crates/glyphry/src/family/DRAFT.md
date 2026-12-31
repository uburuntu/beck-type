# Draw your first family letter

Your styles are {{styles}}. Each starts with just a space in
`family.json`. Open `changes.json` to see a separate drawing of A for
each style. You can try the drawings as they are or edit the rows.

Run these commands from inside this folder. Open `first.svg` at 100%
to compare the styles at 16, 32 and 64 px. Preview leaves the source
and any previous exports untouched.

```sh
glyphry propose . changes.json > first.patch
glyphry preview . first.patch "A AA" first.svg
```

When the drawings look right, apply the reviewed patch. Rebuild to
check that the same font files are produced.

```sh
glyphry apply . first.patch
glyphry show . "A AA"
glyphry build .
```

The report gives a `directory` under `dist` with one TTF per style,
`family.css` and the notice. Keep that folder together for a private
trial. Keep the design private until ownership and terms are settled.

## Draw by eye

For a fresh look at the accepted family, run `glyphry studio . studio.html`.
Open the HTML locally. Choose a letter, then use the style buttons to
switch between drawings. Drag to paint or erase. Enter a sample line to
see the lettering side by side. New letters need ink in every style.
Use **Copy from** on an empty style for an independent starting point.
Select **Also copy spacing** to bring over the advance and shift.
Matched advances still follow their donor.

Use **Save draft** to stop mid-drawing. Keep the private JSON file with
this HTML page. Reopen the page and choose **Resume** to restore your
edits, sample text and Undo history. Use a reviewed patch for apply.

Review linked drawings and spacing before downloading `family.patch`.
Move it here. Preview it with `glyphry preview . family.patch "A AA" new.svg`,
using your own sample. Apply it with `glyphry apply . family.patch`.

To refine a proposal before applying it, run
`glyphry studio . first.patch review.html` while the original project
is still unchanged. This downloads `reviewed.patch`. Use that filename
for preview and apply. Regenerate Studio after applying a patch.

## Follow a drawing across styles

Try `glyphry derive --help` for a worked example. Save rules in
`cuts.json` and supply just the independent drawings, local links and
spacing in `edits.json`. Use `glyphry derive . cuts.json edits.json > next.patch`
in place of propose, then preview and apply as above. Keep both files.
List only drawings that should follow another style in `track`. Remove a
character from that list before giving it a hand-cut alternative.

Preview lists existing links that change and independent drawings
that stay put. Inspect `check_strokes` for possible broken joins or
closed gaps. Build always uses your accepted `family.json`.

Run `glyphry studio . --cuts cuts.json edit.html` on an accepted set
to see all related drawings change while you work. Painting directly
on a derived drawing makes it independent. Review shared edits and
save the updated rules with the patch. Use them after applying.
To open a symbol by code, enter a value like U+E071.

## Draw another character

Copy `changes.json` to a new file. Change the A key in every style to
your new character and draw it with `#` for ink and `.` for air. Each
tile has 16 equal-width rows. Counting from 1, row 12 (array index 11)
is the last row above the baseline. Row 13 (index 12) starts below it.
The example A fills rows 4 through 12. The blank `tile.json` is another
starting point.

A new character needs a drawing in every style. For a redraw, keep
only the styles you want to change. Use the same width as the original.
Each style has its own `art` map in `family.json`. A character can link to
another key in the same style. For drawings alone you can omit the
`art` wrapper in the changes file. To specify spacing for a new drawing,
use both `art` and `spacing` in that style. For example,
`"spacing": {"A": [8, -1]}` gives A eight cells of advance and moves
the ink one cell left. Use `null` for A to remove an existing override.

Repeat the commands with your new file, sample text and fresh patch
and SVG names. Propose again after any source edit. Set `required` and
`tabular` in `project.json` for the whole family. Run `glyphry guide` for
spacing, italic slope and character links.
