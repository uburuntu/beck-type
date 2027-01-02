# Type design trials

Could someone recognize the design in a word the artist never drew? Would they choose it for the job? Can another agent improve it without undoing the artist’s work?

These are proposed comparisons for the [creator milestones](../PLAN.md#current-sequence). Keep the [external outline trial](OUTLINE-TRIAL.md) and the [Tide log pilot](FIELD-TRIAL.md) separate. Use synthetic or approved copy in shared proofs.

## Compare like with like

Pick a real use size and a consequential revision. Good contrasts include [bilingual packaging and an architecture journal](../INTENTS.md#an-original-face-in-two-editions), a children’s book spread, a [Meridian interface](../references/MERIDIAN.md) and a study guide on a small screen. Use a local reproduction when evaluating another project.

- **Test the design.** Choose a strong existing face for the same role. Hold back fresh text until the candidate is frozen. Show both in one color on plain paper or screen at matched apparent size, then in the target layout. Keep line length and copy comparable. Randomize the order and hide names. Record preferences, ties and specific trouble spots. Retire exposed samples into regression tests and choose fresh copy for the next blind round.
- **Test the toolkit.** Give fresh agents the same brief, model, time and attempt budget. Compare conventional tools with Glyphry. Record time to first useful proof, rejected directions, intervention, infrastructure scripts and time to revise. Separate code that creates the artwork from workarounds needed to deliver it.
- **Test continuity.** Give another agent the accepted project and the revision request without the original conversation. Compare the intended differences, protected controls and reopened export. Include a conflicting hand edit. Check that rejecting the proposal leaves the accepted work recoverable.

Keep build results, observed rendering, reviewer judgment and continued use separate. Record tool versions, font revisions, sizes, languages, misses and skipped checks. An unavailable reviewer leaves a question open. Keep developing with the evidence available.

## First useful proof

Give a fresh agent one sentence.

> Make a sleepy cat alphabet for English and Russian titles. I want the letters to look half asleep and the words to be easy to read.

Test lettering alone. The agent may write a generator or adapt an editable starter. Track time and runs to the first useful picture, time to a complete valid font, support scripts, corrections and faults first spotted by a person. The [first trial](OUTLINE-TRIAL.md) reported seven failed rounds on one design, four workflow helpers across the job and two owner observations. These measure different things. Repeat under comparable conditions before claiming an improvement.

For the quick pass, aim for one invocation per sheet revision and zero custom build, spacing, screenshot or specimen scripts. A useful result includes all of the following.

- A directly viewable image such as a PNG with the repertoire, real words at target sizes and clear markers for failed drawings. An incomplete proof can count toward time to first picture only.
- Matched lines with and without selected decorations. Keep the positions fixed. Ask someone to transcribe unseen words before revealing the intended text. Check S/8, Е/Ё and И/Й.
- Related forms side by side. Compare the bars of Ш, Щ and Ц independently of descenders or feet. Try one deliberate offset and one accidental offset. Both merit a look. Neither should block export by itself.
- A proposed spacing change for conspicuous holes in LT and ТА, alongside a deliberate join and fixed-width digits. Confirm refusal or rejection leaves the accepted project intact.

The [Cotyl trial](../outlines/cotyl/) separates time to first picture (54 s with a missing d), full export (6 min 50 s) and independently reopened kit (3 min 58 s from a different agent’s start). The second agent’s control and revised labels matched in a canvas proof. Actual packet DOM ranges moved by up to 3 px with hinting. Keep application CSS, wrapping, columns and fallback in the test.

The [cookbook trial](../outlines/sorrel/#compare-with-a-conventional-build) compares the same paragraph brief with FontTools directly. Both agents reached phone proofs in under eight minutes. Compare the actual results with [anonymous reading samples](../outlines/sorrel/#read-the-frozen-fonts).

## Optical spacing

For C46, use two original mixed-case designs with different proportions and stroke contrast. Include English and Russian capitals, lowercase, figures and practical punctuation. Reserve at least 100 unfamiliar words per language per face. Each project still chooses its own repertoire.

Start with straight and round letters such as `H O n o` and `Н О п о`. Compare their interior white space with the gaps around them. Set sidebearings before adjusting pairs. Inspect joins, changes of curvature, stroke thickness, overshoots and dark patches in lines of text. Check a dense Ж beside an open Г. Use the [spacing references](../references/README.md#when-the-brief-is-about-style) and [intentional joins](../outlines/toovo/) to challenge automatic advice.

Compare identical outlines with initial spacing, proposed spacing and a manually tuned control. A useful pilot signal is two of three independent designers preferring the proposal over the initial spacing on each face. Report how it fares against the manual control too. If it loses, isolate a repeatable cause before adding more rules. Reopen the preferred version, revise a shared detail and verify the protected exception and digit widths.

The [three rotated agent reviews](../outlines/sorrel/#three-rotated-reviews)
gave full optical spacing no word majorities on Sorrel and two on Cotyl.
Each face drew 39 ties in 72 decisions. The initial pilot signal was
not met. Test the artist’s decisions on unseen pairs separately from
the question of what another reader prefers.

## Reading sheets

```sh
glyphry audition initial.ttf optical.ttf manual.ttf distance.ttf --samples words.json --language ru --proof reading.html > report.json
glyphry tally report.json reading-review.json
```

Use newly generated sheets. The [old shuffle](https://github.com/uburuntu/beck-type/blob/bb75419548add2fcea7740f9d002b4d4f7b452ff24772efcc3a85232a14180f1/crates/glyphry/src/compare/audition.js#L14-L38)
gave a layout shared by three fonts first place in 18 of 24 orders when
a fourth font differed. In the edition trials 156 words had that split
and 116 had one pair of matches plus two distinct layouts. Of 400 words,
ten had no choice. That left 272 of 390 comparisons exposed to this bias.

The [reading sheet](../crates/glyphry/src/compare/audition.js) now
shuffles distinct layouts once per sample. The [browser test](../outlines/editions/browser.py)
enumerates every shuffle path for all five partitions of four fonts
and checks every row permutation occurs equally often. Revealing the key,
changing size and returning from ungrouped mode keep the same order.
The JSON preserves the separate font order in `order`, grouped rows in
`groupOrder`, the rows at vote time in `rows` and those shown when
the note was last edited in `noteRows`. Use the recorded rows for each
decision, including when someone later changed modes.

Use a private copy with trusted local fonts. The key uses input numbers
and digest prefixes. Keep it hidden while collecting transcriptions or
preferences. A single font is enough to test transcription. An equal
layout can represent several treatments. Keep that group together when
tallying votes. Check `revealed`, `afterReveal` and `notesAfterReveal`
in the exported review. Loading a new page reshuffles each word.
The file embeds the fonts and text. Confirm rights before sharing.

[Tally](../crates/glyphry/src/compare/tally.rs) checks response settings
against the saved report. At each size it preserves one count per chosen
layout, including a list of all its matching font numbers. It keeps ties,
single layouts, separate votes for otherwise matching versions and
choices made after seeing the key out of preference totals. Compare
single-font transcription notes with the original sample file using
`--samples words.json`. Only the counts and indices of missed names
appear in the results. Notes must contain the reading alone. Report
literal matches and canonically equivalent text separately. The files
cannot prove that a reader worked independently.

The [editions replay](../outlines/editions/) uses scripted choices to
verify the interface, then compares nominal widths, actual browser
font selection and line widths. Its words are now exposed. The trial
does not supply reader preferences. Use fresh matched text for those.

Compare families at similar apparent sizes. Use `--match-height x`
for lowercase or `--match-height H` for capitals. The first font sets
the size. Add `--measure 300` to mark a 300 px column without wrapping.
After recording choices, reveal the key and review the actual sizes,
overflow and largest whole CSS pixel setting per font across all lines.
This last estimate reserves a common left inset for overhanging ink.
Verify it in the target renderer with the actual margins and tracking.

### Image-only transcription

In the [cookbook comparison](../outlines/sorrel/#read-the-frozen-fonts),
reviewers transcribed 27 numbered samples without access to the fonts,
answers or project. The [generator](../outlines/sorrel/reader.py) used
Chromium. For a new brief, use the unhinted SDK rasterizer to collect
readings directly. Check the intended application separately.

```sh
echo '["Зоя","Зара","3,5","3,8"]' > names.json
glyphry audition a.ttf b.ttf --samples names.json --sizes 17 --proof one.png > one.json
glyphry audition a.ttf b.ttf --samples names.json --sizes 17 --rotate 1 --proof two.png > two.json
glyphry tally one.json reply.json --samples names.json
```

Give a different image to each reader. Use fresh synthetic copy and avoid
giving context that reveals the spelling. Ask readers to inspect the PNG at
original size, copy its printed ID and respond in cell order. For example
`{"sheet":"0123456789","readings":["Зоя","3ара","3,5",null]}` records a
possible substitution and one omission. Keep uncertainties separately.
Each response needs its own rotation’s report. Inspect `by_font` and
the misses by sample index. The report and tally omit the private text.
Keep the PNG, answer file and raw responses private.

Use one to six fonts and up to 96 distinct samples. For N fonts, supply
groups of N comparable strings. One row uses every font once. Each block
of N rows uses every font in every column once. Rotate from 0 through
N − 1 to test every spelling with every font. All rotations share the
same baseline and frame. The [tests](../crates/glyphry/src/compare/audition/image.rs)
compare actual pixels after swapping fonts, check column balance and
reject a mismatched response.

## Unfamiliar names

For C45, carry one accepted design into new language contexts. Include Latin, Cyrillic and Greek samples, plus Vietnamese diacritics. Across at least 1,000 held-out names and strings, compare two target rendering environments. Check the actual selected fonts, glyph placement and line clipping. Require no unexplained fallback or missing required text. Include negative controls outside the declared coverage.

- In [Port Picnic](../arcade/port/), compare `Зоя`, `Эоя` and `3оя`. Use [revised Pip Orchard](../arcade/pip/revised.ttf) as a control. At revision `5121ef34`, Port rendered all three identically at 16, 32 and 64 px with Russian shaping in HarfBuzz and rasterization in FreeType. Pip distinguished them. Check the licensed base before attributing a difference to an edit. Legitimate shared shapes also exist, such as Latin A and Cyrillic А. Flag ambiguity for the intended use and leave the choice to the designer.
- Retest [VIỆT and MỘC](../arcade/fair/) in composed and decomposed forms. Also require a sequence that forces real mark attachment, using a test font without the precomposed shortcut. Inspect `mark` and `mkmk` positioning with features on and off. Preserve the raw spelling.
- Extend spacing from each relevant side independently. Use [Karpaty](../arcade/karpaty/verify_font.py) to check that 158 existing mappings and 304 pairs survive. Have native readers review actual words and nearby lines for each language claimed. Record any outstanding language reviews.

### Compare orthography lists

Run this optional check with the installed CLI on PATH and an individual
TTF. The [script](orthographies.py) uses the published
[Shaperglot](https://github.com/googlefonts/shaperglot) 1.2.2 and
[Hyperglot](https://github.com/rosettatype/hyperglot) 0.8.2 profiles.
The first run needs the Python packages. Fonts and reports stay local.

```sh
uv run --script qa/orthographies.py type/Crema.ttf checks en_Latn ru_Cyrl el_Grek vi_Latn
```

Choose one or more of those four keys and a new output directory. Keep
the HTML private. Each proof contains the font. Check summary.json for
the package versions, font digest, Shaperglot check results including skips,
and missing direct marks. Separately, Glyphry inspects each profile's base
and auxiliary strings and their canonical spellings. Keep the denominators
separate. Shaping a list can succeed without all the required direct
mappings or satisfactory mark positions.

| Export | Vietnamese base strings drawn, both profiles | Russian stress sequences drawn, Hyperglot | Greek bases drawn, Shaperglot / Hyperglot |
|---|---:|---:|---:|
| [Sorrel](../outlines/sorrel/#keep-quantities-together) | 84/186 | 0/18 | 0/36 · 0/69 |
| Conventional cookbook control | 84/186 | 0/18 | 0/36 · 0/69 |
| [Crema with breathings](../outlines/editions/languages/#read-a-second-thousand-labels) | 128/186 | 18/18 | 36/36 · 67/69 |

None of these font and language combinations passed all required Shaperglot checks.
For Greek, its required marks included an unmapped diaeresis. Hyperglot's
larger base list exposed absent Ϊ and Ϋ. The [additional placement
study](../outlines/editions/languages/#catch-a-misplaced-acute) removed
geometric concerns on two of Shaperglot's Greek base letters and fifteen
auxiliary ones without changing any of the coverage counts. Ten of the
128 drawn Vietnamese entries in Crema still prompted a mark review.
Use real words and keep native review separate.

### Check a tight line crop

Use [linebox.py](linebox.py) with a local Glyphry CLI, a TTF and the same
private samples as `inspect`. Include sizes just above and below the
intended size. A font can fit at 17 and still lose ink at 16 and 18.

```sh
uv run --script qa/linebox.py Sorrel.ttf labels.json vi 16 17 18 24 32 --proof fit.png > fit.json
```

For a variable file, repeat `--axis TAG=VALUE` as needed. For example,
`--axis wght=625` selects an intermediate weight. Check `coordinates`
in the result. The script applies all resolved axes in fvar order.
Each size reports the extra `padding` above and below in pixels to
retain every measured spelling of complete labels. The outer padding
takes the maximum per edge over the requested sizes. See the
[Selvedge trial](../outlines/selvedge/#check-the-same-labels-across-the-weight-axis).

FreeType through Pillow and Raqm draws each sample with an integer
baseline. Round the ascent and depth from the inspected font up to
whole pixels separately. For each complete label compare that cell with
the ink in the input, NFC and NFD. The report ranks the worst spelling
per label by rows beyond the cell, maximum coverage from 1 to 255 and
then pixel count. The optional image enlarges the actual pixels near the
strongest loss. Only the image contains rendered copy. Check the lists
of incomplete samples and empty renderings separately.

A tight bitmap crop simulates a constrained use such as a label atlas.
A browser line with room above it might keep the same ink. Recheck
the final app and leave room around the baseline when possible. Keep
these measurements specific to the renderer, version, size and text.

### Lookalikes at reading size

Use the [Shoal comparison](../outlines/shoal/#see-the-strokes-that-differ) after freezing a drawing. Select short pairs from the actual brief. Keep the spelling, language and intended sizes. Put these pairs in a JSON array and compare both individual characters and unfamiliar words.

```sh
glyphry distinguish /tmp/shoal/recipient/Shoal.ttf --samples outlines/shoal/lookalikes.json --language ru --sizes 16,24,44 --proof study.html
```

Compare the shared pixels with the coloured differences. Click the size and origin table to try four horizontal starting positions. Turn alignment off to see what the reader gets at a fixed origin. Check the spelling and advance separately. Equal outlines may be entirely appropriate, for instance Latin p and Cyrillic р. Pair numbers in the JSON are one-based. Investigate skipped spellings and any blank readings before making a comparison. The optional HTML carries the copy and raster samples. Keep it private.

The [SDK tests](../crates/glyphry/src/compare/distinguish.rs) use the Port and Pip case above to check exact equality and real differences. For a small change, have an independent rasterizer verify the direction of the change and ask a reader to transcribe new text. A high overlap score alone cannot tell whether the distinctive stroke is visible.

## One family

For C47, design two compatible outline masters. Export Regular, Medium, Semibold and Bold plus a continuous weight axis. Check correspondence of contours and components, spacing, anchors and the behavior of selected OpenType features such as `tnum` for tabular figures and `locl` for localized forms where relevant. Compare static and variable output at matching locations. Inspect 25%, 50% and 75% between the masters for uneven weight, closed counters and broken joins.

Reopen conventional editable sources in another tool, change a detail and rebuild. Review the result in a browser, a desktop app and a printed or PDF publication. A professional recommendation needs independent type design review. Record adoption only when someone chooses to keep the family through a later revision.

### Would they keep Stave?

Freeze the [moderate R and revised TO](../outlines/stave/#keep-the-opened-r-through-a-spacing-revision)
as a provisional candidate. The existing [blind proof](../outlines/stave/#rebuild-the-blind-publication-review)
asks which R works best. Ask whether the family earns its place first.

**A revision that breaks the poster.** In the [publication replay](../outlines/stave/publication.py),
replace NORTH TOWERS with NORTH MARKET HALL on both revised layouts.
Leave the times and sizes alone. In a local Inkscape 1.4 print trial the
poster went from 84.39 pt of space to a 9.13 pt overlap between the venue
and the first time. The last L touched the zero in 09:45. The A5 programme
still had 72.24 pt of space. These are Poppler word boxes from the static
cuts, with a visual check of the ink. The probe used Stave’s drawing code
and the FontTools writers directly, bypassing the Rust CLI.

Recheck from the returned kit. Each text block can stay inside the page
while two neighbours collide. Show that the original passes and the
longer name fails before repair. Keep the full copy, aligned times and
readable hierarchy. Check the exported pages, including text extraction
on the searchable delivery route. Leave the working programme alone
unless the brief calls for a change. Treat this as a test of the recipient’s
publication workflow. A layout repair can be enough.

**A choice the recipient can decline.** Give a fresh designer a different
brief with a real constraint, such as an exhibition catalogue with a
narrow contents column. Before seeing the results, pick a strong, appropriately
licensed face a designer might normally use for the job. Follow the
[matched comparison](#compare-like-with-like) with unseen copy. Allow equal
time to fit each design. Hide names and the R study until the recipient
has chosen a face, a tie or neither and explained why. Record the first
useful proof, compromises and time to revise.

Give the recipient new copy after their choice. Let them switch families.
Record which they kept, why and what they changed. A loss is useful evidence.
Use a fresh agent to test the workflow while human review is unavailable.
Keep trials private. A professional recommendation still requires a type
designer, and adoption requires a verifiable later edition of the recipient’s
own project.
