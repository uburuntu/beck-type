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

## Draw another character

Copy `changes.json` to a new file. Change the A key in every style to
your new character and draw it with `#` for ink and `.` for air. Each
tile has 16 equal-width rows. Counting from 1, row 12 (array index 11)
is the last row above the baseline. Row 13 (index 12) starts below it.
The example A fills rows 4 through 12. The blank `tile.json` is another
starting point.

A new character needs a drawing in every style. For a redraw, keep
only the styles you want to change. Use the same width as the original.
Each style has its own `art` map in `family.json`. The changes file omits
the `art` wrapper. A character can link to another key in the same style.

Repeat the commands with your new file, sample text and fresh patch
and SVG names. Propose again after any source edit. Set `required` and
`tabular` in `project.json` for the whole family. Run `glyphry guide` for
spacing, italic slope and character links.
