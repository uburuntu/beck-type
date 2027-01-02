# A large outline font through its second edit

[Roadmap C49](../PLAN.md#current-sequence) asks where an artist loses time between drawing a letter and reading it in context. Use one original, single-weight display face. The following are proposed tests with synthetic artwork and names. Use fresh inputs. Record which reported failures you can reproduce on the current build.

Start with a small failing example for each issue. Then try close to 500 drawing groups, over 500 mapped characters and several thousand pairs from class rules with manual exceptions. Include European Latin, Russian, Kazakh and Kyrgyz letters, shared shapes, non-uniformly scaled strokes, white cutouts, accents and a hand-edited exception. Make the names exercise distinctive letters such as Ә, Қ, Ұ, Ң, Ө and Ү. Measure setup, first useful proof and complete rebuild separately on the same machine. Compare rebuild time with the previous version on identical input. Count attempts and workarounds. Compare repeat builds from clean inputs byte for byte.

## 1. Know whether the sheet can work before fixing its curves

The [sheet reader](../crates/glyphry/src/outline/prepare/sheet.rs) accepts 512 groups within 256 KiB. [Sorrel](../outlines/sorrel/#a-vietnamese-cookbook-chapter) already reopens 338 groups. Test the group and byte boundaries independently, including many characters sharing one drawing. Check that a realistic sheet survives sketch, review, apply, pack and reopen. Use the measured constraint to decide whether to change a limit or support several masters.

Try replacing the accepted sheet with only the new letters. Give one of them a bad contour. With and without `--from`, the artist should learn immediately that the proposed replacement drops existing groups. Report actual and allowed counts or bytes when a limit is exceeded. For a replacement, show representative missing groups and the [separate-page route](../outlines/#start-a-typeface-from-scratch) using `prepare --unite` then `propose --add`. Distinguish a stale original from an attempted extension. Respect allowed splits and detached edits. Once membership is valid, show all independent drawing failures together.

### Reproduced on Linux

Run `python3 -B qa/sheet_limits.py` with the installed CLI on PATH. This
[capacity control](sheet_limits.py) uses rectangles and pads the document
with spaces. The 512 groups include one shared by 65 characters. At
262,144 bytes two sketches produced identical proposals. After review,
apply, pack and unpack, the TTF, manifest and SVG matched byte for byte.
A 513th group in a shorter file and a single excess byte in the original
each stopped before the proof. These numbers say nothing about the cost
of resolving 512 complex drawings.

For a [second control](../crates/glyphry-cli/tests/sketch.rs), offer only
a self-crossing Ә against a sheet containing Latin A and B and Cyrillic А.
Previously Sketch showed the bad contour without the missing mappings.
Now both Sketch and Propose report three missing characters in two groups,
with or without a matching original. A stale original takes precedence.
Restoring the groups exposes separate failures in Ә and Ұ in the same
sketch. On Selvedge Regular the replacement would drop 283 characters
across all 265 groups. The independent zero still belongs to its own page
edit. Keep the [page route](../outlines/#which-command-comes-next) for
extensions that do not belong on the master.

The [dense-draft replay](large_draft.py) combines the Selvedge, Crema and
Lintel drawings and adds synthetic Kazakh and Kyrgyz controls. The
151,218-byte sheet has 496 groups and 565 mappings, including shared
drawings, scaled strokes and cutouts. Two sketches gave the same
proposal and candidate digest. In the Linux replay the proofs took
13.6 and 16.3 seconds. Apply took 11.6 seconds and pack and reopen took
about eight seconds each. The reopened TTF, source sheet and manifest
matched byte for byte. The class recipe expands to 8,944 accepted pairs.

Two of seven labels exposed missing É, ô and combining acute. The second
edit from the reopened kit adds just those three drawings, including the
acute for decomposed É. The resulting sheet has 499 groups, 568 mappings
and 151,995 bytes. All seven labels pass and all 8,944 pairs survive
another pack and reopen. The added drawings are synthetic coverage
controls. Their visual design still needs review.

The reopened draft's live sketch also drew all seven labels in WebKit
26.5 on Linux. Its raster matched the reopened TTF loaded separately
and differed from forced fallback for each label.

The seven labels exercise 33 drawing groups. Of the 568 mappings, 405
are private-use characters. The synthetic Ұ and Ү share identical artwork. Use
this sheet to measure scale. Assess legibility separately with distinct
letterforms and native readers.

## 2. Draw a base once and keep its accents editable

[Mark attachment and canonical substitutions](../outlines/#combine-marks-on-the-baseline) handle shaped text. The [existing substitution](../crates/glyphry/src/outline/attachment/recompose.rs) requires the destination drawing. Test creating a directly mapped **á** from an existing **a**, an acute and a placement, with no copied paths or generator rerun.

- Change the base, then the mark. Preview which letters change each time. Include an independently drawn letter, a local placement adjustment and a stacked accent. Protect unrelated outlines, advances, tabular digits and manual pairs. A conflicting hand edit must stop a stale proposal.
- Reopen the kit with a fresh agent. Repeat a change using only saved sources. Verify both NFC and NFD text, mark placement and actual font selection in a browser and an independent shaper.
- Try TrueType components where compatible. Inspect the exported glyphs and compare size, ink and shaping against flattened output. Check shared Unicode drawings with different kerning or substitutions before sharing glyph IDs. Preserve the artist’s ability to separate them.

The [recipient trial](../outlines/selvedge/#follow-the-eye-of-e-through-a-handoff)
found an actual duplicate inside ё. A local SVG reference let one edit
reach 14 letters with the same five font binaries as the manual revision.
The repair required a script and an existing sheet. Creating a composition
from loose pages, moving a mark and preserving its placement across a
second edit remain open.

### Portable accented letters

A field run reported a fallback in Playwright WebKit on macOS while
Chromium rendered the intended letter. Actual Safari and iPhone results
remain open. Reproduce with synthetic glyphs. Keep three observations
separate in the proof and machine report.

- Does the exported font map each original code point to a real glyph?
  Check NFC separately. Show missing codes even when a [verified spelling](../crates/glyphry/src/outline/composition.rs)
  lets [sample review](../crates/glyphry/src/outline/sheet/samples.rs) succeed.
- Does the shaper place the expected ink and advances for each spelling?
  Preserve verified aliases. Flag a portability risk when an NFC letter
  depends on decomposition. A missing mapping alone cannot prove fallback.
- Which font drew the text? Use identical bytes and CSS in Chromium and
  macOS WebKit. Compare a directly mapped control, a shaping-only case
  and a known fallback. Verify the selected face or compare rendered ink
  with unambiguous controls. A loaded font or matching line width is
  insufficient. Record the renderer, OS and any untested device.

**Small regression case.** Start with e, ê, combining circumflex, tilde
and dot below. Check ễ and ệ as single characters, decomposed sequences
and partially composed input. Try with and without a kerning lookup.
Feed the [inventory draft](../crates/glyphry/src/outline/attachment/inventory.rs)
back into [attachment review](../crates/glyphry/src/outline/attachment.rs).
An isolated e plus circumflex can become ê while the full stack still
needs a position on e. Exercise the actual cluster. A suppressed
suggestion cannot count as a repair. Report all unresolved combinations,
including geometry failures, and keep valid suggestions available.

The [CLI control](../crates/glyphry-cli/tests/sketch.rs) now identifies ê
and dot below even when HarfBuzz composes the later circumflex across the
dot. With kerning enabled, the default roof for e is blocked because e
plus circumflex maps to ê in isolation. A tilde on a tall t would reach
838 units on an 825-unit line and is also blocked. The other suggestions
pass proposal checks and apply. Two spellings of the dot-below name still
need review after approval because the typed and decomposed forms produce
different glyph sequences.

In an isolated [serializer](../crates/glyphry/src/outline/serialize.py)
probe with synthetic rectangles, FontTools 4.61.1 and HarfBuzz 10.2.0,
mapping ệ alone left its decomposed spelling as ê plus a misplaced dot.
Adding the intermediate ẹ made both spellings select the same final
glyph. A separate `ccmp` rule for ê plus dot below also repaired the
tested spellings, but disabling that feature exposed the gap again.

These probes bypassed Rust proposal checks. Retain a missing-intermediate
control and verify the full edit through the CLI. A new direct glyph can
make an existing attachment unreachable. Removing the last attachment
can [change the mark’s advance](../crates/glyphry/src/outline/serialize.py).
Review drawings, positions and substitutions together. Verify earlier
mark advances and unrelated labels after apply, reopen and a base edit.

**Keep a word from before the repair.** In a second synthetic control
each base advanced 480 units and the pair eê had a −5 adjustment. The
word `eễe` shaped through ê and a tilde at 1,435 units. Adding a directly
mapped ễ moved the word to 1,440, even though all three spellings agreed
with each other. An explicit −5 adjustment on eễ restored the original
width and base origins. Compare before and after in context and let the
artist decide which pairs to carry over. Preserve hand-set exceptions.

#### Reopen a portable name on Linux

Run `python3 -B qa/portable_accents.py NEW_DIRECTORY` with Glyphry,
FontTools, Pillow, uharfbuzz and Playwright Chromium. The [replay](portable_accents.py)
approves the usable seats, then derives directly mapped ễ and ệ from
shared SVG parts. With only those two new mappings, the dot-below word
still shapes differently in NFC and NFD. Adding ẹ makes all three tested
spellings agree, including ê plus dot below. The deliberate eê adjustment
stays at −5, and a second −5 for eễ restores the original word advance
and base origins. The two marks retain their advances and seats on x.

FontTools verifies the direct mappings and HarfBuzz 14.2.1 checks the
glyphs and positions in each word. Chromium 151 on Linux reported only
Accent Relay for each of the six spellings at 24 and 64 px. The `@`
control used the system fallback. Chromium also used Accent Relay for
all six spellings in the shaping-only build, where ễ and ệ have no
direct mapping. In the directly mapped build, each set of three spellings
rendered identically within the same export. Reopening from HTML
reproduced the exact TTF. A base edit reached five mappings, and all six
spellings still matched within the revised export. The x and zero
drawings, mark outlines and HarfBuzz positions stayed identical. Chromium
changed some pixels in the control lines between exports.

Glyphry CI runs the Chromium comparison. Use `--webkit` to repeat the
ink comparisons on an installed Playwright WebKit. WebKit 26.5 on Linux
drew the isolated precomposed ễ and ệ with exactly the system fallback ink
when their direct mappings were missing.
The decomposed and partially composed controls used different ink. With
direct mappings, neither precomposed form matched the fallback, and all
three spellings per word matched in context at 24 and 64 px before and
after reopening. The `@` control retained the same glyph shape at a
different baseline. The comparison checks its ink independently of that
position. The reported macOS fallback, Safari and iPhone remain unverified.

## 3. Read the usable letters now

Break one group on a revision. The [incomplete sketch](../crates/glyphry/src/outline/sketch.rs) already builds a temporary font in memory. Let the artist explicitly try valid words in a local browser. Verify that the browser uses the trial font. Show every omitted character, affected sample and unavailable layout feature. A previous drawing or system fallback must never make a missing character look successful.

Keep the incomplete status, issue no applicable patch and leave the accepted files untouched. Fix the group, rebuild, then compare the complete preview with the accepted TTF. Exercise private WOFF2 output separately for a complete draft. Reopen it and check layout and notices. Keep [owner approval for distribution](../WEB.md#owner-approved-original-outlines) intact.

Run `python3 -B qa/browser_draft.py NEW_DIRECTORY` with Playwright Chromium.
With a broken B, `--try-font` embeds only the disposable sketch font and
shows the missing B, the independent zero absent from the partial sheet,
the affected sample numbers and an unavailable pair adjustment. Chromium
used the embedded face at 24 and 64 px. The old B never entered a browser
text run. The project bytes stayed identical and no patch was written.
After fixing the sheet, the embedded font digest matched the applied TTF.

The 512-group capacity proof showed all 512 drawings on 43 overview
pages at a 390 px viewport, including the group with 65 mappings. The
overview shows up to 12 drawings at 250 px per page. The drawing detail
still opens a single group with all its mappings and metrics. The test
used synthetic rectangles. The dense draft also browsed 499 groups in
42 pages, and Chromium drew the seven test labels in the embedded face
at 24 and 64 px.

A private FontTools round trip compressed the complete Accent Relay
control from 2,232 TTF bytes to 952 WOFF2 bytes. The decoded character
map, outlines, advances and HarfBuzz positions matched. Chromium 151
used the WOFF2 face for all six accented spellings and the figure
control. The local conversion kept the draft notice with the font.

## Inspect the exported contours

A creator spotted a step and a bend after a clean strict sketch. Their
own scan found many more candidates. Establish which ones matter on
fresh artwork. A count of short edges or turns cannot tell us how many
letters need redrawing.

**Locate the first bad join.** Start with three independent drawings.
Offset a bar by six units where it meets a bowl. End a single looping
stroke against its own side to leave a notch in a 9. Split a smooth
curve into short quadratics whose tangents disagree only after rounding.
Compare the source, expanded stroke, union, fitted curves and reopened
TTF where applicable. A source offset calls for a different fix from a
bend introduced by the exporter.

**Rounding control.** In font units, draw two quadratics from (100, 260)
to (300, 260) with controls (197, 300) and (204, 301). They meet smoothly
at (200, 300 + 3/7). Rounding that join to (200, 300) leaves tangent
directions (3, 0) and (4, 1), a 14.04° turn. We passed the rounded
points to the [writer](../crates/glyphry/src/outline/serialize.py) and
measured the same turn after reopening the TTF with FontTools 4.61.1.
With consecutive off-curve controls (196, 300) and (204, 301), the
implied midpoint (200, 300.5) stayed smooth. This isolated test
bypassed stroke expansion and Rust validation.
Exercise [the full path](../crates/glyphry/src/outline/geometry.rs)
through the CLI, including a join across the contour closure.

**Make the problem visible.** Try the same outline on a sheet and a
separate page. Check actual curve tangents on the final outline. For
each of the three cases, verify the report names the right drawing and
locates the fault with a length or angle and a magnified view in
[sketch review](../outlines/#review-the-silhouette). Test a short serif,
a deliberate corner in ß and a smooth curve as controls. Measure false
alarms on a second design before choosing thresholds. Verify an accepted
exception survives an unrelated edit and reopens when the join changes.

**Read the whole face before apply.** Can the artist scan every drawing
at 250 px or larger, including those with no findings, then see words at
24 and 64 px? Compare a paged overview with stepping through the existing
[sheet inspector](../crates/glyphry/src/outline/sheet/page.html) on a
large draft. Account for shared mappings and hand edits. Verify the proof
uses the same font bytes as the accepted build. Include a technically
clean accent whose silhouette still needs an artist’s judgment.

**Try a repair only where the conversion caused the fault.** Compare
fitting a smooth span before rounding with choosing nearby grid points
that preserve its tangent. Measure outline deviation, point count, font
size and rebuild time on identical inputs. Preserve intended corners,
counters and topology. Keep the original strokes editable and show any
change to accepted ink for review. A quieter scan alone proves little.

### Three joins through the CLI

The [synthetic sheet](join-controls.svg) puts a 6-unit bar projection on
D and leaves the end of a single 9 stroke just short of its own stem.
The first can be measured from the two painted parts. After stroke
expansion the 9 has a roughly 5-unit opening into its counter. Strict
sketch shows a 6-unit projection and a 4.87-unit gap in the candidate.

R and Я develop the 14.04° turn when their smooth quadratic joins are
rounded. One join is at the contour closure. The same turn occurs on a
loose page and in the TrueType file reopened with FontTools. The new
`rounded_turn` check compares adjacent quadratics at the same point and
controls before and after rounding. It reports the coordinates and both
angles in the private proof. The deliberate turn in ß, the implied
midpoint in S and the short serifs on I stay clear. Fresh Crema and
Lintel sketches had no rounding findings. The [CLI test](../crates/glyphry-cli/tests/sketch.rs)
exercises a blocked proposal and a review decision retained through an
unrelated edit.

In a trial using the same sheet, two source edits restored a 0° tangent.
An explicit join at (200, 300) with controls at (196, 300) and (204, 300)
kept seven points in R and the total font at 1,724 bytes. Retaining the
implied midpoint at (200, 300.5) kept six points and saved four bytes.
Against the original unrounded quadratics, maximum sampled point travel
at matching curve parameters was 0.429 units for the rounded control,
0.636 for the explicit repair and 0.500 for the implied repair. Proposal
and preview took 0.24–0.35 s in these single runs. A designer can compare
either repair before changing the source. Curve fitting and rounding of
other command types still need independent controls.

## Change an accepted draft

Try an intentional advance change on a shared Latin and Cyrillic group.
Keep widths protected by default. The author should see old and new
advances, affected names, line breaks and protected figures before
accepting a scoped change. Reject a stale proposal or an unrequested
width change without touching the accepted files.

Reopen a [class recipe](../outlines/#set-related-pairs-together), change
one rule and remove one member. Distinguish rule-owned values, deliberate
exceptions, kept pairs and explicit removals. A manual value can equal
the old rule. Matching numbers alone cannot establish ownership. For
older kits without rule history, offer an explicit review before adopting
existing pairs. Test conflicting and convergent edits, rejection with
no partial changes, then pack, reopen and revise the rule again.

Run `python3 -B qa/revise_draft.py NEW_DIRECTORY` to replay the shared
Latin A and Cyrillic А advance from 480 to 520 units. The ordinary redraw
rejects the wider page. The scoped advance proposal shows both widths in
the browser proof, preserves the contours, and refuses a tabular zero,
a changed drawing, an altered width in the patch and a stale copy. In
Chromium at 50 px, both two-word labels wrap from one line to two at
108 px. The protected zero line still fits and all pair values survive
this edit and the handoff.

The version 1 recipe gives VC, VO and VQ −30 each. VO is an explicit
exception at the same value as the class. After reopening, a changed
class rule stops first at VC and then at VO until the recipient states
their intent. An explicit VC of −24, a kept VO and a removal of VQ replay
exactly. The next recipient adds Q again with the new value of −24 and
the already agreed VC yields no new change. The kit preserves the
compiled pairs. The separately saved recipe still carries the reason
VO belongs to the hand edit. The version 2 trial below carries that
decision in the kit.

### Two edits from the kit alone

> Soften the shared corner and loosen the spacing before round letters.
> Keep my wider A in both alphabets, my special zero and the pairs I
> adjusted by hand. Show me which labels still fit.

**Why combine these edits?** At [`45149247`](https://github.com/uburuntu/beck-type/commit/4514924711105079a1f89035877d5a1323b6470a619dd12451ccd96cef694ebc), an [advance change](../crates/glyphry/src/outline/edit.rs)
updates the individual page. A later [sheet edit](../crates/glyphry/src/outline/sheet.rs)
touching that page appears to require reconciliation. With a broken
drawing, the [incomplete sketch](../crates/glyphry/src/outline/sketch.rs)
reads successful panels from the sheet. The [browser proof](../crates/glyphry/src/outline/sketch/desk.rs)
may label an obsolete width or zero as kept. Test both paths through the CLI.

An isolated check with the [writer](../crates/glyphry/src/outline/serialize.py)
and HarfBuzz 14.5 at 50 px put both `AV AV` and `АВ АВ` at 105.81 px
before the width edit and 109.81 px after it. The `00 00` control stayed
at 107 px. An obsolete width would make the first two labels appear to
fit the 108 px box in the [width replay](revise_draft.py).

**Give each recipient only the latest kit and the request.** Keep the
original generator, conversation, separate recipe and expected results
out of reach. Use synthetic artwork. Record any information the recipient
had to guess or reconstruct.

1. Start with a sheet where A and А share a drawing and another drawing
   uses the same corner. Widen the group from 480 to 520 and hand-edit a
   zero that began on the sheet. Set VC and VO to −30 in the same class,
   propose a class change, then pin VO at −30. The earlier proposal must
   respect the new decision or stop safely even if the TTF stays identical.
   Pack the accepted project.
2. Ask the first recipient for the edit above, with a class value of −24.
   One corner edit should reach both drawings. Make the width and affected
   labels easy to find. Break an unrelated Latin B in the draft. Check the
   embedded trial font and the visible proof. Show the accepted width and
   zero or explicitly mark them unavailable. Never substitute the old B.
   Leave accepted files intact and offer no applicable patch while B is broken.
3. Repair B. Compare the complete preview, applied TTF and reopened export
   byte for byte. Give a second recipient the new kit. Ask for another
   corner adjustment and a class value of −18. Keep both pairs in the
   class throughout. Without naming the exception in either brief, verify
   VC follows −30 → −24 → −18 and VO stays at −30. Check the shared
   corner again, both 520-unit advances and the custom zero after reopening.
4. At each handoff, verify actual font selection and line breaks in the
   target layout. Include an unfamiliar accented name in typed and
   decomposed forms. Report what changed, what survived and any manual
   reconciliation. Distinguish a scripted replay from an independent
   recipient trial.

On the original build, the broken-sheet proof showed both A shapes at
480 units and silently drew the original sheet zero. With B fixed, the
shared corner conflicted with the width edit. A fresh recipient with
only the kit worked around the conflict by temporarily restoring the
old width in a disposable project, accepting the shared edit there,
and widening the two A mappings again. The four concrete kerning values
left one choice to guess. The recipient moved both VC and VO to −24.
They also had to invent sample labels and a target measure.

The [combined replay](combined_handoff.py) runs in Glyphry CI. It carries
the accepted 520-unit advance into a changed corner when the local page
changed only its advance. An unchanged panel uses its accepted local drawing. The
incomplete proof leaves out B and lists a conflicting local panel if it
cannot safely combine both edits. A second control changes the sheet's
zero against the accepted custom zero. It leaves both B and 0 out of
the repertoire and the embedded font. At 50 px in Chromium, the two A labels
wrap in the 108 px box and the zero label fits. The trial uses the
embedded font. Repairing B and reopening the approved kit preserves
the zero and reaches A, А and M in a single shared edit.

The replay now starts with a tracked recipe. Changing VO from rule-owned
to hand-set at −30 leaves the TTF identical and stops the earlier class
proposal on a source conflict. Two pack and reopen cycles then carry the
same class and exception. VC goes from −30 to −24 to −18. VO stays at
−30. Older kits require an explicit choice before a rule can adopt an
equal existing value. The script exercises these mechanics separately
from a recipient's visual judgment.

Two fresh recipients worked from consecutive kits and the same five
labels and target measure in the brief. Each found the saved recipe via
the restored README and used one sheet proposal with `--kern`. The
first curved the two shoulders of the shared tip, leaving an 18-unit
flat at the top. The second extended the shoulder curves and left a
12-unit flat. An enlarged overlay showed the two small changes on A, А
and M. The second recipient initially expected only M to change. The
revision check caught that mistake and their final check named all
three drawings. All three accepted exports passed strict sketch review.

Both returned kits rebuilt their preview TTF byte for byte. The two A
advances remained 520, the zero SVG was identical from the original
through both handoffs, and the class changed VC alone. Both recipients
used Chromium to verify the embedded face. At 50 px in a 108 px box,
`AV AV` and `АВ АВ` exceeded the measure by about 1.8 px. The zero label
measured 107 px and the two accented spellings 74 px. The recipients
used Audition for the measurements and added visible results to their
HTML handoffs. These were independent agent trials on synthetic art.
The final kit gave the same fit decisions in Firefox 153 and WebKit 26.5
on Linux at desktop and phone widths. For each label, the embedded raster
matched the reopened face and differed from a forced system font.
Native legibility and the reported macOS WebKit fallback remain open.

### Review the same proposal two ways

An artist should be able to inspect a proposal without changing what the
next designer inherits. Compare applying it directly with opening it in
[`glyphry spacing`](../crates/glyphry-cli/src/guide.md#adjust-pairs) and
downloading it untouched. Start both paths from the same accepted kit.
Use the [combined handoff](combined_handoff.py) as a control.

At `8e8c6dcb` the [page builder](../crates/glyphry/src/outline/spacing/page.rs)
keeps pending numeric changes and removes the spacing item. With synthetic
input, the [editor JavaScript](../crates/glyphry/src/outline/spacing/ui.js)
returned the VC change without its recipe and counted a same-value pin
alone as zero changes. [Applying a plain edit](../crates/glyphry/src/outline/spacing.rs)
to a tracked pair can turn it into a hand-set exception. Reproduce through
the real browser and CLI before choosing a fix.

- **Check the next edit.** Review the −24 proposal. Compare the accepted
  recipe as well as the TTF. Repack, reopen and change the class to −18.
  VC must still follow it and VO must stay at −30. Repeat with just the
  same-value pin, then with an intentional manual change during review.
- **Check what the artist sees.** Review the pending 480 → 520 advance.
  The isolated editor reported 2,116 units for `AV AV` instead of 2,196
  and no movement for guarded `A0`. The zero moves 40 units. Compare the
  actual preview and downloaded edit with the 108 px fit controls above.
  If a review cannot represent a decision, say so before approval and
  preserve the original proposal.
- **Protect editable source.** After widening A, make a small independent
  SVG edit that rounds to the same font coordinates. Change the shared
  tip on the sheet. Check whether [merging the page](../crates/glyphry/src/outline/sheet.rs)
  silently drops that local change. Preserve it or surface the conflict.
  Keep the genuine width-only case working.

The [accent replay](portable_accents.py) uses its own page. When checking
portability, open the actual sheet and packed HTML with the same mapped
and shaping-only names. Check what each tells the artist when a verified
spelling lacks a direct mapping. Compare rendered ink against the forced
fallback in WebKit.

## One skeleton with two pens

For [family work](../PLAN.md#current-sequence), start with one open curve
drawn at two pen widths. Both sheets can compile separately while their
expanded contours disagree. Try corresponding subdivisions from the
common path. Compare each endpoint to its independent build, then
inspect intermediate cuts for twists, contacts and lost counters.
Include a join that changes topology. A clear refusal with a useful
static alternative is preferable to a distorted axis. Preserve the
original strokes and report the supported subset before scaling up.

Use the same characters and two pen widths for every comparison. Count
which letters gain or lose compatibility after a change in fitting. Check
the new joins at both weights and in between. Equal point counts can
still pair the wrong features.

Run `python3 -B qa/two_pens.py NEW_DIRECTORY` to replay the 38- and
58-unit pens. Independent expansion produced 34 points in the light J
and 45 in the heavy. Fitting eight quadratic spans on each side at the
same centerline parameters produces 34 in both masters. The sampled
difference from the independent endpoints is 0.797 units in Regular
and 0.720 in Bold. FontTools recovers those fitted endpoints exactly
from the exported axis. In 13 sampled cuts the J grew in area and the
sampled contour edges had no proper crossings. I keeps its original
endpoints and also passes.

The same 9 from the join trial switches from one contour to two when the
cap reaches the stem. Keep both static versions. The open C passes
the structural check, then the variable export rejects its Bold
endpoint. The complete trial therefore offers I and J on the axis and
all four drawings as separate static fonts. The shared subdivision
method is a drawing experiment for this cubic, with broader stroke
compatibility and the curved C endpoint still open.

## Follow the next measured obstacle

- **Curves.** Isolate a tiny loop created by a union. Preserve deliberate dots, holes and short strokes as controls. Report any cleanup and its source. For a suspected folded stroke, compare local curvature with half the pen width in the same coordinate system. Test transformed strokes and an unrelated crossing before offering a numeric repair. Confirm that a small real stem projection still triggers review.
- **Edges.** Try exact edge contact after a cut, floating-point noise and real overshoot on all four sides. Compare board and final bounds. A tolerance must still catch clipping in the exported font.
- **Spacing and size.** Reopen [class rules](../outlines/#set-related-pairs-together) with exceptions and measure the cost of changing a rule. Compare heavy AV and AY against hand spacing and restrained fitting in unseen words. Compare apparent size beside a reference at equal CSS size without relying on CSS scaling. Check accents and line metrics after a rebuild. SVG `data-em` sets the input grid.
- **Iteration.** Group similar clearance findings by the actual drawings and retain every affected pair. Try mixed-script names without inventing cross-script adjustments. Identify unreadable inputs by argument. Exercise a failed refresh after a good one so a stale patch cannot be mistaken for the latest result.
- **First use.** Have a fresh agent follow the [short route](../outlines/#start-a-typeface-from-scratch) from outside the repository. Test the [private wheel](../DISTRIBUTION.md#private-wheel-trial) on Apple silicon when available. Record unavailable devices and native-reader judgments as open.
