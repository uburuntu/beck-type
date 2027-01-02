# Choose a starting point

Run glyphry doctor to check your setup. For a shorter walkthrough, use
the help for your task.

    glyphry studio --help     # Draw a pixel font
    glyphry sketch --help     # Turn a sheet into a PNG in one pass
    glyphry sheet --help      # Draw letters together in SVG
    glyphry icons --help      # Edit named icons
    glyphry redraw --help     # Change a licensed drawing
    glyphry spacing --help    # Fit pairs in words
    glyphry web --help        # Prepare an OFL web kit

# Take the agent skill

Export the instructions for this CLI to a new glyphry subdirectory.
The parent must already exist. An existing skill is never replaced.

    mkdir -p .agents/skills
    glyphry skill .agents/skills

Review .agents/skills/glyphry/SKILL.md before enabling it in a client.
Compare the version with skill.version in glyphry describe. The skill
requires a trusted installation on PATH.

# From a blank grid

Run glyphry doctor. The local wheel uses its managed interpreter.
With a native binary, install the reported packages in a Python 3.11+
virtual environment and activate it before invoking the CLI. The SDK
uses Python in isolated mode. No network is needed after setup.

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

# Draw smooth letters

For a master SVG, use glyphry sketch --help to diagnose the whole
sheet and propose edits. Use glyphry sheet --help for a sample SVG
and a browser proof. A project accepts one master with up to 512
drawing groups and 256 KiB. To extend it from separate pages, see
the prepare --unite and propose --add example below.
For named game icons with editable layers, try glyphry icons --help.
For lettering you drew yourself, skip both sample letters. Set your own
widths on the first proposal, before building a font.

    glyphry init logo "Logo" --outline --empty
    glyphry propose logo --add A arch.svg --add B bowl.svg > logo.patch
    glyphry preview logo logo.patch "ABBA" first.svg
    glyphry apply logo logo.patch

To learn with a ready-made A and zero, use the sample project instead.

    glyphry init flare "Flare" --outline
    glyphry build flare
    glyphry propose flare 0 flare/diamond.svg > zero.json
    glyphry preview flare zero.json "A 00" zero.svg
    glyphry apply flare zero.json

Open zero.svg before applying. In an illustration editor use the same page,
convert strokes to paths, join overlaps and save one closed compound path
in Plain SVG. Keep originals in art/ and save the proposed redraw elsewhere.
The width sets the advance. In outline.json a key like "OО" means the same
drawing serves both Latin O and Cyrillic О. Propose with the entire key.
Repeat the key and file to revise several pages together, for example
glyphry propose flare A arch.svg 0 flare/diamond.svg > pair.json.

To give just one character its own page, open the original with redraw.
It reports the full group and copies the exact SVG. In a project that
shares Latin O and Greek Ο, change only Greek omicron (U+039F) like this.

    glyphry redraw sticker Ο star.svg
    # Edit star.svg in your drawing program. Keep its page width.
    glyphry propose sticker --detach Ο star.svg > first.json
    glyphry spacing sticker first.json --samples labels.json fit.html

Fit the new drawing by eye. Save the patch in Review edits. It carries
the new drawing and all changed pair values together. Or use absolute
values from a file such as {"ΞΟ":-16,"ΟΣ":-20} saved as pairs.json.

    glyphry propose sticker --detach Ο star.svg --kern pairs.json > fitted.json
    glyphry clearance sticker fitted.json --samples labels.json --proof check.svg
    glyphry preview sticker fitted.json --fonts trial
    glyphry apply sticker fitted.json

Repeat --detach for other members, leaving at least one character on the
original page. After approval the independent character has its own file.
Use an ordinary propose for the next revision. Omit --kern if you only
want to change the artwork. Use --kern last, after all SVG pages.

For grouped artwork with transforms, make a review copy first.

    glyphry prepare flare ready arch.svg
    glyphry propose flare A ready/arch.svg > arch.json

For overlapping shapes or brush strokes choose --unite. To cut white
highlights out of earlier ink, name white as the cutout. Later ink can
paint over a cutout. A single white drawing is ink by default.

    glyphry prepare flare shapes drop.svg star.svg --unite --cutout white
    glyphry propose flare --add D shapes/drop.svg --add ✦ shapes/star.svg > set.patch

Use one opaque ink per page. Plain paths, rectangles, circles, ellipses,
polygons and stroked lines or polylines work. Choose a closed fill or a
stroke with fill="none" per object. Keep the layered originals to revise
later. Compare the new pages and the font with them before applying.
The default mode keeps separate objects apart. Append --inkscape to
expand straight-segment strokes with Inkscape on PATH instead.

To add drawings, save the SVGs outside art/. Name each new group once.
In redraw and propose, you can also spell a character with its
Unicode code. Try this with a new private-use picture.

    glyphry propose tray --add U+E120 key.svg --tabular U+E120 > key.patch
    glyphry preview tray key.patch --fonts trial
    glyphry apply tray key.patch
    glyphry redraw tray U+E120 alternate.svg

Use comma-separated codes like U+004F,U+039F for a whole group.
Use literal: before a group that actually starts with U+ or u+.
Label samples and JSON strings still use the actual characters.

For a timer in an outline project without digits, try

    glyphry propose cafe --add 0 zero.svg --add 1 one.svg --add : colon.svg --tabular 01 > time.patch
    glyphry preview cafe time.patch "10:01" timer.svg
    glyphry preview cafe time.patch --fonts game
    glyphry spacing cafe time.patch review.html
    glyphry apply cafe time.patch

Use --add PΡ page.svg to give Latin P and Greek rho one new drawing.
For an existing loose drawing, use --share P Ρ to give an unmapped
Greek rho the same page as Latin P. Supply the complete existing group.
Repeat --add for each page. Combine with --detach or redraws as needed.
Supply --kern FILE last to include spacing for new or existing letters.
Applying adds the characters to required. Only newly added characters
may join tabular via --tabular. These must all share the existing fixed
width if any. Keep them out of kerning pairs. Inspect locked pairs in
spacing and redraw the SVG to change the ink inside its advance.

# Sketch a sheet

Start here to see independent drawing errors in one pass. One
project has one master sheet of up to 512 drawing groups and 256 KiB.
A shared data-chars group counts once. On revision, --from identifies
the accepted master. Sketch and propose check for lost characters
before rendering curves, even without --from. If a group is missing,
edit a copy of the full sheet. If --from is stale, redraw a fresh
copy first. To add separate pages use prepare --unite and propose
--add. See glyphry prepare --help for an example.

Run glyphry sheet --help for the lamps.svg example. With your Python
environment active, try this loop. Keep iterating on the same master.

    glyphry init lamps Lamps --outline --empty
    echo '["LIL","ILL"]' > words.json
    glyphry sketch lamps lamps.svg --refresh desk.png --samples words.json --sizes 24,64

Open desk.png. The PNG shows the shaped words at the requested sizes,
then the alphabet with hex Unicode labels. Red cells mark failed groups.
A + at the right marks a truncated sample. The report checks every line
and names the first 12 or fewer that fit in the PNG by number. Pass
--samples - to read the JSON list from stdin. Keep the image private.

Use --proof to create a new image. Only --refresh can replace a previous
sketch PNG. Add --hide PART to compare the words without uses of a local
SVG definition. Repeat it for multiple parts. Both lines use the same
glyph positions. Check image.blank_without_parts for lost punctuation.

Look above the grid for enlarged joins. outline_review.findings gives
the group, local SVG bounds, measurements and a suggested check. Compare
the with and without rows before deciding where a shared finish belongs.
A sharp join, a covered detail or a small projection may be deliberate.
For detached_foot, check the red baseline piece against the whole letter.
For crowded_accent, check a detached accent within 12 units of another
contour in the same drawing. Compare the magnified gap at reading size.
For fused_accent, two named parts occupy a single contour above a
letter with two upper marks. Check the highlighted join. Move one
mark and rescan its neighbouring pairs, or document an intentional join.
For narrow_opening, inspect the enlarged gap into the counter. The two
measured points are in font coordinates. svg_bounds locates the close-up
on the original glyph page. An intentional stencil can have both traits.

    glyphry sketch lamps lamps.svg --strict --refresh desk.png --patch first.json

Sketch runs the same visual checks with or without --strict. Before
applying a complete proposal, inspect the compiled letters in the sheet
proof. A small notch or kink can pass every check.

With --strict, an unresolved warning, an incomplete scan or an unused
exception returns status 1 with JSON and a proof but no patch.
Check lint.blocked separately from complete, which describes build
validity. The earlier --guard-outlines spelling still works.

    glyphry sketch lamps lamps.svg --strict --proof review.html

Open this private file offline. Findings shows each warning and accepted
note. Compare the whole drawing and a close-up. Switch off Show evidence
to judge the ink alone. Leave problems open for a redraw. For a deliberate
shape, write a specific reason and record that exception. In Policy,
download lint.json, check it, place it in lamps and rerun the sketch.
The page cannot change a project. A new policy starts strict. To revise
one, load the exact lint.json from the sketch. Existing reasons stay out
of the page until then. Retire old decisions only after checking the edit.

To make strict review the project default, put this in lamps/lint.json

    {"version":1,"strict":true,"exceptions":[]}

For a deliberate detail, copy rule, group and fingerprint from one entry
in lint.diagnostics into a new exception. Add a nonblank reason explaining
the visual intent. Each location points to measurements in the same report.
A matching exception becomes a note. A changed drawing needs fresh review.
Check lint.unused_exceptions for zero-based indices to remove. Keep this
file with your project in version control. It only affects sketch and
cannot waive drawing errors. Use pack --with-lint to include it explicitly.

Add --patch NEW.json when you want to keep the proposal. As with
propose --sheet, add --cutout white for erasers, --tabular 0123456789
for new fixed digits, --kern FILE for pair edits, and --from BEFORE.svg
on revisions. Combine those options with either output mode.

    glyphry sketch lamps lamps.svg --refresh desk.png --samples words.json --patch first.json
    glyphry apply lamps first.json

In the redraw report check independent for edits and outside_sheet for pages
stored separately. Raw SVG exports omit those changes. The HTML board
highlights affected groups. Pack the project for a complete handoff.

    glyphry redraw lamps --sheet before.svg
    glyphry sketch lamps --proof accepted.png --samples words.json

For a later edit, copy before.svg to next.svg, edit next.svg and run

    glyphry sketch lamps next.svg --from before.svg --refresh desk.png --samples words.json --patch next.json
    glyphry sketch lamps --review next.json --proof check.png --samples words.json

A local drawing, pair or proposal error returns status 1 with JSON on
stdout and an incomplete PNG. Fix the listed issues together. There is
no patch on failure. A malformed sheet or an ambiguous group can stop
the whole pass with an error on stderr and no refreshed image. Missing
sample coverage is reported separately from proposal validity.

In samples.lines, direct checks character mappings. A spelling can
be supported through shaping even when direct is false. Test the
exported font on the target platform with the original input, NFC
and NFD. Verify which font actually drew the accented letter.

Read complete for the build, lint.blocked for strict review and
samples.complete for all supplied labels. A valid proposal may still
lack a letter. The red LABELS line identifies the first unsupported
sample and the first missing code point when available. Check
samples.incomplete for every affected line (starting at one), even
beyond the PNG. Open samples.lines for gaps and shaped results. With
no samples, samples.checked is zero and samples.complete is true.

# Draw a sheet

For one PNG per edit, see glyphry sketch --help. To keep several
glyphs on one editable master, save this as lamps.svg.

    <svg xmlns="http://www.w3.org/2000/svg">
      <defs>
        <rect id="stem" x="40" width="160" height="700" rx="50"/>
      </defs>
      <g data-chars="IІ" data-width="240">
        <use href="#stem"/>
      </g>
      <g data-chars="L" data-width="540" transform="translate(300 0)">
        <use href="#stem"/>
        <rect x="40" y="540" width="460" height="160" rx="50"/>
      </g>
    </svg>

    glyphry init lamps Lamps --outline --empty
    glyphry board lamps lamps.svg --proof layout.html
    glyphry propose lamps --sheet lamps.svg > lamps.patch
    glyphry sheet lamps lamps.patch --proof first.html

Open first.html before applying. Select Enlarge and use the left and
right arrows to inspect every drawing. The first group shares a drawing
between Latin I and Ukrainian І. Each tile lists the local parts it uses.
Filter by stem to see which other drawings depend on it. Keep the specimen
private. It includes the font, notice and any samples you supply.

To keep the proposed letters and start a revision, run

    glyphry apply lamps lamps.patch
    glyphry redraw lamps --sheet before.svg

Edit a copy of before.svg as next.svg. Try changing the stem's rx to 10.
If the artwork overlaps in an editor, start with a new grid instead.

    glyphry board lamps --sheet next.svg --columns 2

Keep before.svg unchanged for --from. To arrange a first draft, supply
lamps.svg after lamps. Only the group positions and viewport change.
The default is 10 columns. Use 1 to 32. Remove any custom board guides
from a working copy first. Move artwork within its group to change
the letter. Save Plain SVG and review the proposed changes.

    glyphry propose lamps --sheet next.svg --from before.svg > next.patch
    glyphry sheet lamps next.patch --proof changes.html
    glyphry apply lamps next.patch

The second proof includes both fonts. Try Overlay on a redrawn letter.
Use --samples labels.json before --proof to try a list like ["LIL","ILL"].
The JSON reports samples and, with a patch, previous_samples. Check
supported against checked. Each line has a one-based label number.
direct checks the character map. shaped checks the actual run. supported
also checks the tester’s spelling coverage. Gaps give half-open UTF-8 byte
ranges and missing codes. A mapped_nfc character can still require a
missing_intermediate drawing for the original input to work.
Run glyphry sheet lamps alone to inspect current drawings as JSON. The
review also works on ordinary outline projects without a master sheet.

Use a plain SVG up to 256 KiB with one group per drawing. A sheet holds
up to 512 drawing groups. Put the groups directly inside
svg or in a single untransformed group with id="art". Keep guide lines,
paths and rectangles in a separate group with id="board". Give each
drawing data-chars and data-width (also read as data-char and data-advance).
The width sets the advance. A translation on that group only lays out the
board. Child transforms affect the actual glyph. Use data-em on svg for a
different unit grid. For 200 units per em, draw from y=-10 to 150 with the
baseline at 140. The default is 1000 units, y=-50 to 750, baseline 700.

Open layout.html before proposing. It shows the source layers with
guides for the cap height, baseline and page. Pick a part to find all
its uses. Outside page checks raw ink on all four sides. Inspect
each panel’s excess in the board report for distances in font units.
Moving a panel on the board cannot fix an overrun.
Save sheet SVG exports the current view. The board includes positive
ink before cutouts and shows raw advances without kerning.
Check final contours and hand edits in the compiled sheet proof.

To leave room above capitals and below the baseline, choose a page
when starting an empty project. For a mixed-case toy shop try

    glyphry init shop "Toy Shop" --outline --empty --page -120 870 --space 247 --cap-height 685
    glyphry board shop letters.svg --cutout white --proof shop.html

The top and bottom edges are SVG y coordinates. The fixed baseline
is y=700. Flat capitals here start at 700 - 685 = 15. Page edges must
include y=0 through 700 and span at most 4,000 units. Ascent defaults
to the larger of 825 and 700 minus the top. Use --ascent HEIGHT for
more headroom. Descent covers the bottom of the page. All settings
use the 1,000-unit grid even on sheets with a different data-em.

After apply, omit the SVG to see the accepted master in board. Use
sheet for the individual accepted pages. Its JSON includes forms,
mapping supported base-plus-mark spellings to the drawn letters.
A spelling can work in one revision but fail in another. For example
a stacked accent may require a drawing of the intermediate letter.

Local use elements can reference groups, paths, shapes and strokes in
top-level defs by href="#id". They work in prepare --unite too. The sheet
always joins the ink. To subtract white shapes, add --cutout white to the
first proposal. This choice carries over to later versions. Add --tabular
0123456789 for new score digits of equal width. Put --kern pairs.json last.

One project holds one master sheet. --from identifies that master
for a revision. A second sheet with only new groups cannot replace it.
Append to the master or use separate SVG pages, up to 256 per prepare
batch. See glyphry prepare --help for prepare --unite and propose --add.

Apply keeps the exact master in art/sheet.svg and one prepared SVG per
drawing. Keep the master in place. Use redraw --sheet for a fresh copy.
The next proposal requires that exact copy with --from. Preserve every
group and advance. To extend a drawing, append new characters in
data-chars, for example change "IІ" to "IІΙ" to add Greek iota.
Keep every existing character in order. Review extra on the group.
You can also add panels or split a shared drawing. Keep the
original drawing on the remaining characters in their original order and
give each departing character its own group. For an independent edit to
a page, use the usual redraw and propose commands. An unchanged panel
preserves a hand edit. If both changed, reconcile them before continuing.

For a family of related drawings, try one skeleton with a few choices
for stroke width and corner radius. Put decorations in named parts so
you can compare the same words on a plain and a decorated sheet. Check
Ш Щ Ц together at reading size. Look at their bars separately from
their tails. Eyes above Е or И can make them read as Ё or Й.

For a flat end on a diagonal, extend it past the desired line and trim
with a rectangle painted later in the chosen cutout color. If a join
fails, inspect the earlier strokes too. Try the touching edges alone,
then add cuts back one at a time. The object number tells you which
step failed.

# Hand off an outline

    glyphry pack lantern Handoff.html
    glyphry unpack Handoff.html NewProject
    glyphry sheet NewProject --proof check.html

Open your own HTML offline to try the typeface, find shared parts, see
hand edits and read the rights notice. Reopen the entire file with unpack
to keep the master, independent pages, icon names, spacing, required
characters and notice. The downloaded project JSON works too. To make
that smaller file directly, run

    glyphry pack lantern --source Handoff.json
    glyphry unpack Handoff.json AnotherCopy

To send private review decisions as well, inspect the reasons in
lint.json before including them. The sender and recipient choose
independently whether to share and activate the policy.

    glyphry pack lantern --with-lint Handoff.html
    glyphry unpack Handoff.html NewProject

The recipient can review lint.received.json before renaming it to
lint.json. For a trusted policy, use --with-lint on unpack to activate
it immediately. This option requires a policy in the incoming file.

    glyphry pack lantern --source --with-lint Handoff.json
    glyphry unpack Handoff.json AnotherCopy --with-lint
    glyphry sketch AnotherCopy --strict --proof review.png

By default only accepted outline sources travel. Keep sketches, samples, project
notes, patches, games and exports separately. Both files contain original
artwork and metadata. Share only with permission. A draft stays private.
For files from others, unpack first without running the HTML. Matching
hashes check consistency. They do not prove provenance.

Use a new path. The project parent must exist. Unpack reconstructs exact
pages from the master where possible, keeps independent originals and
recompiles with the local tools. Use the same Glyphry and FontTools
versions for both ends. Source or font mismatches leave no new directory.
Use glyphry doctor to check the environment. Keep editable JSON under
16 MiB and the HTML under 64 MiB.

For a pair of accepted masters use one family handoff. The installed
tool must list glyphry-masters/1 in glyphry describe. For example

    glyphry pack Regular --weights Bold Family.html
    glyphry pack Text --sizes Display --source Optical.json
    glyphry unpack Family.html Received

For centered digit alternates use --tnum after the second directory.
To include reviewed policies, use --with-lint on pack. Both masters
then need a lint.json. As for a single outline, the policies remain
inactive on receipt unless the recipient opts in.

Move the slider in your own HTML. Compare the four static cuts with
their variable equivalents. Type a decomposed letter such as е plus
diaeresis. The page accepts a missing direct mapping if that spelling
matches the composed letter or a declared mark chain at every tested
location. Your input stays intact. Check the surrounding words by eye.
Save both masters downloads the original
source JSON without any typed samples. Unpacking the HTML or JSON
restores Regular and Bold (or Text and Display) side by side, with
four static TTFs, Variable.ttf and a Designspace fork in Cuts. The
two standalone TTFs and five family digests must all match before
the new directory appears. Edit each Glyphry master independently.
Consult the restored README for the family build and repack commands.

# Name an icon

Keep the name, character, label and original SVG together. Start with
a private-use code for each icon. Save this as art/list.json and put
key.svg beside it. Keep the page size and baseline from the project.

    {
      "icons": {"key": {"code": "U+E120", "label": "Brass key"}},
      "cutout": "white",
      "tabular": true
    }

    glyphry init bag "Satchel" --outline --empty
    glyphry propose bag --icons art/list.json > inventory.patch
    glyphry icons bag inventory.patch --proof drawer.html > inventory.json
    glyphry preview bag inventory.patch --fonts trial
    glyphry apply bag inventory.patch

The offline HTML embeds the proposed font. Try the size slider, find an
item by label or code, and copy its character. Read inventory.json's
map.key as a single Unicode character and set your game font on that
character only. Keep visible or accessible text for each item. The icons
array gives the label, U+ code, file, advance, left bearing, source_sha256
of the SVG and any proposed change. The top-level sha256 covers the TTF.

For a second pass, copy the accepted drawing and edit key.svg.

    glyphry redraw bag @key key.svg
    glyphry propose bag @key key.svg > moon.patch
    glyphry icons bag moon.patch --proof moon.html
    glyphry apply bag moon.patch

Use plain SVG pages or a single ink with overlapping layers and strokes
as for prepare --unite. The optional cutout applies to the whole list.
Omit tabular for proportional icons. If true, added icons join the fixed
advance set and listed existing ones must already belong to that set.

List 1–256 icons per proposal. Names start with a lowercase ASCII letter
and use up to 48 lowercase letters, digits or dashes. Give each a label
of 1–96 characters. Use a unique code from U+E000–F8FF, U+F0000–FFFFD or
U+100000–10FFFD. Save the name or code in game data. Glyph order can
change. The literal: prefix distinguishes a group such as literal:@key
from the icon. Use U+E120 to pick the icon if both names exist.

You can list just the new or revised items. Omitted icons stay put.
Unchanged entries are skipped. Names, codes, labels and cutouts stay
fixed. To replace an existing named drawing in a list, first review
glyphry icons bag and check the original with redraw. Put that drawing's
source_sha256 in a "before" field beside "code" in its list entry. A stale
list cannot silently undo a later edit. For an older unnamed icon, first
supply its exact accepted flat page or the original layers that reproduce
that page byte for byte. The points and advance must match as well.

# Place combining marks

For an original outline, draw each nonspacing mark in its own positive
width SVG panel. A numeric entity such as data-chars="&#x0302;" gives
the circumflex a readable key. Use normal page coordinates for drawing.
Give the attachment positions in font units, y up from the baseline.

    glyphry propose type --sheet extended.svg --from old.svg > art.json
    glyphry attach type positions.json --review art.json > fitted.json
    glyphry sketch type --review fitted.json --samples stacks.json --proof check.png

To find the combinations worth trying, use text from the project.

    glyphry attach type --samples stacks.json --review art.json > inventory.json

Omit --review to check the saved project. Inspect pairs for the host and
mark actually drawn, whether the design assigns that pair a position,
and which label numbers warrant review. Keep this report private. Save
the draft object alone as positions.json if its extend list is nonempty.
This suggests a 35-unit gap only for suspect, unassigned combinations.
Adjust it by eye, then use attach with positions.json above to validate
the proposal. Check incomplete and unchecked_marks separately. A draft
cannot supply missing artwork or account for every shaped cluster.

To extend the current set, give positions.json one or more groups.

    {"extend":[{"on":"ио","marks":"\u0301","gap":55},
               {"on":"nrs","marks":"\u0323","gap":60,"shift":-6}]}

Each mark goes on every listed host. The gap separates the actual ink
bounds vertically, in units from 1 to 1000. Combining classes 230 and
220 go above and below. Horizontal ink centres align by default. A
positive shift moves the mark right. An existing anchor on the mark
is reused. Each host can still have its own seat. Omit already placed
combinations and precomposed forms. Check the sketch for optical balance
and dot collisions. Revise the explicit positions in the proposed patch
before approval if necessary.

Partly composed text can need a substitution. For example, the inputs
ă and U+0323 can miss ặ even if fully composed and decomposed text
works. Draw all three characters and ask for the canonical pair.

    {"compose":["ă\u0323"]}

Find such pairs in the mixed section of attach --samples. It tests
alternate orders and intermediate forms of mapped letters with more
than one mark. Check issues and draw any missing components in draw.
Review mixed.recipe separately from draft. It includes the previously
accepted substitutions too. Recheck the words with neighbours.

Give this recipe to attach. Each two-character string must have a
single NFC letter. Glyphry derives that output, sets the mark advance
to zero and checks the exported substitution against the target.
The compose list replaces all earlier canonical pairs. Omit the field
to preserve them, or supply an empty list to remove them. A recipe
can also extend positions for other combinations. Never assign both
a position and substitution to the same pair. Try inspect with and
without --feature ccmp=0. Check normal words and the target app too.
For families, use the same pairs on both masters in any order. The UFOs
keep them too. Every static cut and sampled location must reproduce
the final drawing and advance, including when you export with --tnum.

For exact positions supply a list instead. This one puts a circumflex
on x and an acute on top.

    [{"mark":"\u0302","anchor":[150,240],"on":"x","at":[260,551]},
     {"mark":"\u0301","anchor":[120,240],"on":"\u0302","at":[150,450]}]

The anchor is a point on the mark drawing. Move that point to at on
the host. The host is either a Latin, Cyrillic or Greek base, or a mark
already attached to one. See outlines/editions/languages/positions.json.
A mark keeps one anchor across hosts. Keep it out of kerning and tabular
groups. Only attached marks get zero advance in the exported font.

Use --review for pending drawings. Omit it to revise an accepted set.
Each list replaces all positions. An empty list removes them and restores
the panel advances. The proposal must still pass preview and apply.

Each declared chain must shape directly as one letter with up to two
detached marks. A substituted precomposed form, contact, overhang or
line overflow blocks that chain. Only the declared placements are
checked. Inspect other spellings separately. To check a stack, compare

    glyphry inspect type/Crema.ttf "x̂́"
    glyphry inspect type/Crema.ttf "x̂́" --feature mark=0
    glyphry inspect type/Crema.ttf "x̂́" --feature mkmk=0

# Run a reading trial

Give a reader unfamiliar names before showing the intended spelling.
Use one to six trusted local fonts and a JSON array of up to 2048
nonblank strings. Each may contain up to 128 characters. For example

    glyphry audition first.ttf second.ttf --samples names.json --language ru --sizes 16,32,64 --proof private.html

For faces with different proportions add --match-height x or another
visible character. Glyphry scales each comparison to match that letter's
ink height in the first font. Add --measure 300 for a fixed 300 CSS pixel
slot. Scrolling keeps long lines readable. The key reveals actual sizes
and overflows. Each font's fit reports a whole CSS size for the entire
set, allowing left padding for overhangs. This estimate uses the shaped
outlines and advances. Test the result in the target layout.

For literal reading without supplying the font files or the hidden key,
use a numbered PNG. Give each reader just one image at original size.

    glyphry audition a.ttf b.ttf --samples codes.json --sizes 17 --proof first.png > first.json
    glyphry audition a.ttf b.ttf --samples codes.json --sizes 17 --rotate 1 --proof second.png > second.json

Try ["Зоя","Зара","3,5","3,8"]. Use up to 96 distinct samples in rows
of one per font. Group comparable strings together. Each row gives every
font one slot. Over as many rows as fonts, in complete blocks, each
font appears in each column once. Repeat with --rotate from 0 to one
less than the number of fonts for a different assignment per reader.
Keep the reports and original samples private. Verify permission to
share the visible content. Use one size in 8 to 96 px, default 17.
Height matching works here too. Omit --measure. This is an unhinted
rendering. Check the target browser or print layout separately.

Ask for the printed sheet ID and a literal reading in cell order.
For example, a reply could look like this with the actual ID.

    {"sheet":"0123456789","readings":["Зоя","3ара","3,5",null]}
    glyphry tally first.json reply.json --samples codes.json

Use null for skipped cells. Check by_font for counts of exact readings,
canonical equivalents, misses by one-based sample number and unanswered
cells. Score each rotation against its own report. Score identical
replies separately. A sheet ID can catch a mix-up but cannot verify
identity or independent judgment.

The private HTML embeds your font files and text. Keep it local.
Omit --proof for a JSON check alone. It lists font digests in input
order and sample numbers starting at one. Use missing_direct to review
raw characters missing from the cmap even when shaping succeeded.
Missing shaped glyphs or blank visible text stop a trial.

Look at same_ink. It groups distinct spellings that yield identical
outline commands at the same relative positions in one font. Identical
shapes can be deliberate or an effect of normalization. This check
misses near matches and equivalent drawings with different commands.
Check actual pixels in the intended renderer too.

The browser shuffles distinct layouts once per word. Matching
outlines with the same leading origin, advance and units per em share
a vote. Disable grouping to inspect rendering or hinting differences.
Use Differences only to skip unchanged samples. Give a reading or a
note, choose a line or a tie and save the review before closing the
page. A choice is a list of one-based font numbers, tie or null.
The fields rows and noteRows record the order at each choice and note edit.
The file includes sizes and key exposure. Notes may contain
private text. Everything stays local. The key hides
names for a casual reading trial. Anyone with the page can inspect it.

Save the JSON from audition along with the page. After collecting
reviews, use the original JSON and each downloaded response file.

    glyphry audition book.ttf bold.ttf --samples names.json --proof read.html > report.json
    glyphry tally report.json first.json second.json

Read by_size at the size used when the choice was made. choices lists
each selected row once with a count, including all its font numbers in
input order. The preferences total excludes ties, clicks on a single
matching layout, ungrouped choices when equal layouts were separated
and decisions after revealing the key. A later reveal leaves an earlier
choice intact. The revealed total counts samples ever revealed across
reviews. Unanswered samples have neither a choice nor a nonblank note.
Tally checks the fonts, settings, row orders and sample numbers. It
rejects duplicate files. Keep a record of who reviewed which sheet
separately. The files cannot establish reviewer identity or independence.

For one font, ask for only the transcription in the notes box. Include
the original sample file to score the last note entered before a reveal.
Editing the note after a reveal excludes it. A different file, even one
with different whitespace, fails the input check.

    glyphry tally report-one.json first.json --samples names.json

Transcriptions distinguish exact text, equivalent Unicode spellings and
other differences. Case and spaces count. misses maps each sample number
to the number of differing readings. Free text stays out of the summary.

# Compare stroke widths

    glyphry strokes Regular.ttf Medium.ttf Semibold.ttf Bold.ttf --letters SDOH --proof sections.html

Choose one to six exported fonts and one to 24 distinct characters.
The SDK reads the directly mapped outlines at the default location.
Use separate static cuts to compare weights. The JSON reports three
attempts on each segment at parameter values 0.25, 0.5 and 0.75.

Open the private page offline. Choose an edge near the detail in
question. A dot marks the departure and a line follows its inward
normal to the first exit from the ink. Compare to H or another
reference in the same font. Choose a reference stroke away from joins.
Use the arrow keys on a drawing to step through the sampled locations.
Save comparison downloads another HTML file with those sections pinned.
It includes outlines and font names. Keep it private.

Matching edges use the same segment count, starting and opposing
segment numbers and departure parameter. Check their positions visually.
Turning off linking lets you adjust each drawing independently. An edge
at a different index in another font may have the same visual role.

The JSON reports from and to in font units with y increasing upwards.
units is the distance. per_thousand normalizes it to a 1,000-unit em.
angle is the departure tangent in degrees modulo 180. divergence measures
the smaller angle between the two tangents. A covered edge, a cusp or
an ambiguous opposite vertex can leave a skipped sample. The distance
through a junction may span several strokes. Check both endpoints and
the actual text before treating a difference as a problem.

# Compare lookalikes

Use audition to find exact matches in a list of words. To inspect
similar shapes that differ in a few strokes, choose 1 to 64 pairs of
different spellings, one to eight characters per spelling. Save this
example to pairs.json and compare at intended reading sizes.

    [["3","З"],["Ш","Щ"],["rn","m"],["3оя","Зоя"]]
    glyphry distinguish shop/Shop.ttf --samples pairs.json --sizes 16,24,44 --language ru --proof check.html

Use --samples - to keep the input off disk. Only the optional offline
HTML includes the spellings. It contains sampled pixels and no font.
Inspect the colour overlay, switch to the common origin and compare
the actual sizes. A designer may want two scripts to share a shape.

The JSON report lists one-based pairs. Check skipped and issues before
using scores. For each size, phases are 0, 1/4, 1/2 and 3/4 px. Each
score compares the unhinted coverage of two full lines. identical
requires equal pixels at that origin. Compare advances separately.
at_origin gives the overlap ratio there. overlap uses the best
horizontal alignment within one eighth of an em or eight pixels,
whichever is smaller. shift moves the second spelling right when
positive. A null phase has at least one completely blank reading.

Choose one to six distinct sizes from 8 to 96 px. --axis, --feature
and --direction work as in inspect. Try both a short pair and a word.
A common suffix can dominate the overlap score. Ask a reader to
transcribe unfamiliar examples in the target layout.

# Set sidebearings

A sidebearing is the space between the outer edge of a drawing and
the edge of its advance. Fit the first sheet in an empty outline
project, after fixing any sketch errors and before kerning.

    glyphry bearings type draft.svg --target 120 --sheet fitted.svg --samples words.json --proof fit.png --patch first.json
    glyphry apply type first.json

Use the second command only after review. The first writes a fresh
editable master, a private before and after proof and an optional
conditional patch. It leaves the input and accepted project alone.
Keep fitted.svg for the next drawing pass. The SVG contains the
translations and widths. No side file is needed to build the font.

A target of 120 font units asks for 60 per optical side. This discounts
deep gaps like the open side of an L. The target can be 40 to 500.
Automatic fitting leaves about 20 units at an outer edge, ignores shifts
below four units and skips figures, symbols and tabular groups.
Use --tabular 0123456789 for aligned prices and --cutout white for white
paint used as an eraser.

Use --min-gap 44 alone to widen only narrow sides. Combine it with
--target 108 for optical fitting with a physical minimum. Half the gap,
rounded up, goes on each automatic edge, including one-unit corrections.
Review below_floor for fixed symbols, figures and manual choices. A
22-unit side on a letter cannot protect it from an 8-unit side on a
slash. Run clearance --all-pairs after fitting and after pair changes.

For more control try --set sides.json with or without a target. Give
both physical sidebearings in font units for each named group, using
the exact data-chars key. A null keeps that side as drawn. For example

    {"HН":[62,62],"OО":[45,45],"L":[null,28],"ж":[null,null]}

Adjustments round to whole-unit translations. Check after in the
report for actual sides. A contour change blocks the fit. Once you
accept a sheet, advances are protected. Try optical for pair changes.

# Optical spacing

Start with sidebearings you like on H O n o and Н О п о. Use an
accepted outline project. Try up to 64 short labels in the spacing
format below, with one script per line. Keep samples and proofs private.

    glyphry optical type --samples labels.json --proof fit.png --patch fit.json
    glyphry spacing type fit.json --samples labels.json review.html

Compare OLD and NEW at 24 and 64 px or use --sizes 18,36,72. The first
12 labels can appear in the PNG. A red + marks clipping. Inspect
profiles in the JSON for left and right sidebearings, mean interior
white space and filled area. A zero interior can mean a solid stroke.
The optical gap averages horizontal edge separation on 96 sections
between baseline and cap height. Deep recesses count less. The nearest
curve distance is an independent clearance check in font units.

By default each pair follows the case and script of its first letter.
The controls are HH, nn, НН, пп, ΗΗ and ηη, falling back to 14 percent
of cap height. Set --reference OO or --target 110 to change the goal.
To compare against distance alone use --method minimum-gap --min-gap 44.

If straight pairs look good but the fit pulls letters too close to a
crossbar, try --method restrained. When tightening, stop as soon as
the optical gap or the physical clearance reaches the reference target.
For example, if nn sets the target at 105, a pair with 89 units between
the closest curves will not tighten. Widening follows the usual optical
rule. Review skipped.already_close and the minimum for each suggestion.
This still leaves small gaps that were present before fitting.

    glyphry optical type --method restrained --samples labels.json --proof trial.png --patch trial.json

The default method is optical. The earlier --minimum-only and
--open-tight forms still select minimum-gap and open-tight. Choose
one method. Use --inherit separately.

To reduce the number and strength of edits outside the sample, try
a tuning file. For example, save this as touch.json

    {"version":1,"sampled_percent":75,"unseen_percent":55,"skip_unseen_lower_to_upper":true}

    glyphry optical type --all-pairs --samples labels.json --tuning touch.json --proof trial.png --patch trial.json

Choose both percentages from 0 (omit) to 100 (full strength). With
no samples every pair is unseen. The optional skip applies only to
unseen lowercase-to-uppercase transitions. Named words like McKay
keep the sampled setting. Use optical or restrained fitting. Review
selection for the eligible and selected counts in each group.

For a fit based on your own choices, list the pairs you have actually
reviewed in a version 2 file. Use the current project settings, or
include --review edits.json to use proposed spacing before applying it.

    {"version":2,"reviewed_pairs":["To","Ta","Te","Го","Гр","oo","on","nn"],"skip_unseen_lower_to_upper":true}

Each listed pair stays fixed, including deliberate zeroes. A missing
kerning entry counts as zero. Choose 3 to 2048 distinct same-script
letter pairs. Check the four tuning.groups in the report. The SDK
estimates how strongly to open and tighten, separately for lowercase
and other initial letters, from examples that would receive a suggestion.
A group with fewer than three such examples gets no automatic changes.
The fit stops if every group lacks examples. Check skipped counts,
minimum gaps, targets and the threshold. Use examples from both scripts
before trusting a transfer. Keep another set of words for reading.

Compare full_adjustment with adjustment. The threshold applies again
after scaling. The actual curves are checked again, so an opening may
need to be larger than the scaled amount to respect minimum clearance.
Protections on existing pairs, guards, joins and figures still apply.

The minimum applies to edited pairs. Close neighbours under the change
threshold can remain as drawn. After accepting a fit, scan it separately.

    glyphry clearance type --all-pairs --min-gap 44
    glyphry optical type --all-pairs --open-tight --min-gap 44 --limit 512 --patch open.json
    glyphry clearance type open.json --all-pairs --min-gap 44

This second proposal only increases separation. It includes single-unit
corrections and checks punctuation as well as letters. A low underscore
may have no horizontal samples in common with its neighbour. In this
case the optical fields are null. The two gaps still use actual curves.
Inspect deferred for edits beyond the limit. Joins, previous
choices and other skipped pairs stay protected. Resolve deliberate contact
or an existing value in the editor. A scan with zero unresolved concerns
is stronger evidence than an empty proposal.

Try a fit before accepting drawings with --review drawings.patch. OLD
shows the pending version. NEW adds spacing. A successful patch includes
the original proposal with its previous values and fingerprint. Existing
and pending hand adjustments stay protected, including pending deletions.

To extend exact values independently on each side, use --inherit sides.json.
A right edge is used on the first letter of a pair. A left edge is used
on the second. Each key names the donor. List the recipients together.

    {"right":{"Г":"Ґ","С":"Є"},"left":{"С":"Є","с":"є"},"exclude":["Ґє"]}

    glyphry optical type --review drawings.patch --inherit sides.json --min-gap 26 --samples words.json --proof pairs.png --patch combined.json

A ГС adjustment can reach ҐС, ГЄ and ҐЄ. A rule for С on the left alone
cannot change СТ. Give a recipient at most one donor per side. Keep the
recipe with your artwork. It expands to explicit pairs, with no automatic
link on later edits. Inspect blocked for conflicts with the minimum and
skipped for existing values, joins, insufficient rows or protected copy.
Change --limit when more than 64 adjustments are eligible.

A new accent can intrude into an inherited gap. Inspect the original
adjustment, relation, measured gap, closest points and any alternative
in blocked. Use --adapt with --inherit to allow smaller reductions where
the direct copy fails. Check alternatives for the changed values and
suggestions for the actual patch. This never reverses a reduction into
an increase. Use clearance on the proposal and review the affected words.

Suggestions must clear --min-gap 36 or a stricter label minimum.
Changes below --threshold 22 are ignored. Existing pairs, joins, guarded
labels and digits stay fixed. Use --all-pairs to include unsampled
same-script letters. The report ranks sampled pairs first. --limit 64
caps the patch. Limits range from 1 to 8192. The heuristic covers
direct horizontal Latin, Cyrillic and Greek. Check words at actual
sizes, especially close neighbours and decorations. It cannot judge
legibility. Zero proposed changes means no patch file.

Try changes in the editor, preview and apply the version you choose.
A patch is tied to the source revision. Refit after changing any drawing.

# Adjust pairs

Use an outline project with directly mapped letters. Preview at three
sizes in your browser. To try your own labels, save this as labels.json

    ["START","СТАРТ","PLAY AGAIN?",{"text":"TIME 08:30","guard":true}]

    glyphry spacing puzzle --samples labels.json pairs.html

Omit --samples to use examples from the project. Or use --samples -
to read private labels from stdin. Each label uses one script, up to
32 drawn characters. Use Latin, Cyrillic or Greek. Spacing accepts
a decomposed letter when the font shapes that spelling exactly like
its mapped form. The field retains what you typed. The HTML
includes your font and labels. Keep it private.

Open the page, choose adjacent letters and move the slider. Pin a pair
to keep it fixed in this session. B shows the original spacing. Guarded
labels protect digit and tabular character positions. The page blocks
a download while any protected position moves. Save a patch with Review
edits. The patch keeps proposed SVGs, changed pairs and the original
fingerprint. It omits labels and pins.

For optional optical fitting, open Review pins under the previews.
Save tuning file records the eligible letter pairs and their values
separately, including pinned zeroes. It skips intentional joins and
pairs in protected labels. Save changed spacing with Review edits too.

    glyphry optical puzzle --samples labels.json --review edits.json --tuning fit.json --all-pairs

The tuning file lists the expected values in reviewed_pairs order.
The CLI checks these against the proposed or applied kerning and stops
on a mismatch. Omit --review once you have applied the patch. Check
the lettering again after any redraw. The values only check spacing.

With new drawings, B shows Base. This is the old artwork and spacing
with the new pages at their natural widths. It lets you test labels
that would be missing from the original font.

You can also specify absolute values in font units. For the first line
of this example, save {"TA":-125,"ТА":-115} as values.json. To remove
an existing adjustment, set its value to null. Omit unchanged pairs.

    glyphry kern puzzle values.json > pairs.patch
    glyphry preview puzzle pairs.patch "START СТАРТ" pending.svg
    glyphry preview puzzle pairs.patch --fonts candidate
    glyphry apply puzzle pairs.patch

For repeated values, put a group recipe in the same file. This also
works with --kern on a new sheet or proposed drawing.

    {"version":1,
     "classes":{"round":"COQ"},
     "rules":[["TV",{"class":"round"},-30],["ТГ","ОС",-26]],
     "pairs":{"TQ":-20},"keep":["VQ"]}

Each rule lists first characters, second characters and an absolute
adjustment. Use a string or a named class on either side. Try at most
100,000 combinations per file. This sets TC, TO, VC and VO to -30,
TQ to -20 and four Cyrillic pairs to -26. VQ keeps its previous setting,
including no adjustment. Keep different scripts in separate rules.

Equal group values are skipped on a later visit. If two rules disagree,
or a rule would change a previous choice, name the pair in keep or put
the intended value in pairs. Explicit pairs follow the ordinary single
pair rules, including null for removal. Keep the recipe alongside the
artwork. The patch and the stored project contain explicit changes only.

Use version 2 to keep editable rules in a private source kit. Reopen the
recipe with `glyphry kern DIR --recipe > fit.json`, revise a rule in that
file and pass it to `kern` or `propose --sheet ... --kern fit.json`. A
pair in `pairs` is hand-set even if it matches the rule. A plain pair
edit to a tracked pair also pins it. When migrating a concrete value,
list it in `adopt` to let a matching rule own it, or in `keep` to retain
it as a hand-set choice. Removing a rule member removes its rule value.

Use a downloaded patch, a kern proposal, or a pending SVG proposal. You
can include drawing and pair edits in one review. To continue adjusting
an unapplied patch, use

    glyphry spacing puzzle pairs.patch --samples labels.json again.html

The magnifier estimates the shortest ink gap between the selected letters.
A dot locates contact. An exclamation point flags a fit to review. The
chain marks a deliberate join. Run glyphry clearance --help to set minimum
gaps and joins. Check the patch and the candidate in your app before applying.
After any hand edit, start a fresh review. The source fingerprint covers
outline.json and every drawing.

# Measure the gap

A wider stroke can touch its neighbor without moving either letter. For
an outline project, save your headings and scores in labels.json, e.g.

    [{"text":"TOO","min_gap":40,"joins":["OO"]},{"text":"980790","guard":true},"СТАРТ"]

    glyphry clearance puzzle --samples labels.json
    glyphry propose puzzle T new.svg > edit.json
    glyphry clearance puzzle edit.json --samples labels.json --proof detail.svg

Supply 1 to 1,024 labels with 1 to 32 drawn characters each. Above
64 labels the proof shows up to 12 priority details with
one-based label numbers. The report covers all occurrences. Add
--min-gap 44 after --samples labels.json for a shared minimum. A
stricter per-label min_gap wins. Declared joins stay intentional.
Use Latin, Cyrillic or Greek, one script per label. A base and its accents count
as one if they shape exactly as the mapped letter. The pair keys and
indices refer to those drawings. A string
checks for unexpected contact. min_gap sets a minimum in font units
(1,000 per em). In joins, name pairs that should touch or overlap in
this label. An opened join counts as a concern. guard checks that digits
and tabular characters stay put. Use --samples - for stdin.

To check the whole kerning table even when your examples miss a pair

    glyphry clearance puzzle --kerned --min-gap 26
    glyphry clearance puzzle edit.json --all-pairs --min-gap 26 --proof closest.svg

To open tight pairs without tightening others, try a proposal on
the accepted project. Use the same minimum as your scan.

    glyphry optical puzzle --all-pairs --open-tight --min-gap 26 --limit 512 --patch open.json

If a new patch was written, rescan it before applying. Review skipped
and deferred pairs. Inspect protected manual adjustments separately. See
glyphry optical --help for details.

Use --kerned for one line per existing or proposed adjustment, including
removals. --all-pairs also tries unadjusted neighbors among supported
letters, numbers, punctuation and symbols. It excludes space and pairs
of letters from different scripts. coverage.checked counts the ordered
pairs. coverage.clear_by_bounds counts unadjusted pairs with enough
horizontal separation in both versions. The rest get individual lines.
Up to 1,024 characters and 65,536 detailed pairs fit in this scan.

Both modes check for contact by default. --min-gap also flags narrow
gaps. A clean scan can still leave wide holes in LT or ТА. Inspect the
words in glyphry spacing. A Latin A and Cyrillic І can end up in
separate runs, so check the scripts before adjusting a lookalike pair.
The optional SVG shows up to twelve details with problems first.
Check intended joins, score positions and distant overhangs separately
using --samples.

For additions, the comparison font includes the new drawings before
pair adjustments. The report lists them in baseline_additions. The
font_sha256 field then describes that comparison font.

Check the current project alone, or add a pending drawing or kerning
patch. Neither command writes the project. The report measures the
compiled contours at shaped origins. Lines start at 1. Each pair's at
array gives two character indices starting at 0. Look under current and
candidate for relation, gap and any concern. The left and right points
use the first origin, positive y up. For overlap they indicate shared ink.
Distant overhangs appear if they make contact in either version.

With a patch, concern_changes counts occurrences introduced, worsened,
remaining and resolved. Check each pair's change. A narrowing short gap,
a widening gap in an intentional join, or a change from short gap to
touch or overlap counts as worse. So does contact becoming overlap.
Remaining includes improvements that still miss the goal and uncertain
changes in contact. Compare current and candidate to see the details.
The SVG prioritizes new or worse concerns over inherited ones. With
additions the comparison already includes their unadjusted drawings.
Always check total concerns and score movement as well.

Review concerns and protected_scores_moved for the candidate, or the
current project if no patch was supplied. Counts are advisory and leave
the command successful. Add --proof NEW.svg to see one detail per label,
prioritizing concerns, fixes and changed pairs. A ring locates the detail.
Check uncertain results by eye. The spacing page estimates editable
pairs only. Check your final patch here, then look at the text at actual
size. Keep reports and proofs private. They include your lettering.

To review an exported single-axis TrueType family

    glyphry clearance Cuts/Variable.ttf --all-pairs --min-gap 36 --proof family.html
    glyphry clearance Cuts/Variable.ttf --samples focus.json --min-gap 36 --proof detail.html

Scan the endpoints, default and quartiles, plus the standard weight or
optical size cuts in range. The report lists possible contact first, then
gaps more than one unit short and finally smaller deficits. Within each
group, pairs with clear endpoints come first. The within_one_unit count
is included in concerns. Click a pair for enlarged contours and a gap chart. The
dashed line marks your target. Use the slider to inspect each location.

Then focus on a few strings like ["TO","AA","ST"]. This also measures
each integer coordinate on axes spanning up to 1,024 units. The report
keeps passing pairs in controls. Use up to 16 distinct adjacent pairs
per study. Both commands shape each pair in isolation from directly
mapped spacing characters. The broad scan uses up to 512 such characters,
with the same script exclusions as --all-pairs on a project. No contextual
lines, marks, optional features or join exceptions. Check those separately.
Sub-unit differences can come from rounding. Unsampled locations may
be tighter. Rebuild from edited masters and compare the same focus strings.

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

# Check a revision

    glyphry check old.ttf new.ttf plan.json --samples labels.json --proof revision.html

Require the exact drawing, coverage and horizontal metric changes in
plan.json. Require unchanged line metrics and complete labels with the
same positions and clusters under the selected shaping settings. Pass --samples - for
a JSON array on stdin. Omit fields that should have no changes.

For a longer foot on 1 with the same advance, an example plan is

    {"version":1,"redrawn":["1"],"metric_details":{"1":{"advance":[545,545],"left_side_bearing":[87,78]}}}

Use added, removed and redrawn arrays of individual characters. Read
both metric pairs in [before, after] order from glyphry compare. Review
the measurements before approving them. A metric name alone is never
enough. For unchanged drawings and metrics use {"version":1}.

If a redraw must stay inside exactly the same footprint, include
"preserve_ink_bounds":true. This compares extrema of the actual curves
for each redrawn mapping. Stored boxes include off-curve handles and
can hide a changed edge. Inspect changed_ink_bounds for the original
and revised [left,bottom,right,top] in font units, or null for no ink.
Differences up to 0.0000001 unit are treated as numerical noise. Omit
this field when any of those four edges can move.

A mismatch returns JSON on stdout and exits 1. Compare unexpected and
missing change sets, wrong_metrics and actual.metric_details. The lists
incomplete_before, incomplete_after and shifted use zero-based sample
indices. One missing letter does not suppress other labels. A changed
kern can move a label even if no direct mapping changed.

Check a variable font at each weight you intend to protect. A change
confined to Bold can leave the default drawing intact.

    glyphry check old.ttf new.ttf regular.json --samples words.json --axis wght=400
    glyphry check old.ttf new.ttf tip.json --samples words.json --axis wght=625 --feature tnum=1 --language vi --proof tip.html

Use the label options after --samples and before --proof. Coordinates
select the outlines, metrics and labels. Features, language and direction
apply only to labels. Both files must accept every requested setting.
Read settings.axes for the resolved coordinates in each variable font.
Omitting --axis checks each default. A pass covers one location. Use
separate expectations where the expected changes differ.

For several locations, put the checks in one version 2 plan.

    {
      "version": 2,
      "axis": "wght",
      "cases": [
        {"at":[400], "expect":{"version":1}},
        {"at":[550,625,700], "expect":{"version":1,"redrawn":["E","F"]}}
      ]
    }

    glyphry check old.ttf new.ttf weights.json --samples words.json --proof weights.html

Each expect value is an exact version 1 plan. Include up to 32 distinct
locations on one axis. Add optional "language":"vi" and "features":{"tnum":1}
in the outer object. Omit command-line label options with this plan. Other
axes remain at each font's default. Identical normalized locations in both
fonts count as duplicates. The report lists locations in plan order. A
mismatch anywhere exits 1 after checking all locations. The local proof
opens on the first failure. Select a weight to follow the same drawing
or line. For more than 48 MiB of combined proof data omit --proof. A pass
covers only the chosen settings and labels.

The optional HTML proof shows original and revised drawings at the
same origin. Click a join to magnify it. Compare the overlay and both
versions at a reading size. A sample can show new shapes while its
placement stays identical. The changed samples filter compares visible
paths and positions, independent of glyph numbering. Samples to check
lists incomplete or shifted lines. Inspect All characters for controls
like the custom zero. Drawings are unhinted.
The proof contains private text and outlines. Keep it local. The JSON
omits sample text with or without the proof. Above 4096 mappings per
font or 2048 samples of up to 128 characters, omit --proof.

# Check two exports

    glyphry compare old.ttf new.ttf
    glyphry compare-text old.ttf new.ttf "TIDE / ПРИЛИВ"
    glyphry compare-text old.ttf new.ttf --samples labels.json

Compare checks direct drawings, advances and left bearings at defaults.
Use compare-text to check actual advances, offsets, visual cluster ranges
and line metrics after shaping. Supply a label or a JSON array of labels.
Use --samples - to read JSON from stdin and keep text off the command line.
Each advances pair is [old, new] in font units. Changes use zero-based
sample indices and UTF-8 byte ranges. A mismatch returns a report on stdout
and exit status 1. Invalid or incomplete samples give a diagnostic on stderr.
A different drawing with identical positioning can pass compare-text.
Run both checks for a redesign. You can use the same JSON file as spacing
and clearance. Compare-text reads the text of each object. Check joins,
ink gaps and score guards separately with glyphry clearance.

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
To try a pending change in a game, web page or design tool, use

    glyphry preview . group.patch --fonts try-it

Choose a new folder for each option. It gets the actual candidate TTF and
the rights or license notice. A family includes all cuts and family.css.
The original source and previous build stay untouched. Keep draft fonts
private. After apply, compare the reported sha256 for each font with the
one you tested.
Recheck against the current project whenever the source changes.

# Share accents

For outline projects, draw a shared accent in the sheet and use
glyphry sheet --help. Use the compiled proof to try both spellings.
The accents and compose commands work with pixel grids.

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
baseline. Row 13 (index 12) starts below it. Draw the slant or use glyphry derive --help.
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
To follow a donor drawing across styles, run glyphry derive --help.

# Derive related styles

Start with an independent upright drawing and keep chosen styles in sync.
For a fresh two-style family, create two small files before applying A.

    glyphry init trail "Trail" --styles Regular,Bold
    cd trail

In changes.json keep only the Regular key. Save this as cuts.json

    {"Bold":{"from":"Regular","embolden":1,"track":"A"}}

Run the following commands and check A at its intended size.

    glyphry derive . cuts.json changes.json > first.patch
    glyphry preview . first.patch "A AA" first.svg
    glyphry apply . first.patch

Keep cuts.json beside family.json. Put the next Regular edit in a new
changes file and run derive with the same rules. Each proposal pins the
family and carries the rules used to make it. Use fresh output paths.
Build uses the accepted rows in family.json. Derive and apply together
make a new revision of these rows.

Use track for characters that should follow their counterparts in from.
Write one character per drawing, including a literal space if needed.
Existing tracked rows must match the rule before the edit. Omit hand
cuts and same-style links. Add new links like "А":"A" in each style.
Derive includes all existing links that will change. Review them in
the patch. To make a local exception, first remove the character from
track and put its new rows in that style in the changes file. Include
spacing in the usual art and spacing maps. See glyphry propose --help.

Embolden spreads ink right. For an incline use an array of 16 offsets
from top to bottom. The following rule moves the top six rows two
cells right and the next three rows one cell right.

    {"Italic":{"from":"Regular","track":"AB",
      "offsets":[2,2,2,2,2,2,1,1,1,0,0,0,0,0,0,0]}}

The width grows by embolden plus the largest offset. Set pad to choose
the extra columns for offsets yourself. Clipped ink is an error.
Set slope and match_advances separately in family.json. A BoldItalic
rule can start from Bold, including its independent drawings.
Preview and apply report derived rows, changed links, local drawings
and preserved exceptions under derivation. Look under check_strokes for
possible broken diagonals and closed gaps. Components counts separate
groups of edge-connected ink in the source and result. Joined_rows
lists rows with fewer ink runs, counting from 1 at the top. Intentional
joins are fine. Inspect the result in a proof.

To paint a related set, open a derive patch in Studio. For accepted
drawings, open the rules without a pending proposal.

    glyphry studio . --cuts cuts.json draw.html

Try a private-use symbol by entering its code, such as U+E071. Select
Insert to put the symbol in your sample. Derived drawings follow the
source as you paint. Editing one directly makes it independent.
Review the shared changes and download the updated cuts.json if offered.
Keep the new rules with the accepted patch for the next edit.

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
After accepting a redraw of 7 in a static repair project, update a kit
made from that same project. Keep the existing report, base.ttf, OFL.txt,
font.css and font.woff2. List new page assets and extend "required" as
needed. Name each changed character once. All must be in the web selection.

    glyphry web-update new-kit/recipe.json my-project 7 next-kit

Check the ttf and woff2 comparisons, then the kit report. Use a fresh
web export for intentional changes to coverage, layout or names.
The compiler never infers assets or test strings from a page.

Try http://127.0.0.1:8000/ in your browser while running

    python3 -m http.server --bind 127.0.0.1 --directory new-kit 8000

Deploy font.css, font.woff2 and OFL.txt together. Keep the editable source
and recipe. The CSS alias does not change the internal family name.

# Set a label in your own illustration

    glyphry paths face.ttf 'ИГРА 00' > title.json
    glyphry paths variable.woff2 'AV 03' --axis wght=680 --feature tnum=1

Use the flags from inspect. This returns the inspection report plus paths,
a map from decimal glyph ID to SVG path data in local font units. Iterate
glyphs in the given order. Translate paths[g.id] by (g.x, g.y_offset).
The x already includes x_offset. A null path is a blank. Its advance has
already been counted. Wrap the group in translate(left baseline) scale(s -s)
where s is your font size divided by upem. Keep a whole byte..byte_end
cluster together when bending a title around a curve.

Provide 1–256 Unicode scalars on one line. Missing shaped glyphs or
undrawable letters fail. Use inspect or proof to locate the gap. Check
the font terms before distributing outlined text.

# Reports

Shape a single horizontal label. Scripts and directions can mix.
Pass an optional base direction and language at the end of inspect,
proof or preview. Use a BCP 47 language tag for the whole line.

    glyphry inspect face.ttf 'Player Љуба' --language sr
    glyphry inspect face.ttf --samples labels.json --language vi
    glyphry proof face.ttf 'سلام 12:34' clock.svg --direction rtl

    glyphry inspect variable.ttf ''
    glyphry proof variable.ttf '11:00' clock-2.svg --axis wght=550.5 --feature tnum=1

For a collection, pass --samples with a JSON array of 1 to 4096
single-line labels, up to 256 characters each. Use - to read stdin.
The report omits the original text. Keep it private. Code points,
byte ranges, widths and file digests can identify a sample.

Inspect each distinct spelling in labels in input order. The first
item for each label is the original, even if neither NFC nor NFD.
Each forms array lists equivalent spellings checked in that item.
All byte ranges refer to that spelling. Top-level issue lists use
one-based label numbers. Inspect is informational. Check complete
and incomplete to catch missing glyphs or visible text without
outlines across the original and both canonical forms.

Check different_layout for changes in direction, glyph IDs, advances
or offsets between complete spellings. Different IDs can still draw
the same picture. Check outside_line for glyph boxes above the ascent
or below the descent in font units. These boxes include control points.
Verify clipping and fallback in the target app. Review unchecked_marks
and review_marks even on a complete font. Try inspect on an individual
line for the full positioned glyphs.

In a batch the accents list identifies shaped clusters with canonical
combining marks, including precomposed input. A single_glyph has no
separately placed mark to measure. An unresolved cluster appears in
unchecked_marks. For positioned marks, reference and mark are zero-based
glyph indices. Check vertical_gap and horizontal_overlap between actual
curve bounds. A positive center_offset puts the mark centre to the right.
Distances are in font units. The reference is the previous glyph on the
same side or the base. It need not be the OpenType attachment parent.

The batch checks directly identifiable Latin, Greek and Cyrillic bases
with marks above or below, including a canonical prefix that shapes as
one glyph. Nonpositive gaps or overlap go to review_marks alongside
simple mark warnings. A deliberate side-by-side accent can trigger one.
Check the actual ink. A clean report cannot establish attachment or legibility.
Try the same samples with --feature mark=0 or --feature mkmk=0.

    glyphry inspect face.ttf --samples labels.json --language el --proof spelling.html

The optional offline proof contains the complete font, labels and
outlines. Keep it private. Filter by issue or find a label with #12.
Choose a spelling and select a mark to see its bounds in context.
Negative horizontal overlap means a horizontal gap. A negative vertical
gap can indicate overlapping boxes or a misplaced mark. Use the slider
to compare the spellings in your browser. That preview can substitute
another font. The enlarged paths above use only the inspected file.
For a large study split the set or omit --proof.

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

# Redraw a licensed letter

Start a static Regular TrueType derivative under a new family name.
Check the original OFL notice, reserved names and attribution first.

```sh
glyphry init lights "Sea Lights" --from arcade/port/PortPicnic.ttf arcade/port/OFL.txt
glyphry build lights
glyphry redraw lights 0 zero.svg
```

Edit a copy of zero.svg. Preserve the page, viewBox, advance, left
bearing and all four control bounds. Use one solid compound path. For
locked Inkscape guides, use `glyphry redraw lights 0 master.svg --inkscape`
and save the edit as Plain SVG. Keep the art separate until review.

```sh
glyphry propose lights 0 changed.svg > redraw.json
glyphry preview lights redraw.json "O01-700" review.svg
glyphry preview lights redraw.json --fonts trial
glyphry compare lights/SeaLights.ttf trial/SeaLights.ttf
glyphry compare-text lights/SeaLights.ttf trial/SeaLights.ttf "O01-700"
```

After review run `glyphry apply lights redraw.json`. Redraw again into a
fresh file to reopen the accepted SVG. The source font stays intact.
Only independent, unhinted glyphs are eligible. The tool rejects shared
mappings, composites and their components, substitution outputs and
unsupported rendering or point references. It leaves existing kerning
and shape substitutions in place. Check the result in context.

# Edit a static UFO

    glyphry ufo type NewCopy

Use this for one accepted outline project. Choose a new folder. Keep
Original.ttf and the accompanying rights notice with Regular.ufo.
Open this independent snapshot in a UFO 3 editor. It contains quadratic
outlines, character mappings, advances, kerning, anchors and contextual
repeats. Each shared drawing becomes separate glyphs. The original
project keeps its SVG construction and review policy.

Rebuild an untouched control first. Supply your own JSON string array
as labels.json. With fontmake installed in a separate environment, run
these commands in NewCopy.

    fontmake -u Regular.ufo -o ttf --keep-overlaps --output-path Control.ttf
    glyphry compare Original.ttf Control.ttf
    glyphry compare-text Original.ttf Control.ttf --samples labels.json

Use fresh output names after edits. Compilers can change positioning,
especially around combining marks. Check actual shaping and rendering.
Edits in the UFO stay independent of the Glyphry project. Use pack to
keep editing the original construction or weights for a family.

# Interpolate a family

Check two sheets before applying either of them. Use a project with
the intended page grid. Resolve any invalid panels with sketch first.

    glyphry masters type --sheets light.svg heavy.svg --proof points.html
    glyphry masters regular bold --proof accepted.html

The first command compares only the supplied artwork. It applies the
same --cutout color to both sheets if requested. The second compares
two accepted projects including independent pages, paired adjustments
and family settings. Neither calls Python or writes font files.

The JSON lists automatic alignment, the first unresolved difference
per affected character and three whole-drawing checks at 25%, 50%
and 75% where commands match. Separate contours also get an adaptive
contact check down to the normalized axis grid (16,384 intervals). It
does not rule out every self-intersection within one contour. For an
intermediate failure, percent selects the position and svg gives the
local point when available. Inspect the magnified detail. To jump to a
specific location, choose Weight or Optical size under Read as and
enter the value. Matched letters keep that position when switching
drawings. Return to reported position restores the contact.
New exports stop on a failure. An older kit can reopen with
interpolation_warning so you can repair the original masters.

For structure issues, at gives a one-based contour and command
including the initial move. Each endpoint gives the command type and
local SVG coordinates. End denotes a shorter contour. The proof shows
both sets of points and either a slider or an overlay. A mismatch
returns status 1 with JSON on stdout and the requested proof. Check
summary for other issues. Missing visuals, rights changes or malformed
sheets may instead prevent the comparison. Family export still verifies
the compiled cuts and features.

    glyphry sizes text display new-sizes --samples titles.json

Draw a small text master at 12 pt and a display master at 72 pt.
Use the same family, page, contour structure and mappings.
Glyphry builds a continuous opsz axis and Text, Subhead, Headline and
Display cuts at 12, 24, 48 and 72 points. The default is Text. All four
keep regular weight. Open sizes.html to match each size explicitly, try
the browser’s automatic optical sizing or enlarge the cuts together.
Use --tnum for tabular alternates. The same master checks apply to
weight interpolation. Each export supports one axis.

    glyphry weights regular bold new-family --samples titles.json --tnum

Start with two different outline projects for the same family. Match the
rights record, vertical settings, characters, tabular group and
order of mark rules. Advances, adjustments and anchor coordinates can vary.
Fit kerning separately on each master. If only one master adjusts a pair,
the other contributes zero. Review implicit_zero_pairs in masters and
report.json. The first and second lists identify zero adjustments in
input order (Regular then Bold, or Text then Display). This
leaves both projects intact. The staged tables and exported UFOs use
the union of the two lists. All pairs are checked at every sampled cut.

When both masters have identical partners and adjustments for several
letters, the exported family can share a kerning class. See kerning_classes
in report.json for counts on each side. Edit individual pairs as usual.
A single exception at either end splits the affected class on rebuild.
The source projects and UFOs keep every adjustment separate.

Draw corresponding contours in the same order with the same start points
and commands. Use filled lines and quadratics for control over point count.
A changed stroke expansion can break correspondence. The exporter
can reconcile a missing closing line, exactly collinear extra line points
and a unique cyclic match of the command pattern. On matching command
lists, a polygon can still twist between the endpoints. For rings of
3 to 256 edges the SDK also compares travel of corresponding points.
It changes the staged start only with at least four times less RMS travel
and a margin of more than two over the next choice. Check point_travel
entries in alignment, especially if a rotation is intentional. It never
changes the SVGs. Review the intermediate shapes in the masters proof.
Contour numbers start at one. second_start_offset counts edges after
simplification. removed_collinear lists removals in both masters. There
is no endpoint approximation.

A sheet union can put a separate accent before its stem at just one
endpoint. For 2 to 64 contours the exporter can match isolated contours
whose original command lists were incompatible. Each match requires
unique overlapping control bounds with identical commands and direction.
The combined bounds must stay clear of all other contours across both
cuts. Review isolated_contour entries. The one-based second_contour
identifies the original ring in the second master. A matched contour
keeps every endpoint. Counters and ambiguous orders still need review.

Named icons are
unsupported. The optional --tnum builds centered alternates for ASCII 0–9.
Use up to 32 sample strings. Glyphry checks for missing ink after shaping
each line at every tested location. A decomposed spelling can work even
if an individual mark has no direct mapping. Open weights.html offline. Move the
slider and switch the lower proofs between static cuts and the variable.
For an editable handoff of the pair, see glyphry pack --help.

The new directory carries the source notice. Keep private drafts private.
Check Regular, Medium, Semibold and Bold against Variable.ttf at 400, 500,
600 and 700. The exporter also samples 475, 550 and 625. It checks contours,
advances, kerning, mark positions and requested tabular digits. Review
counter size, uneven joins and poor spacing yourself. Unsampled locations
can still have problems. Use the variable or the static set for installation
to avoid family name conflicts.

Keep both Glyphry projects for another revision. Sources/Family.designspace
and two UFOs are an independent editable fork containing the compiled
quadratic shapes, advances, native kerning, anchors and figure alternates.
They lose SVG construction, sharing and proposal history. Edit that fork
in a UFO editor and rebuild with fontmake. Changes there do not flow back.

# Original web kit

For your original private SVG outline projects only. Keep licensed inputs
on the OFL route. Ask the owner to supply attribution, intended_use and
terms as three nonblank strings in terms.json. Use the complete terms
for local TTF production and the intended WOFF2 use.

    glyphry web-review regular terms.json > review.json

For a variable face append --bold bold and optionally --tnum before the
redirection. Give the exact record to the owner for review. It starts
with approved set to false. Only the owner or an authorized representative
should change that value to true, keeping everything else intact. Store
their approved copy separately. This records a decision. Glyphry cannot
verify authority or interpret legal terms.

    glyphry web-original regular approval.json new-kit
    glyphry web-check new-kit --approval approval.json

Repeat --bold bold on web-original for a variable face. A new revision
needs a fresh review. Keep the source project private and unchanged.
Keep approval.json and base.ttf private too. Review web/ locally. It
includes the complete web font, CSS, test page and TERMS.txt. Observe
the stated scope and obtain separate permission before publishing.

# Give repeated letters alternatives

    glyphry repeat type O wink.svg Т folded.svg > faces.json
    glyphry sketch type --review faces.json --samples words.json --proof wink.png
    glyphry apply type faces.json
    glyphry redraw type --repeat O second.svg
    glyphry repeat type --remove O > plain.json

Use a finished SVG page of the same width and height as the base. Use
prepare --unite on overlapping strokes first. Pass --review PATCH last
to combine a repeat with a pending proposal. The calt feature alternates
every second copy in an uninterrupted run of the same letter, leaving
the ordinary Unicode drawing and advance intact. Inspect the shaped
sample lines with calt on and off. The report lists changed glyph indices
starting at zero. An explicit --hide compares only the base artwork.

Supported for static outline projects with Latin, Greek or Cyrillic
letters without attachment rules. Adjusted pairs inherit kerning and are
checked for new contact. Optical and clearance advice still measures base
drawings. Inspect the final word at reading size. Keep the editable SVG
alternates with outline.json in a standard pack. Use --feature calt=0
with inspect or proof for a control.

# Check detail at use size

    glyphry detail type --letters AHMOT --sizes 16,24,32,48 --proof close.png
    glyphry detail type --review edit.json --letters AHMOT --refresh close.png

Omit --letters to check every group. Choose one to four sizes from
8 to 128 pixels. The report includes all closed contours and repeat
drawings. Inspect up to 48 groups in the PNG. Each row marks its weakest
contour on the left and enlarges the actual unhinted pixels on the right.

At each size the SDK tries four horizontal positions a quarter pixel
apart with the baseline fixed. For each ink boundary or white counter,
it measures how strongly at least one pixel carries that tone within
the contour. Red means no pixel reached half coverage at one or more
positions. Check svg_bounds in the source page and inspect the result
in the actual application. Engines, hinting and device scales differ.
This does not measure recognition, open apertures or fine strokes that
share a contour with heavier ink.

# Compare several SVG edits

    glyphry sweep type choices --part nap --attribute stroke-width --values 20,25,32,38,44,50 --samples words.json --sizes 24,64

Start with an accepted sheet. Pick an SVG id with --part or one exact
panel with --group. The selected element and its descendants must
contain exactly one explicit value of the chosen attribute. Use a
plain numeric stroke-width, r, rx, ry, cx, cy, x, y, x1, y1, x2, y2,
width or height. Try up to 12 whole values, six short labels and four
sizes. To try the values on an edited copy, supply both --sheet ART.svg
and --from BEFORE.svg. Keep the repertoire and advances unchanged.

Open choices.png beside report.json. The first line is the accepted
design. Each option shows the samples and counts missed pixel positions
in the changed groups before and after. Inspect contour count changes
even if misses decline. A counter could have closed completely. Invalid
options get diagnostics. Review a valid option with sketch --review
choices/03.json or edit choices/03.svg. Apply only one numbered proposal
to this revision. No choice is applied automatically.
