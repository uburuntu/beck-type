# Apple Run · Made with Glyphry

From the repository root, install Rust via rustup and use the locked Python
environment (Python 3.11+ with FontTools 4.61.1). No model or reference
checkout is involved.

```sh
cargo build --locked
uv sync --locked
. .venv/bin/activate
export PATH="$PWD/target/debug:$PATH"
glyphry build arcade/pip
glyphry build arcade/port
glyphry inspect arcade/port/base.ttf 'Олег и Паша'
glyphry inspect arcade/port/PortPicnic.ttf 'Олег и Паша'
python3 qa/pixel_game.py arcade/pip/PipOrchard.ttf
python3 qa/pixel_game.py --pixelify arcade/port/base.ttf arcade/port/PortPicnic.ttf
```

Load the TTF with CSS `@font-face` or a game engine. Bundle the applicable
notices. Begin at 16 or 32 CSS pixels with no letter spacing. Reserve six
equal slots for Port Picnic's score. Keep the original string in the input
and let shaping handle decomposed ё. Inspect the [whole label](../LABELS.md) in one pass. A missing direct mark may still shape successfully. Glyph ID 0
signals a missing shaped glyph. Browser fallback needs a separate check.

Try [Moon Harvest in Godot](godot/) for a second integration. The game
loads each TTF from bytes and checks the shaped name with system fallback
disabled. Compare with [Apple Run in Chromium](proof/), where a system
font can mask a missing character.

In [Forest Express](stress/), the name Оле́г has all the right letters
but the accent sits on г. Compare the repaired font on a passenger list
and a phone ticket, then adjust just one placement.

For [a family with several cuts](FAMILIES.md), compare the weights in
[Pine Post](post/) or put a hand-cut italic on the [Berry Rally](rally/)
dashboard. Both games run offline in English and Russian.

## Type a name

[Puffin Pocket](puffin/) puts hand-drawn English and Russian names on
toy tags. Try all ten orders, then type a new name in the matching specimen.
[Mothlight Fair](fair/) lets you issue tickets to fictional guests and switch
between two ways to encode the same accents. [Start a taller page](../outlines/#fit-player-names)
to make room for both accents and descenders.

## From an illustrator’s sheet

[Bobbin](bobbin/) uses the same cuts in two alphabets and keeps one
Cyrillic heart. [Roller Daze](rink/) shows the original circular rivet
on L and the new star in fourteen other letters. Both are offline games.
[Compare their master sheets](../outlines/#several-letters-on-one-sheet).

## Give game items names

[Seed Library](seed/night/) uses nine small drawings from a single font.
Open [the drawer](seed/night/drawer.png) to compare the original key with
a moonlit one. [Beacon Bay](beacon/) reads the same names in Godot and
checks them against the actual TTF. [Nightline](nightline/) uses a second
inventory in CSS and JavaScript. Follow the [icon workflow](../outlines/#name-an-icon)
to bring your own layered artwork.

## Take a project with you

Copy [pip](pip/) or [port](port/) anywhere. Keep project.json with the
artwork, source and notices. Change the family in project.json for a fork.
The family without spaces determines the output filename. Choose required
characters for your own project and set tabular to characters that must
share an advance. A failed build keeps the previous export. The notice
digest checks file identity only. Verify ownership and terms before
sharing, especially [Pip Orchard's proposed license](pip/README.md).

For a conditional edit, work on a copy. Save the proposal before making
another change. A proposal includes the target's old value.

```sh
cp -R arcade/pip my-orchard
glyphry propose my-orchard 0 my-orchard/alt.json > zero.patch
# Edit the ! rows by hand in my-orchard/art.json and save.
glyphry build my-orchard
glyphry apply my-orchard zero.patch
glyphry build my-orchard
```

Compare the export digest from apply with the next build. Apply writes
the TTF and art.json, keeps unrelated JSON bytes and refuses a changed target, a width change
or a change to another resolved tile. A conflict leaves the source alone.
Inspect the current value and redraw or propose again if appropriate.
Keep source history in Git and use one writer at a time.

## Revision evidence

Run `python3 arcade/replay.py` after building the CLI. It takes clean
copies without the exports, rebuilds both byte for byte, hides each
notice and checks rejection, and shapes new names. In the Pip copy it
moves the dot of ! right by one cell and applies a pending zero edit.
It reopens the two TTFs around the edit, compares every outline and
horizontal metric, rejects a stale proposal and matches the saved
[revision](pip/revised.ttf). Use `--save` to update that reference.

A fresh agent drew a leaf on ♦, moved the ! dot, switched to the seeded
zero and confirmed the six digits still advance 54 px at 16 px. The first
version required editing JSON to add a tile and a separate rebuild after
apply. The CLI now accepts new tiles and refreshes the TTF on apply.

A second fresh agent drew a lantern on ◆ (U+25C6), widened the dot on !,
then applied a pending zero edit. All 169 entries matched the intended
source and the next build matched the digest from apply. Visual review
found the lantern could be mistaken for a padlock at small sizes. These
are agent trials. Human preference and reuse remain unmeasured.

[Play and check Apple Run](proof/) to compare the revised face with the
initial one. New tiles can trigger an advisory about the tested alphabet.
Use inspect to distinguish new artwork from genuinely missing glyphs.

## Start without sample artwork

Run `glyphry init my-clock "My Clock"` and open my-clock/README.md.
The generated project starts with a space and a blank 8 × 16 drawing.
[Jetty Signal](jetty/) is a timer created this way.

```sh
glyphry proof arcade/pip/revised.ttf 'Щука Ёж 0О!' sample.svg
```

The proof traces shaped outlines directly, with no font installation,
browser fallback or hinting. View at 100% to compare 16, 32 and 64 px.
Red frames indicate missing glyphs. Orange frames flag unavailable outlines.
The SVG contains the visible artwork.
Use synthetic text for proofs that you plan to share.

## Paint instead of editing rows

For two to four styles, [open the family editor](FAMILIES.md#draw-together-in-studio).
Use the following steps for a single grid.

```sh
glyphry studio my-orchard orchard.html
```

Open orchard.html locally or serve its directory on loopback. Select a
tile and drag to paint or erase. Type one character to find or add it.
Try a name in the preview. Download a patch and move it beside art.json.
For zero the file is U+0030.patch. Run
`glyphry apply my-orchard my-orchard/U+0030.patch`, then open a new
studio snapshot. See [a worked example](proof/studio.png).

Use **Save draft** to stop mid-drawing. Keep the private JSON file with
this HTML page. Reopen the page and choose **Resume** to restore your
edits, sample text and Undo history. Use a reviewed patch for apply.

The offline page previews all your edits together. The red underline
marks each changed tile. Try giving Latin O a sprout. Cyrillic О follows
it through a link. Choose **Review edits** to [compare the whole
set](proof/studio-group.png), including other tiles that share a drawing.
Use **Detach and keep original** to preserve a linked tile as an
independent drawing. Check the remaining links before downloading the set.

Save `group.patch` beside art.json. Use `glyphry preview my-orchard
my-orchard/group.patch "O0О" proposed.svg` to see the shaped result.
When ready, run `glyphry apply my-orchard my-orchard/group.patch`.
Apply either the group or individual patches once per snapshot. The
page keeps unsaved edits in memory only. A fresh Studio page reads the
updated project.

[Moon Bazaar](bazaar/) uses two Studio downloads. Play it offline
and compare the moon, coin and price lettering with the source cells.

### Hand off a proposal

Give another artist a self-contained review file before applying the
patch. They can open it without installing Glyphry, draw on the proposal
and download their revision. **Reset** restores a tile from the proposal.
They can click a drawing in the review list to edit it.

```sh
glyphry studio my-orchard my-orchard/group.patch review.html
# Put the downloaded reviewed.patch in the project.
glyphry preview my-orchard my-orchard/reviewed.patch "O0О" approved.svg
glyphry apply my-orchard my-orchard/reviewed.patch
```

Opening a stale proposal fails before creating the page. Applying a stale
revision also fails. The file contains the original artwork, so share it
only with authorized collaborators. [Replay the brush and handoff](studio_test.py)
with `python3 arcade/studio_test.py` using Playwright and Chromium.

## Check an export

```sh
echo '{"added":["О","П"]}' > repair-check.json
glyphry compare arcade/port/base.ttf arcade/port/PortPicnic.ttf repair-check.json
glyphry compare arcade/pip/PipOrchard.ttf arcade/pip/revised.ttf
```

Compare visits direct mappings at default coordinates. The output groups
characters under added, removed, redrawn and metrics. Metrics include
advance and left bearing. Omit the last argument for a report only.
Provide a JSON object of exact sets to fail with exit 1 on a mismatch
while still receiving the full report on stdout. Omitted groups must be
empty. Use `{}` for unchanged artwork. Glyph IDs may differ. Contour
order matters. Check names, shaping, hinting, variation and unencoded
alternates separately.

When metrics change, `metric_details` gives each affected character's
`advance` and `left_side_bearing` as `[before, after]` in font units.
For example, [the replay](replay.py) shifts the digit `1` one cell left
in Crest Kiln. Its bearing changes from 64 to 0 while its advance stays
at 512. At a font size of 16 px, `011980` still measures 48 px.
The expected sets for this edit are `{"redrawn":["1"],"metrics":["1"]}`.

Glyphry writers take a nonblocking lock on project.json. A second build
or apply fails while another writer holds the file. External text editors
may ignore this lock. Save and close the file before applying a patch.
The two file replacements are individually atomic. After an interruption
between them, rerun build to export from the saved artwork.

## Revise a group

[Try the four-arrow handoff](crest/). Put the desired entries in a
JSON object using the same keys and values as art.json. Include only
the targets you intend to change. Run `glyphry propose DIR CHANGES.json`
and save stdout to a patch. A JSON array of existing patches is also
accepted. Duplicate targets are errors. Every before value refers to
the same baseline. One edit may not depend on another having been
applied earlier in the array.

To redraw a shared Latin O and its Cyrillic partner, include both O and
О. Give O the new rows and keep `"О": "O"` to preserve the link.
Omitting О rejects an indirect change. To detach О, put its own rows
in that entry. Another change to the donor since review makes a stale
linked result fail. The report names conflicting code points.

Use `glyphry preview DIR PATCH.json 'OО' NEW.svg` to inspect the shaped
candidate before writing to the project. Apply checks the current source
again. The preview and export hashes agree if the inputs are unchanged.

## Share accents across letters

Start with a fresh copy and actual sample words. The grid planner
deduplicates missing characters after NFC normalization. Precomposed
and decomposed forms of Zoë share one proposed drawing.

```sh
cp -R arcade/pip plum
glyphry accents plum "Zoë Noël Chloé Raúl Björn Åke Élodie Léa" > marks.json
# Look over placements, especially the compressed A in Å.
glyphry compose plum marks.json > first.patch
glyphry preview plum first.patch "ë é ú ö Å É" first.svg
glyphry studio plum first.patch review.html
```

The small patterns in `motifs` use the same dots and ink as a drawing.
Each placement in `letters` names a base and a motif. For example,

```json
{
  "motifs": { "acute": [".##", "##."] },
  "letters": {
    "é": { "base": "e", "motif": "acute", "left": 2, "bottom": 4 },
    "É": { "base": "E", "motif": "acute", "left": 2, "bottom": 2 }
  }
}
```

Count from zero at the top left. This draws the first acute in rows 2
and 3. Its left edge is column 2. Thickening it upward keeps the gap.
No ink may overlap or leave the grid. An ogonek uses `"joined": true`
to require an edge in common with the base. A separate accent must
leave that edge clear. Preview diagonal contacts yourself.

- `clear` erases a rectangle given as `[left, top, width, height]`.
  For ī, clear the dot on i. For į, keep it.
- `drop_row` removes one of two identical adjacent body rows and
  restores the empty row at the top. Check the new proportions of Å.
- `unplaced` lists gaps such as Ł that need a drawing or custom
  placement. Add each tile to the source or give it a placement.
  Remove an item from the intended repertoire only by choice.

### Keep the next revision editable

Open review.html, adjust the acute on É by hand, and download
`reviewed.patch`. Use the actual filename. Keep it with the recipe
and project history. If you accept the original proposal as drawn,
use first.patch throughout instead.

```sh
glyphry apply plum reviewed.patch
# Raise or reshape the common acute in marks.json, within the available space.
glyphry compose plum marks.json reviewed.patch > next.patch
glyphry preview plum next.patch "Élodie Léa Raúl" second.svg
glyphry apply plum next.patch
```

The last accepted file identifies generated rows by their exact content.
The `composition` report separates protected local artwork from unchanged
generated drawings. Check `edits` before applying. An empty list means
there is nothing to write. Without a previous file, existing drawings
are protected. Use new filenames for redirected output so the shell
cannot truncate an input.

The accepted letters remain ordinary editable rows in art.json. When a
base changes, run compose again to refresh the derived letters. A base
change between proposal and application invalidates the pending group.
This creates individual precomposed characters. It does not provide a
general combining-mark positioning system. Confirm shaped output and
font selection in the target app. See [Pip Grove](grove/) for an
offline game and an exact replay spanning 32 new letters.
