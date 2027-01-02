# Glyphry

**Your personal type foundry.** Turn a brief into a font you can use, trust and refine.

> Make a cheerful pixel font for my game. When someone names their character Алёна, keep the same style. Tomorrow I might want to redraw just the zero.

Glyphry gives you and your agent editable artwork, a reproducible font and proofs at the sizes you use. [Draw a display face in SVG](outlines/), [start on a pixel grid](arcade/) or [adapt a licensed font](arcade/port/). You can keep refining the drawings after your first export.

[Get started](#develop-glyphry) · [See a bilingual seed packet](outlines/leaflet/) · [Test a web font](meridian/) · [Reopen an illustrator’s work](outlines/#hand-off-an-outline)

**Drawing your own letters?** [Start a typeface from an empty folder](outlines/#start-a-typeface-from-scratch). Run `glyphry init lamps Lamps --outline --empty`, draw or generate an SVG sheet, then use `glyphry sketch` to see words and drawing errors together. Keep the editable artwork when you export the TTF.

Try a [sleepy alphabet](outlines/drowse/), [mixed-case reading trials](outlines/editions/) or [an editable variable family](outlines/stave/). See [what we’re working on](PLAN.md#current-sequence).

[Roadmap](PLAN.md) · [Creator scenarios](INTENTS.md) · [Architecture](ARCHITECTURE.md) · [Contributing](AGENTS.md) · [Field guide](references/README.md)

## Game showcase

Open a preview for the artwork and build instructions, or
[browse all 23 games](SHOWCASE.md).

<table>
<tr>
<td width="50%" valign="top">
<a href="arcade/miri/"><img src="arcade/miri/proof/miri-en.png" alt="Miri the hedgehog in a knitted cap rides a sled under snowflake lettering and a full moon"></a><br>
<a href="arcade/miri/"><strong>Miri! Moonlight Run</strong></a><br>
The same snowflake dots both lowercase <strong>i</strong>’s in Miri.
</td>
<td width="50%" valign="top">
<a href="arcade/beacon/"><img src="arcade/beacon/proof/satchel-2x.png" alt="An otter waits for the ferry by a sunset lighthouse. A pixel-art satchel holds nine colorful items."></a><br>
<a href="arcade/beacon/"><strong>Beacon Bay</strong></a><br>
Godot uses one icon font for all nine items in Otto’s satchel.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="arcade/splash/"><img src="arcade/splash/home-desktop.png" alt="A purple narwhal balances a yellow duck under bright bubble lettering in a coral reef"></a><br>
<a href="arcade/splash/"><strong>Splash!</strong></a><br>
Brush strokes become the round, glossy letters of the title.
</td>
<td width="50%" valign="top">
<a href="arcade/rink/"><img src="arcade/rink/proof/desktop-title.png" alt="A winged roller skate flies above a pink checkerboard at the sunset roller rink"></a><br>
<a href="arcade/rink/"><strong>Roller Daze</strong></a><br>
A hand-drawn crossbar makes each <strong>7</strong> stand out in the jackpot.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="arcade/nectar/"><img src="arcade/nectar/flight.jpg" alt="A striped bee trails a golden line between poppies and daisies, seven of thirteen flowers visited"></a><br>
<a href="arcade/nectar/"><strong>Nectar</strong></a><br>
Look for the open <strong>4</strong> in the flower puzzles inspired by a seed packet.
</td>
<td width="50%" valign="top">
<a href="arcade/karpaty/"><img src="arcade/karpaty/proof/desk.png" alt="A cat in a red engine aims a letter at Квітка’s mailbox above a flower-lined mountain railway"></a><br>
<a href="arcade/karpaty/"><strong>Letters to the Mountains</strong></a><br>
Six new drawings and three shared ones bring Ukrainian names to the railway.
</td>
</tr>
</table>

### Make your own

[Pass your artwork to the next illustrator](outlines/#hand-off-an-outline)
with `glyphry pack DIR Handoff.html`. This offline type tester carries
the accepted outline project, including spacing, hand edits and notice.
Run `glyphry unpack Handoff.html NewProject` to reopen it.

[Redraw a tile](arcade/#paint-instead-of-editing-rows) · [Share accents](arcade/#share-accents-across-letters) · [Fix stress marks on Forest Express](arcade/stress/) · [Deliver a web font](WEB.md) · [Fit a map in 35 KB](meridian/lantern/)

[Build a family](arcade/FAMILIES.md) with separate cuts and a shared character set.
[Redraw the pit sign](arcade/FAMILIES.md#update-related-styles) or try
[one edit across four styles on the Kite Cup poster](arcade/pennant/).
Keep games using the original draft faces private until the owners
confirm attribution and distribution terms. Port Picnic is an OFL derivative.

## From a sheet to a family

Start with [Drowse](outlines/drowse/). A single `glyphry sketch` makes a
PNG of real words even when some panels fail. Inspect raised Cyrillic
bars and compare the lettering without its decorations. Use `detail`
to find disappearing eyelids and `sweep` to compare six stroke widths.
Keep one proposed change or leave the accepted design untouched.

| When you need to | Try |
|---|---|
| Set sidebearings and fit unfamiliar words | [Crema and Lintel](outlines/editions/) with `bearings` and `optical` |
| Test lookalikes, coverage and real mark placement | [Name cards in four languages](outlines/editions/languages/) with `audition` and `attach` |
| Move a design into a UFO editor or print a four-weight poster | [Stave](outlines/stave/) with `weights` |
| Review web use for your own original outlines | [Owner review](WEB.md#owner-approved-original-outlines) with `web-review` and `web-check` |

## From illustration to type

[![A sailboat and lighthouse under TIDE / ПРИЛИВ, with a tiny wave in every zero](outlines/foamline/postcard.png)](outlines/#foamline)
[![A purple Saturn trading card with a split O in ORBIT / ОРБИТА and a diamond in each zero](outlines/orbit/shop.png)](outlines/#orbit-ticket)

Look inside the zeros. [Foamline](outlines/#foamline) curls a wave
into the date. [Orbit Ticket](outlines/#orbit-ticket) repeats the
currency symbol in the price. Each started as 22 editable SVG drawings.
[Try a redraw](outlines/) or run `glyphry init flare Flare --outline`
to start a private display face. [Keep groups and strokes in the originals](outlines/orbit/editor/)
or [redraw three letters on a lemonade cart](outlines/fizz/).

[![The warm lights of Moon Café under a hand-lettered TOOVO sign at twilight](outlines/toovo/sign.png)](outlines/toovo/)

[Zoom in on the sparkle](outlines/toovo/). The two O forms are meant to
join. The T needs a little room. The [spacing editor](outlines/spacing/)
measures the ink as you move it.

### One letter, two scripts

[<img src="outlines/naxos/after.svg" width="450" alt="A sailboat off Naxos, with a star inside the Greek omicron">](outlines/naxos/)

[Give Greek Ο its own drawing](outlines/naxos/). The artist picked up
a sparkle from the water and left the Latin O alone. [Adjust the fit](outlines/naxos/editor.png)
and save the drawing and both spacing changes in one proposal.

[![A Greek island map with sunny lettering, fishing boats and a windmill](outlines/naxos/islands/map.png)](outlines/naxos/islands/)

[Travel on to Paros, Ios and Milos](outlines/naxos/islands/). Eight
drawings add eleven letters. Tap an island for its postcard or try
the names at five sizes.

## Redraw a licensed letter

[![A slashed zero between Latin O and Cyrillic О at 16, 32 and 64 px in June Port](meridian/june/first.png)](meridian/june/)

[Open the zero in a vector editor](arcade/fathom/), try the cut in
your game and come back for a second change. [June Port](meridian/june/)
keeps the round bowl from JetBrains Mono. In [Fathom Flora](arcade/fathom/)
a tiny lantern marks the zero in a submarine's hull number.

## Interactive type specimen

[![A pixel octopus beside an English field guide with weight, size and OpenType controls](meridian/nori/desktop.png)](meridian/nori/)

[Meet the three residents of Nori Aquarium](meridian/nori/).
Switch from **Thin 100** to **Black 900**, then try the same heading
at two optical sizes. Tap the animals to say hello. The
[Russian phone view](meridian/nori/phone.png) uses the same 58,096-byte
Inter web font. Build the offline field guide with
`python3 meridian/nori/replay.py --standalone Nori-Aquarium.html`.

## Draw in Studio

[![A glowing coffee cup and black cat above the Sugar Lamp café menu in English and Russian](arcade/lamp/revised.png)](arcade/lamp/)

[See both editions of Sugar Lamp](arcade/lamp/). The artist lowered the
crossbar in **A** and **А** across four styles and drew a little heart
on the cup. All 20 labels stayed in place. Run
`glyphry studio arcade/lamp/fonts menu.html` to try the
[offline editor](arcade/lamp/studio.png) on the original lettering.
Save a private draft at any point, then reopen it with **Resume**.

[Try a wing edit on the Comb Club loading sign](arcade/FAMILIES.md#see-the-related-cuts-while-drawing).
Draw on the [bee in Regular](arcade/comb/studio.png) and compare its
[three styles at game size](arcade/comb/comb-club.png).

## Develop Glyphry

Install [rustup](https://rustup.rs/) and [uv](https://docs.astral.sh/uv/).
From the repository root on Linux or macOS run

```sh
uv sync --locked
. .venv/bin/activate
cargo install --locked --path crates/glyphry-cli
glyphry doctor
glyphry guide
glyphry show arcade/shout 'GO! ДА!'
glyphry proof arcade/pip/revised.ttf 'Алёна 105080' orchard.svg
```

Cargo uses the [pinned Rust toolchain](rust-toolchain.toml). The installed
binary includes its guide, studio and FontTools adapters. Keep the Python
environment active for builds and WOFF2. TTF inspection and SVG proofs
work with just the executable. [Check a multilingual label](LABELS.md)
with a clock, an accent or localized forms.

For lettering on an SVG sheet, start with `glyphry sketch --help`.
[See the words and any broken drawings together](outlines/#sketch-a-sheet).
Run `glyphry sheet --help` for an editable example.
Use `glyphry board --help` for the sheet layout and `glyphry spacing --help`
to fit words by eye. [The outline trial](qa/OUTLINE-TRIAL.md) shows why
a clean gap check can still leave an awkward word.

Try `glyphry init my-clock "My Clock"` for a private draft, then
`glyphry studio my-clock clock.html` for an offline brush. The
[Jetty Signal timer](arcade/jetty/) and [Shout prompts](arcade/shout/)
started from blank grids. For an existing design, follow the [arcade
walkthrough](arcade/) or [deliver a web kit](WEB.md).

The [Rust SDK](crates/glyphry/) owns font behavior. The [Python and
Node.js adapters](bindings/) use the same process interface. Run
`glyphry describe` for protocol, versions and command usage.

For local development use `cargo build --locked` and
`./target/debug/glyphry`. With Python 3.11+ and Node.js 24 run
`python3 tools/check.py` for the roadmap, formatting, Clippy, Rust tests,
API docs and both adapters. [CI](.github/workflows/glyphry.yml) also runs
`python3 arcade/replay.py` and `python3 meridian/replay.py`.
The [collection workflow](.github/workflows/quality.yml) independently
exercises the original Beck Type tools and releases.

## Beck Type

**Beck Type** is the showcase collection, including Beck Pairwise, Beck Signal and Beck Wayline. The visual workbench and agent skill below work today. Existing projects keep their names, files and `beck` commands.

[**Collection**](https://type.rmbk.me/) · [**Draw with Signal**](https://type.rmbk.me/signal/) · [**Try Wayline**](https://type.rmbk.me/wayline/) · [**Narrow**](https://type.rmbk.me/wayline-narrow/) · [**Fit Pairwise**](https://type.rmbk.me/pairwise/) · [**Feature mixer**](https://type.rmbk.me/pairwise/#mixer) · [Toolkit](toolkit/README.md) · [Roadmap](PLAN.md) · [Design](DESIGN.md)

## Give an agent one skill

```sh
curl -fsSL https://type.rmbk.me/skill.md
```

Give the returned [skill](SKILL.md) and a brief to your agent. For example, ask it to start from Saltmarsh Ledger, keep the slashed zero, give g a single storey, name the result Tide Book and deliver a verified ZIP. The skill includes a SHA-256 pin and uses one self-contained Node.js 18+ file. It can build and replay projects offline after the first download.

From a checkout with [uv](https://docs.astral.sh/uv/) you can also run the [headless editor](toolkit/workbench/#edit-from-the-command-line) directly.

```sh
./beck agent
node dist/beck.cjs list
node dist/beck.cjs build --from saltmarsh-ledger --variant g=1 --name "Tide Book" --out dist/tide
```

## Start with a working font

[**Open the workbench**](https://type.rmbk.me/workbench/) or [save the offline editor](https://type.rmbk.me/workbench/workbench.html). Choose a font below, test your own text, then open the saved drawings in the editor. The ZIP includes a desktop TTF, web WOFF2, editable project, interactive proof and license.

| Design | Try it | Customize | Download |
|---|---|---|---|
| Survey Pike | [Field notes and measurements](https://type.rmbk.me/survey-pike/) | [Edit six drawings](https://type.rmbk.me/workbench/?font=survey-pike) | [Font kit](https://type.rmbk.me/survey-pike/SurveyPike.zip) |
| Saltmarsh Ledger | [Codes and numeric columns](https://type.rmbk.me/saltmarsh-ledger/) | [Edit the slashed zero](https://type.rmbk.me/workbench/?font=saltmarsh-ledger) | [Font kit](https://type.rmbk.me/saltmarsh-ledger/SaltmarshLedger.zip) |

## [Take the 15-minute font challenge](https://type.rmbk.me/challenge/)

The night shift needs a zero that stands apart from O in a tide log. Draw one, compare it at 16 px and send a colleague an [editable link or kit](toolkit/workbench/#share-a-font). A week later, [tell us whether either of you chose it again](https://type.rmbk.me/challenge/#follow-up). Anyone can try this without an account. Submitting a public report requires GitHub.

## Maintain an existing font

[Install the standalone Beck CLI](toolkit/beck_cli/) to check an existing build or compile trusted Glyphs, UFO and Designspace sources in your own repository. Compare mapped outlines and advances, enforce HarfBuzz examples and review Cyrillic coverage. See the [same-source comparisons](qa/projects/) for Fira Code, JetBrains Mono and Roboto Mono. With a checkout and uv, start here.

```sh
./beck project describe
./beck project inspect vendor/plexmono/IBMPlexMono-Regular.ttf --language uk
```

## Draw a font in the browser

Use the [workbench](toolkit/workbench/) to reshape a letter, compare a whole line and export your own font. Build a portable copy once with [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
./beck workbench
```

Open `dist/workbench.html`. Pick a drawing for `g`, drag a point and try **Both** in the live proof. Click the name to rename your font. **Export font → Font kit** downloads a TTF, WOFF2, editable project, interactive proof and license. **Open** resumes a saved `.beck` project. The page works offline. This first editor supports 95 characters in IBM Plex Mono Regular.

For a working example, open [Survey Pike](examples/field-notes/survey-pike/SurveyPike.beck) in the editor. Install its TTF and try the [editable field card](examples/field-notes/survey-pike/field-card.svg). The [handoff notes](qa/ADOPTION.md#survey-pike-in-the-workbench) include a Linux check for the installed font and Inkscape.

## Make a font

Start with a word you want to see differently. The starter uses the licensed drawings in IBM Plex Mono Regular. Choose a single-storey `a` or `g`, a rounded `ß` or a slashed `0`. Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. In a fresh checkout, pick an unused lowercase project name.

```sh
uv sync --locked
./beck inspect --from plexmono
./beck new my-font --character a
```

Open `families/my-font/catalog.json`. Keep the mapping and give it your own examples. Use a short `proof` like `an`, a word with the letter in `positive`, a line **without** it in `control` and a passage containing it in `sample`. Use public examples. The [project guide](toolkit/templates/README.md.in) is generated in the same folder with commands for your family.

```sh
./beck check --family my-font
./beck build --family my-font
./beck proof --family my-font
./beck release --family my-font --out dist/share
```

Open `dist/my-font.html`. Switch between A and B on the same passage. **Changed** shows your example and **Unchanged** shows the control. Download either font. The build writes the selected TTF, WOFF2, profile and license to `dist/`. The ZIP includes `comparison.html` with both drawings and `specimen.html` with the selected font. The ZIP and checksum in `dist/share/` let someone else [rebuild the design](#package-a-reproducible-release). Use a development checkout for experiments. The project joins collection builds automatically. Without a POSIX shell, replace `./beck` with `uv run --locked python becktype.py`.

For two complete examples, [replay Fen Margins and Sedge](qa/ADOPTION.md#replay-both-designs). Both started from a short field note and one change to a lowercase letter.

For a live proof, run `./beck dev --family my-font` in the same checkout and open the local address it prints. Edit the specimen and save. The page reloads with the checked fonts. Change a drawing and the server rebuilds the font too. Errors appear over the last good proof. Stop with Ctrl+C. The [development guide](toolkit/DEVELOPMENT.md) explains which files the server follows and when to clear its cache.

## Package a reproducible release

Use a profile from the [reading fitting](https://type.rmbk.me/pairwise/#adaptive) or the example below. Run from the repository root after `uv sync --locked`. The last two commands accept the same ZIP.

```sh
mkdir -p dist
./beck release --profile examples/adaptive-reading.json --out dist/hand-off > dist/release.json
bundle=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["files"][0]["path"])' < dist/release.json)
./beck verify "$bundle"
./beck rebuild "$bundle" --out dist/rebuilt
```

`release` prints JSON with the exact paths and SHA-256 digests. For automation take `files[0].path` from that response. Each ZIP has a matching `.sha256` file. Use `--sha256 DIGEST` with `verify` or `rebuild` when you have a digest from a trusted channel. `verify` checks the package as data. `rebuild` uses your installed checkout, compiles from the saved choices and checks the entire ZIP for byte equality before writing anything.

To reproduce the release without a checkout, send the ZIP and checksum. Follow `README.md` inside the ZIP. The [instructions](toolkit/REBUILD.md.in) used in the [independent rebuild](qa/HANDOFF.md) extract only the pinned sources, compiler and profile for the build. Use Python 3.12 and uv. The first run needs PyPI or a populated uv cache. The offline `specimen.html` works without either. It previews the shipped fonts, shows the resolved settings and lets you try new text.

```sh
./beck release --family wayline --out dist/diagrams
./beck release --family wayline-narrow --out dist/narrow
./beck release --family signal --out dist/charts
```

All Pairwise profile versions and new `./beck new` projects use the same commands. Release files stay local. See the [toolkit contract](toolkit/README.md#release-inputs-and-integrity) for extending the format and the [reproduction check](qa/README.md#rebuild-the-release-collection) for all nine examples.

## Check a candidate source

```sh
./beck compatibility vendor/plexmono/IBMPlexMono-Regular.ttf 'vendor/inconsolata/Inconsolata[wdth,wght].ttf' --out dist/compatibility
```

Open `dist/compatibility/compatibility.html` to compare glyphs, metrics and the effects of existing substitutions. Select Inconsolata and inspect a Wayline arrow with discretionary ligatures turned on. Add `--require wayline.arrows` to require compatibility with the three arrows in the Pairwise mixer. For the full standalone grammar use [Wayline’s source check](families/wayline/README.md#construction). The [toolkit guide](toolkit/README.md) covers the CLI and Python API.

## Inspect a change

```sh
./beck build --family signal
./beck diff dist/BeckSignal-Regular.ttf dist/BeckSignal-Regular.ttf --feature ss08 --text '[1254376589]' --out dist/review
```

Open `dist/review/diff.html` to see the actual font at five sizes with the feature off and on. Read `dist/review/diff.json` for the changes in glyphs, outlines and spacing. [Try a published example](https://type.rmbk.me/signal/proofs/ss08.html). For a release check, compare the two versions with `--both-on --feature ss08 --fail-on-change`. The [toolkit guide](toolkit/README.md) describes what the checks measure.

## Signal

**Beck Signal** turns a ten-digit series into a sparkline. [Draw a trend](https://type.rmbk.me/signal/), then copy it. The clipboard contains the original bracketed numbers. Turn on `ss07` for progress bars, `ss08` for sparklines and `ss09` for status marks. [Signal’s guide](families/signal/README.md) includes the exact grammar and a comparison for every set.

## Wayline

**Beck Wayline 0.300** draws labeled nodes and 63 arrows in plain text. In the [live specimen](https://type.rmbk.me/wayline/), choose a direction, line style and length. Copy an arrow and paste it into the editor. Each character keeps its original cell.

Repeat a hyphen, period or equals sign two to eight times. Add a left head, a right head or both. Try `A<---B`, `A....>B` or `A<========>B`. An entire run of `< > - . = !` must spell one arrow, so `-->!` and `-->.` stay literal.

Install Regular and Bold from **Download family** and enable **Stylistic Set 6** in your app. On the web use `font-feature-settings: "ss06" 1`. For `[Plan]-->[Build]-->[Ship]` use `font-feature-settings: "ss06" 1, "ss10" 1` and `text-rendering: geometricPrecision`. Set 10 adds frames to bracketed labels of up to 12 ASCII letters, digits and internal spaces. Enable it only in diagram text. A style change or line break can interrupt a sequence. The [Wayline guide](families/wayline/README.md) covers the grammar, original drawings, setup, tests and benchmark.

[**Wayline Narrow**](https://type.rmbk.me/wayline-narrow/) fits the same grammar to Inconsolata. Six characters take the space of five in Wayline Standard. Enable `ss06` and keep `dlig` off to avoid the native discretionary ligatures. Read the [design and installation notes](families/wayline-narrow/README.md).

## Pairwise

**Beck Pairwise** is the toolkit’s mix-and-match showcase. [Fit four letterforms](https://type.rmbk.me/pairwise/) on Inter or Source Sans 3, or [fit ten on Inter](https://type.rmbk.me/pairwise/#extended). Read down the two charts or switch between **A only** and **B only** in the same spot. Only one letterform changes per round. Choose A, B or **No preference** to keep the starting shape. Go back to revisit any pair.

After the last choice, try a fresh paragraph and review the shapes you picked. Download the exact TrueType file you saw, save a reusable profile or [fine-tune the shapes manually](https://type.rmbk.me/pairwise/#manual).

In “modern” the r has a shorter shoulder so it leaves more room before the n. In “river” it keeps its usual outline. Both forms retain the original advance and kerning.

### Build a ten-form reading font

Choose **Inter · 10 pairs** before the first vote. [Series X](examples/extended.json) adds independent forms for 1, 3, 4, 6, 9 and G to the four choices for I, l, a and 0. The browser creates any of 1,024 fonts on demand from one Inter template. Your selections stay local. To reproduce a font outside the browser, use your saved profile in place of the example.

```sh
./beck plan --profile examples/extended.json
./beck build --profile examples/extended.json
```

A version 3 profile specifies Inter and ten named booleans. The build writes a matching TTF, a checked WOFF2, the profile and the Inter license. Versions 1 and 2 retain their original reading and diagram choices.

### Fit reading and coding separately

| Fitting | What changes | Rounds | Files |
|---|---|---|---|
| [Adaptive reading](https://type.rmbk.me/pairwise/#adaptive) | Inter optical size 14 or 24, normal or +0.025 em spacing and ten letterforms | 14–26 | [Series R](examples/adaptive-reading.json) · 4,096 combinations |
| [Adaptive coding](https://type.rmbk.me/pairwise/#coding) | Inconsolata weight 400 or 550, 500 or 560 unit cells, zero, quotes and symbols | 7–12 | [Series C](examples/adaptive-coding.json) · 32 combinations |

Each pair differs by one setting. Choose **No preference** to see a new example later. The fitting also checks up to two explicit choices with the sides reversed. Two conflicting votes bring up a third example. With no deciding vote you keep the setting you started with. The receipt distinguishes repeated agreement, a split, one vote and no preference. These describe your choices in this session, without estimating reading ability.

Keep separate version 4 profiles for reading and coding. Each file contains only the version, source ID and final switches. To repeat a fitting, load the JSON under **Manual settings** and choose **Blind fitting**. To regenerate the TTF and WOFF2 locally, substitute your saved file for either example.

```sh
./beck build --profile examples/adaptive-reading.json
./beck build --profile examples/adaptive-coding.json
```

### Transfer your choices

In [Manual settings](https://type.rmbk.me/pairwise/#manual), open **Transfer choices to another font**. Compare the two drawings and the exact OpenType switches, then choose **Use these settings**. **Save source adapter** exports a reusable description of the current source. **Save profile** records your personal choices.

```sh
./beck adapters --out dist/adapters
./beck migrate --profile examples/reader.json --to ss3
./beck migrate --profile examples/reader.json --to ss3 --out dist/migrated
./beck build --profile dist/migrated/profile.json
```

Preview first by omitting `--out`. Targets are `inter`, `ss3`, `inter10`, `reading` and `coding`. For a tailed lowercase l, Inter needs `cv05` on and Source Sans 3 needs `cv04` off. The preference stays true. A transfer can omit an unavailable setting only at its declared default. Otherwise it names each unsupported choice and leaves the profile untouched. The version 2 diagram mixer uses its own feature IDs. See [portable source adapters](toolkit/README.md#portable-source-adapters) to integrate another source.

### Combine Wayline and Signal

Open the [feature mixer](https://type.rmbk.me/pairwise/#mixer) and try unchecking **Sparklines**. The ten digits reappear without moving the temperature. Edit the source, switch weights and use **Show original** to compare. **Download font** always saves your mix. **Save profile** records only the base, style and feature IDs with a version number.

**Letterforms** keeps the choices from the reading test. **Diagrams** works on the equal-width cells of IBM Plex Mono. Switch between the two without losing your work. Each mode can load a saved profile and reopen the appropriate editor. Use **Blind comparison** to see the selected font beside its original on unfamiliar text. The reveal leaves the settings unchanged.

```sh
./beck mix wayline.arrows signal.sparks --weight 700
./beck build --profile examples/mixer.json
```

The first command produces **Beck Pairwise M1010 Bold** with arrows and sparklines. The second builds all four features in Regular. The options in bit order are `wayline.arrows`, `signal.bars`, `signal.sparks` and `signal.status`. The [version 2 profile](examples/mixer.json) records the IDs and style. The CLI writes a TTF, WOFF2, reusable profile and license. Choose a different order and the bytes stay identical.

The mixer keeps the original `-->`, `---->` and `<-->` arrows for version 2 profiles. For longer, left-facing, dashed and double arrows use [Wayline](#wayline).

In a program with contextual alternates enabled, type `A-->B [#######---] [1342769586] (+)`. Selected drawings appear automatically. The characters stay editable and each occupies one cell. With contextual alternates off, the original characters appear. Editors can split shaping at a style boundary. See the [composition guide](toolkit/README.md#compose-cell-features) for individual tags and source checks.

## Build the collection

From the repository root, build the registered families and specimens. The full site build uses Node.js 18+ to compile the two field fonts with the same runner provided to agents.

```sh
uv sync --locked
uv run --locked python becktype.py list
uv run --locked python becktype.py build --family signal
uv run --locked python becktype.py build --family wayline
uv run --locked python becktype.py build --family wayline-narrow
uv run --locked python becktype.py proof
uv run --locked python becktype.py site
```

Run `./beck site` without a family filter to generate the collection homepage at `dist/site/index.html`. Its family routes are [Pairwise](https://type.rmbk.me/pairwise/), [Signal](https://type.rmbk.me/signal/), [Wayline](https://type.rmbk.me/wayline/) and [Wayline Narrow](https://type.rmbk.me/wayline-narrow/). Links to `/#manual`, `/#adaptive`, `/#coding`, `/#extended` and `/#mixer` forward to the same view under `/pairwise/`.

Open `dist/signal.html`, `dist/wayline.html`, `dist/wayline-narrow.html` or `dist/pairwise.html` offline. The Signal and Wayline ZIPs include both TTF and WOFF2 weights, a license, setup notes and a manifest with digests. Edit [the style list](examples/wayline.json) in a separate profile to build a single weight.

In Pairwise, choose a base design before the first answer. In **Manual settings** you can compare with the base design using **Show original**, enter your own passage and restore a saved JSON profile. Start a new blind fitting from there to use those settings as the starting point.

Pairwise uses renamed trial subsets of **Inter** and **Source Sans 3**. The alternatives come from the base designers. The contextual r is a new drawing for each reading base. Coding uses **Inconsolata** and retains its native forms. This is a tool for exploring individual preferences. Reading benefits have not been measured.

## Reproduce a Pairwise profile

```sh
uv run --locked python becktype.py schema
uv run --locked python becktype.py inspect
uv run --locked python becktype.py plan --profile examples/reader.json
uv run --locked python becktype.py build --profile examples/reader.json --out dist
uv run --locked python becktype.py check
uv run --locked python -m unittest discover -s tests -v
```

| Command | Behavior |
|---|---|
| `agent` | Build `beck.cjs`, the standalone Node.js editor for inspecting, changing and exporting workbench projects |
| `workbench` | Write the standalone browser editor to `workbench.html` in the output directory |
| `new` | Create a working family from the pinned starter and register its local manifest |
| `dev` | Serve one family on loopback, reload its proof after edits and stream build status as JSON lines |
| `diff` | Compare two uncompressed TrueType files and emit a visual HTML proof and JSON findings |
| `list` | Discover registered families, routes, profile examples and commands |
| `schema` | Print the JSON Schema for the selected family, including all three profile versions for Pairwise |
| `mix` | Build a Pairwise Mono profile from one or more feature IDs and an optional weight of 400 or 700 |
| `compatibility` | Inspect one or more local TrueType sources, report conflicts by feature ID and optionally save a private offline report |
| `inspect` | Read source metadata, features and specimen examples |
| `plan` | Resolve the selected settings or styles without writing files |
| `build` | Validate pinned sources and output fonts, then report file paths and hashes |
| `check` | Check the family’s profile, shaping, layout and feature invariants. Series X checks both extremes and each switch in isolation |
| `proof` | Check and write a self-contained HTML demo for each selected family |
| `site` | Build a static `dist/site/` with specimens, curated comparisons, on-demand font files, licenses and `.nojekyll` |

Use `--family` with any ID from `list` to select one project. The collection commands `check`, `proof` and `site` default to all registered families and report results under `families`. The profile commands and `dev` default to Pairwise.

For Pairwise use `--profile` to substitute a settings file saved by the demo. For example, the version 1 reading profile resolves to `1101`. The digits mean barred I, tailed l, single-storey a and slashed zero, in that order. Each digit is 1 for yes and 0 for no. The profile deliberately excludes the reader's text. The short ID is meaningful only alongside the base and this version of the catalog.

Commands print JSON. Expected input and verification failures exit with status 1 and an error object. Bad command-line syntax uses argparse and exits with status 2. Run `plan` before `build` if inspecting changes. Builds replace matching generated filenames within the output directory. There is no publication step.

## Reuse the blind fitting

The [toolkit guide](toolkit/README.md#a-blind-fitting-for-another-family) covers the session API, chart data and browser adapter. The session can run without the Pairwise compiler, a browser or a server. Pairwise keeps 16 four-form profiles for each of two bases and 16 diagram mixes in each of two weights. It adds [one template](toolkit/README.md#compile-many-choices-from-one-template) for ten-form Inter and four per adaptive fitting. The hosted site loads files on demand. The offline HTML embeds all 64 ready-made fonts and nine templates.

## Test the specimen

Run the collection build above first. Use Node.js 18+ for session tests. The browser scripts use a Python environment with Playwright, Pillow and FontTools and Chromium at `/usr/bin/chromium`.

```sh
node --test tests/*.test.cjs
python3 tests/cover_browser.py
./beck workbench
uv run --locked --with playwright==1.62.0 python tests/workbench_browser.py
uv run --locked --with playwright==1.62.0 python tests/workbench_presets.py
uv run --locked --with playwright==1.62.0 python tests/field_browser.py
uv run --locked --with playwright==1.62.0 python tests/challenge_browser.py
uv run --locked python qa/workbench.py
uv run --locked --with playwright==1.62.0 python tests/design_kit_browser.py
uv run --locked --with playwright==1.62.0 python tests/webfont_browser.py
python3 tests/calibration_browser.py
python3 tests/extended_browser.py
python3 tests/adaptive_browser.py
python3 tests/transfer_browser.py
uv run --locked python qa/probes/transfers.py
uv run --locked --with playwright==1.62.0 python qa/instances/studies.py
python3 tests/mixer_browser.py
python3 tests/browser_check.py
python3 tests/wayline_browser.py
python3 tests/arrow_raster.py
python3 tests/node_raster.py
python3 tests/signal_browser.py
python3 tests/signal_raster.py
python3 tests/diff_browser.py
python3 tests/compatibility_browser.py
```

The specimen browser tests block external traffic and use the offline document and a simulated subdirectory deployment. They exercise the charts, review and editor, check mobile and desktop layouts, verify profile privacy and inspect the actual TrueType downloads.

## Independent QA

On Linux, `python3 tests/installed_fonts.py` checks 66 Pairwise family and style combinations with `fc-match` in a temporary fontconfig directory. They include the 64 ready-made fonts, the Series X template and the CLI build of [the ten-form example](examples/extended.json). Chromium compares pixels from six installed examples with the same files loaded directly at 14, 18 and 24 px. The test leaves the system font library untouched.

After `./beck site`, run `uv run --locked python qa/visual.py` and open `dist/visual/index.html`. The [drawing check](qa/README.md#review-drawing-changes) compares selected outlines and positions with a reviewed baseline. The pull request workflow attaches the proof even when the comparison fails.

The [Series X check](qa/instances/README.md) compares all 1,024 ten-form exports and 5,120 pairs that differ by one choice. See the [audit instructions](qa/README.md) for source-relative Fontspector findings and Diffenator3 checks. The [shaping probes](qa/probes/README.md) exercise randomized diagrams, Pairwise exports and client-side HarfBuzz. These tools stay outside the production dependency lock.

## Deployment

Only publish a reviewed collection from a clean output directory. Reports embed fonts and sample text. Keep private comparisons out of the site. The public site is served from the root of the separate `gh-pages` branch. Source commits on `main` do not automatically publish. Build with `uv run --locked python becktype.py site` and run the checks above. For a release, update the Pages checkout with the contents of `dist/site/`, including the hidden `.nojekyll`. Review the diff, keep any existing `CNAME`, commit and push `gh-pages`. Confirm the Pages deployment succeeded, then verify the live HTML and font download match the build. Keep old hashed assets available for clients holding cached HTML or skills. Run `uv run --locked python qa/workbench.py --live` to compare Pages with your local site. For a different output folder pass `--site DIR/site`. Run `uv run --locked --with playwright==1.62.0 python tests/field_browser.py DIR/site --live` for both browser handoffs. Run `uv run --locked --with playwright==1.62.0 python tests/challenge_browser.py DIR/site --live` to verify the public challenge, ZIP, link and day-seven draft without posting feedback.

This GitHub repository uses SHA-256 object IDs. Use a current Git version. The [Cloudflare handoff](CLOUDFLARE.md) records how the custom domain was set up.

## Design notes

The [catalog](families/pairwise/catalog.json) records pinned sources, axes, positive cases, unchanged controls and adapters. The adapter tuple is the OpenType tag, the requested Boolean that activates it and the expected glyph when active. A tailed l uses cv05 in Inter and is already the default in Source Sans 3. Changing the base keeps the reader's intent.

The Python pilot subsets a Roman variable font, pins its axes, retains the layout closure and remaps Unicode entries for validated single substitutions. It compares exported glyph indices, clusters, advances and offsets with a reference that enables the corresponding features on the adapted subset before profile remapping. [The contextual r](families/pairwise/rn.py) is a separate GSUB substitution that inherits kerning from the original glyph. [Dedicated tests](tests/test_rn.py) check its drawing, exceptions, and placement against the unaltered r. The WOFF2 check decodes the compressed file before shaping. General contextual shaping, color layers, layout classes and interpolation need dedicated source-level implementations. Do not use this mapping approach for those cases.

Pairwise reading profiles include basic Latin text and selected accents and symbols. Missing characters can trigger fallback. Settings can change the width of text. Browser tests do not establish rendering equivalence in every application. The reading pilot builds at weight 400 and pins Inter's optical size to 14.

## Sources and licensing

See the [Meridian trial](meridian/) for the pinned JetBrains Mono and subset sources with OFL notices.

See [Port Picnic](arcade/port/README.md) for the Pixelify Sans source, OFL and repair details, and [Pip Orchard](arcade/pip/README.md) for original artwork and pending rights confirmation.

| Original | Upstream file | License |
|---|---|---|
| IBM Plex Mono 2.3, IBM Corp. | [Google Fonts, Regular 0c9770d and Bold 17b406d](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) | [IBM OFL](vendor/plexmono/OFL.txt) |
| Inconsolata 3.001, The Inconsolata Project Authors | [Google Fonts snapshot](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/inconsolata) | [Inconsolata OFL](vendor/inconsolata/OFL.txt) |
| Inter 4.001, Rasmus Andersson and contributors | [Google Fonts blob 047c92f](https://github.com/google/fonts/tree/main/ofl/inter) | [Inter OFL](vendor/inter/OFL.txt) |
| Source Sans 3 3.052, Paul D. Hunt and contributors | [Google Fonts blob d259aa4](https://github.com/google/fonts/tree/main/ofl/sourcesans3) | [Source Sans 3 OFL](vendor/ss3/OFL.txt) |

The fonts and their derivatives use SIL Open Font License 1.1. Keep their license and copyright notices with redistributed files. IBM reserves the name “Plex” and Adobe reserves “Source”. Signal, Wayline and Wayline Narrow each install as a separate family with Regular and Bold styles. Pairwise menu names use `Beck Pairwise`, the series letter (A for four-form Inter, B for Source Sans 3, X for ten-form Inter, R for adaptive reading, C for adaptive coding, M for IBM Plex Mono) and the profile ID. A software license has yet to be selected.

For the open books, pinned upstream projects and examples behind development decisions, see the [reference guide](references/README.md). Follow the [reuse checklist](references/REUSE.md) when bringing in third-party code or art.
