# From a blank grid

Run glyphry doctor. For reproducible exports, install the reported packages
in a Python 3.11+ virtual environment and activate it before invoking the CLI.
The SDK calls python3 -I. No model, research checkout or network is needed
once installed.

    glyphry init lantern "Lantern"
    cd lantern
    glyphry studio . brush.html

Read README.md. Open brush.html locally and draw a character. Download the
patch into this folder. For the letter A run

    glyphry apply . U+0041.patch
    glyphry show . "A A"
    glyphry proof Lantern.ttf "A A" sample.svg
    glyphry inspect Lantern.ttf "A A"

To draw several tiles, choose Review edits. The live preview includes
all pending drawings. An underlined tile will change. Check linked tiles
or detach them to keep their current shape. Download group.patch and
apply it once with glyphry apply . group.patch. Reopen a fresh snapshot
after applying.

Use Save draft before closing the page, even if a style is blank.
Keep this private .draft.json file. It includes sample text, preview
size and Undo history. On the same page choose Resume to continue.
A regenerated page needs the same source files and starting proposal.
Download a reviewed patch for apply. It leaves out the sample and history.

Alternatively edit art.json and run glyphry build . directly. Each key is
a single character. The value is a 16-row array or a link to another key.
Each row has the same length. Use # for ink and . for air. Counting from 1,
row 12 (array index 11) is the last row above the baseline. Row 13 (index 12)
starts below it. Each advance equals row width plus one. Set required and
tabular in project.json for the final repertoire and fixed-width digits.

# Conditional revision

Draw another version of A in tile.json, matching the original width.

    glyphry propose . A tile.json > edit.json
    glyphry apply . edit.json
    glyphry build .

Propose captures the current tile. Apply checks for conflicts, protects
neighbors and spacing, updates art.json and exports a TTF. Rebuild and
compare SHA-256. Use one writer at a time and keep versioned backups.
Compare two files with glyphry compare old.ttf Lantern.ttf. An optional
third argument is a JSON file of exact change sets, such as {"redrawn":["A"]}.
Omitted groups (added, removed, redrawn, metrics) must be empty.

# Review a group

For CHANGES.json use a partial art.json object. Each key is a single
character and each value is its new array of rows or a linked character.
For example, {"А":"A"} links Cyrillic А to Latin A. Include linked
neighbors explicitly if the donor edit should change them too.

    glyphry propose . CHANGES.json > group.patch
    glyphry preview . group.patch "A А" pending.svg
    glyphry apply . group.patch

Apply also accepts an array of single patches. Use each target once.
A conflict rejects the whole group. Preview returns the candidate digest
and writes only the SVG. Recheck the digest after applying.

To let a second artist finish a group, open it before applying it.

    glyphry studio . group.patch review.html

Open review.html offline. Change any drawings, then choose Review edits
and download reviewed.patch. Reset returns a tile to its proposed state.
Review the final SVG with preview and apply only the approved file.
Recheck against the current project whenever the source changes.

# Share accents

In a grid with the base letters already drawn, try

    glyphry accents . "Zoë Léa Élodie Raúl" > marks.json
    glyphry compose . marks.json > first.patch
    glyphry preview . first.patch "Zoë Léa Élodie Raúl" accent.svg
    glyphry apply . first.patch

Accents plans unique NFC gaps. Check each position. Draw any unplaced
letters first, or give them placements. A motif is a small rectangle of
dots and # ink. Count left from column zero and bottom as the first row
below the motif. For example {"base":"e","motif":"acute","left":2,"bottom":4}
places a two-row acute in rows 2 and 3. Marks cannot overlap. Use joined
to require edge contact. Optional clear [left,top,width,height] masks a
dot. Optional drop_row removes one of two matching adjacent rows to make
room above. Check the results at use size.

Keep marks.json and the accepted patch. Revise a shared motif and run

    glyphry compose . marks.json first.patch > next.patch

Check edits and composition.protected. Existing local drawings are
protected unless their rows match the previous generated version.
Without the previous file, all existing letters are protected. If you
refined the group in Studio, use its reviewed file as the previous patch.
An empty edits array requires no apply. A changed base can invalidate a
pending group. After a base edit, compose again to refresh the flat rows
in art.json. Use new patch filenames to avoid overwriting the old ones.

# Draw a family

Use Regular and any combination of Bold, Italic and BoldItalic with at
least two styles in total. Each starts with just a space in family.json.
The separate changes.json includes a drawing of A for each selected style.

    glyphry init game "Sky Pier" --styles Regular,Bold,Italic,BoldItalic
    cd game
    glyphry propose . changes.json > first.patch
    glyphry preview . first.patch "A AA" first.svg

Open first.svg and compare the cuts. The source stays blank until apply.

    glyphry apply . first.patch
    glyphry show . "A AA"
    glyphry build .

For an offline visual editor, run glyphry studio . studio.html. Choose a
style to draw on its grid, adjust Advance and Shift and compare the same
sample in the other styles. Copy from gives an empty style an independent
copy. Choose Also copy spacing to take the advance and shift too.
Choose Review edits, check links and download family.patch.
Move it to the project for preview and apply. To refine an existing
proposal, run glyphry studio . first.patch review.html before applying it.
Use the downloaded reviewed.patch. Regenerate the page after applying.

Each style in family.json has its own "art" map and independent links.
Set required and tabular in project.json for the whole family. In a copy
of changes.json replace A with a new key and draw 16 equal-width rows.
Counting from 1, row 12 (array index 11) is the last row above the
baseline. Row 13 (index 12) starts below it. Draw the slant yourself.
The default italic "slope" of [1,4] describes a caret leaning one cell
to the right per four cells up. Change this to match your drawing.

Review the targets per style. A new letter needs every cut. For a
redraw include just the styles involved. A proposal includes both project
and source digests. After another edit, propose again. Each complete
export has a directory under dist with TTFs, family.css and the notice.
The report gives its relative path. Previous exports remain usable.

For an italic timer, add "match_advances":"Regular" alongside "art".
This keeps advances equal, including spaces. For individual spacing
instead, set "spacing":{"1":[7,-1]} on that style. The tuple gives
advance and artwork shift in grid cells. Check the first and last ink
against margins in the target renderer. Use one spacing method per style.

For a spacing-only proposal, save {"Italic":{"spacing":{"1":[7,-1]}}}
as fit.json and run glyphry propose . fit.json > fit.patch. A null value
for a character resets its explicit override. To space a new tile, put
"art" and "spacing" side by side for that style in the changes file.
A style without spacing edits can use the bare character map as before.
Check all targets in preview, including cuts that borrow advances.

# Attach an existing mark in a licensed face

Start in a repair project with base.ttf, OFL.txt, project.json and
additions.json. Keep the source and notice intact. For a new OFL project,
review naming terms, choose a new family and replace both digests below
with the output of sha256sum base.ttf OFL.txt. Use a Regular TrueType
source at weight 400. The static result pins each axis to its default.

project.json
    {"kind":"repair","family":"Train Almanac","required":"Оле́г Ма́ша Ю́ля","notice_sha256":"..."}

additions.json
    {"source_sha256":"...","additions":[]}

    glyphry anchors . "Оле́г Ма́ша Ю́ля" > stress.patch
    glyphry preview . stress.patch "Оле́г Ма́ша Ю́ля" proof.svg
    glyphry apply . stress.patch
    glyphry build .

Use base letters followed by a separate combining mark. This edit needs
an existing OpenType positioning table (GPOS). Adding a first one can
disable automatic placement elsewhere. The planner picks
detached or crowded pairs in Latin, Greek and Cyrillic and returns earlier
placements for the requested pairs. Edit "at" to align the mark's "origin"
with that point on the base. Measurements are [x,y] font units, positive
right and up. Review the size and gap for every letter. Preview and apply
reject a stale additions.json or an unreachable placement. Check
unchecked_marks for unsupported clusters, including stacked or attached
accents. Ranges are UTF-8 byte offsets.
Review protected for existing source placements omitted from the edit.

Re-run anchors for just one pair and adjust "at" again. Other accepted
anchors stay in additions.json. Compare checks mapped drawings and metrics.
Check placement separately with inspect or proof.

# Web kit

The default accepts an OFL Regular TTF or a single weight axis spanning
400–600 and restricts variable weight to that range. Set "variations" to
"preserve" for other static weights, multiple axes or the original range.
Variable ital and slnt axes are unsupported.
Verify attribution and naming permissions. Put base.ttf, OFL.txt and
recipe.json together. The two SHA-256 values pin the original bytes.

    {"family":"Sprout","source_sha256":"...","notice_sha256":"...","required":"A","ranges":[]}

    glyphry web-plan recipe.json
    glyphry web recipe.json new-kit

Ranges are inclusive decimal pairs. An empty list retains all mappings.
An optional "include" string adds individual characters to the ranges.
Both "include" and "required" must map directly. Use web-plan to see
source_missing or excluded_by_ranges, then compare the actual WOFF2 bytes
and features in profiles. Check ready for the chosen layout before export.

Optional "layout" values are "all" (default), "code" (standard features
and zero), "text" (also removes calt, often used for code ligatures).
Use "keep_features": ["tnum", "zero", "cv11"] to retain particular tags
in addition to the profile. Each must survive in the decoded WOFF2.
Request them on the page, e.g. font-feature-settings: "zero" 1. Check
which forms they change in your source. Set "max_bytes" to a WOFF2 byte
limit. The compiler refuses to exceed it.

For example, test an Inter kit with both weight and optical size.

    glyphry inspect base.ttf "Flapjack 01"
    glyphry proof new-kit/font.woff2 Flapjack sign.svg --axis wght=900 --axis opsz=32 --feature cv11=1

To carry custom edits through builds, list files next to the recipe in
"preview_files": ["index.html", "theme.css"]. Use ordinary relative files
without symlinks. Build into a fresh directory for each revision.
Try http://127.0.0.1:8000/ in your browser while running

    python3 -m http.server --bind 127.0.0.1 --directory new-kit 8000

Deploy font.css, font.woff2 and OFL.txt together. Keep the editable source
and recipe. The CSS alias does not change the internal family name.

# Reports

Shape a single horizontal label. Scripts and directions can mix.
Pass an optional base direction and language at the end of inspect,
proof or preview. Use a BCP 47 language tag for the whole line.

    glyphry inspect face.ttf 'Player Љуба' --language sr
    glyphry proof face.ttf 'سلام 12:34' clock.svg --direction rtl

    glyphry inspect variable.ttf ''
    glyphry proof variable.ttf '11:00' clock-2.svg --axis wght=550.5 --feature tnum=1

The axes map gives the range, default and selected value in design units.
Use --axis TAG=VALUE once per axis. Set opsz explicitly to compare with
a fixed optical size. Choose four-byte tags from available_features with
--feature TAG=INTEGER. Use 0 for off, 1 for on or a numbered alternate
up to 255. These requests apply to the whole label. Check the actual ink
because a feature might apply only to a specific language or glyph.
Some code ligatures draw over empty cells. Look for covered_blanks.

By default the first strong character outside directional isolates sets
the paragraph direction. For HTML dir=auto compare first_strong to
direction. If they differ, check the browser and set an explicit direction.
Runs and glyphs are in visual order. The byte and byte_end values locate
each cluster in the original UTF-8 input, excluding the end. Coordinates
and offsets are in font units. Positive y points up.

Check shaped_missing (red frame), unrendered indices (orange frame) and
script_conflicts even when exit status is zero. A missing_direct mark can
shape successfully. Review mark_review for detached marks or tight vertical
spacing in simple Latin, Cyrillic or Greek pairs. Verify actual font selection
in the target app. The SVG uses only that face and never substitutes fonts.
Commands emit JSON except show, help, guide and version. An unexpected comparison
exits 1 with the full report on stdout. Other errors use stderr. Discovery
never sends the project anywhere. Use synthetic strings in shared reports.
