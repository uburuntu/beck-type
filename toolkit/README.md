# Beck Type toolkit

This is the existing collection and Python tooling. [Glyphry](../README.md) is the product. New shared font operations belong in its [Rust SDK](../crates/glyphry/).

## Maintain an existing font

[Install the standalone Beck CLI](beck_cli/) to check an existing build or compile trusted Glyphs, UFO and Designspace sources in your own repository. Compare mapped outlines and advances, enforce HarfBuzz examples and review Cyrillic coverage. With a checkout and uv, start here.

```sh
./beck project describe
./beck project inspect vendor/plexmono/IBMPlexMono-Regular.ttf --language uk
```

## Work with the collection

Each trusted family supplies a profile, compiler, checks and specimen. [Pairwise](../families/pairwise/) demonstrates letterform choices on three base designs and contextual features on a fourth. [Wayline](../families/wayline/) and [Signal](../families/signal/) share the same static family pipeline and contextual substitution builder.

## Edit outlines in the browser

The [workbench guide](workbench/) covers editing, export, installation and the project format. `./beck workbench [--out DIR]` produces one HTML file and reports its size and digest. A full site build reserves `workbench/`, `survey-pike/` and `saltmarsh-ledger/`. The editor uses the starter’s pinned source and alternate catalog. Its versioned `.beck` file describes explicit point coordinates for that source. Use the editor or [portable command line](workbench/#edit-from-the-command-line) to reopen it. CLI family profiles and `./beck rebuild` use separate formats.

## Workbench distribution

The [public catalog](https://type.rmbk.me/fonts.json) describes version 1 of the site index. Resolve asset URLs relative to the catalog. Check each binary against its byte count and SHA-256. The `fonts` map owns workbench designs and the `families` map links registered specimens. The current `agent` file is content-addressed. The [same skill](../SKILL.md) is available from `/skill.md` and from the checkout under `.agents/skills/beck-type/`.

The [site builder](workbench/catalog.py) runs Node.js 18+ in a temporary directory, verifies every mapped outline in both formats and matches loose files against the archive. Only then does it stage the downloads. A stale skill pin produces `SKILL_STALE`. Review changes to the runner and its embedded data, rebuild with `./beck agent`, update the pin and rerun the [site checks](../README.md#test-the-specimen).

## Create a working family

Run these once from the checkout. Use a new lowercase slug for each project.

```sh
./beck inspect --from plexmono
./beck new my-font --from plexmono --character g
./beck list
./beck plan --family my-font
./beck check --family my-font
./beck build --family my-font
./beck proof --family my-font
./beck site --family my-font
```

Open `dist/my-font.html` offline. The starter builds two variants of IBM Plex Mono Regular. A keeps the original mapping. B remaps one character. Omit `--character` for the slashed zero. `inspect --from plexmono` and `inspect --family my-font` expose `choices`, the [reviewed alternatives](starters.json) with complete working catalog entries. Pick one by its literal character or copy an entire entry to the generated `catalog.json` to change direction. The source inspector works even when your project file needs repair. `new` returns `guide`, `edit`, `feature` and `preview` for automation. Use `uv run --locked python becktype.py` in place of `./beck` on platforms without a POSIX shell.

The [generator](scaffold.py) checks the upstream license and font digests before writing. It refuses an unsafe ID or existing project. The generated package lives under `families/<id>/`. The final file written is its registration record, `family.json`. The next command discovers it automatically. The [isolated test](../tests/test_scaffold.py) exercises this workflow including a failed write and a changed mapping.

### Keep a saved choice stable

A starter’s version 1 `example.json` is an editable switch. It follows the current catalog. Check the mapping before reusing older unpinned profiles. The browser and compiler now save version 2 with a `binding` containing `source_sha256`, `character`, `tag` and `glyph`. The proof opens on the example’s selection. Changing the passage keeps a saved profile valid. Changing the mapping or the source returns `PROFILE_BINDING` before writing. Restore the original project or save a new choice. Keep the ZIP for exact reproduction.

The exported mapping applies to one Unicode character. For example, switching `g` leaves `ğ` alone even though the source’s `ss02` covers both. Compare installed A and B with `diff` using their defaults. Adding `--feature ss02` would enable the broader upstream set. Starter adapter keys use the code point and source tag, such as `u0067.ss02`.

## Edit one live proof

Run `./beck dev --family my-font --port 0` in a trusted checkout and open the loopback address in the first JSON line. The development server watches the inputs of one offline specimen. It rebuilds when a tracked source changes and reuses checked font bytes for template edits. A failed build displays its error over the last successful proof. A successful change reloads the page, clearing local text.

For automation, read the JSON lines or request `/__beck/status`. Distinguish `build`, `render` and `cache`, check `error` and compare `revision` with the previous successful proof. Keep the template call at the end of `matrix` so the server can tell which files affect only the page. See the [development guide](DEVELOPMENT.md) for dependency tracking, cache limits and timings. Run `./beck proof` and `./beck site` separately for release checks.

## Check a source before drawing

```sh
./beck compatibility vendor/plexmono/IBMPlexMono-Regular.ttf 'vendor/inconsolata/Inconsolata[wdth,wght].ttf' --out dist/review
./beck compatibility 'vendor/inconsolata/Inconsolata[wdth,wght].ttf' --weight 700 --require wayline.arrows
```

The [inspector](compatibility.py) reads local, uncompressed TrueType fonts with Unicode mappings. Each input is evaluated at the default axes unless you specify a weight. Give a matching weight for static fonts. The versioned JSON contains `sources` in request order with a digest, axes, unit scale and per-feature evidence. No files are written unless you supply `--out`. That folder then receives `compatibility.html` and `compatibility.json`. Both contain measured names and metrics. They omit local paths and font binaries. Review before sharing.

A clear result means the requested tag is free, required characters have uniform positive advances and the sampled text survives default shaping. Check the separate `dlig_changes` advisory before enabling discretionary ligatures. Verify drawing fit, neighboring text and real editor behavior separately. Each `--require` applies to every file. An unmet requirement retains both reports and exits 1 with `FEATURE_CONFLICT` and a zero-based source index. Without that flag conflicts are informational.

The [Pairwise mixer contracts](../families/requirements.py) map `wayline.arrows`, `signal.bars`, `signal.sparks` and `signal.status` to candidate tags, test tokens and extra guard characters. The probes include the original three arrows, all 11 valid bar levels and the three status tokens. Sparkline probes sample a much larger space. For example, to inspect a source in Python use the following.

```python
from families.requirements import inspect_font
source = inspect_font("vendor/plexmono/IBMPlexMono-Regular.ttf")
arrows = source["features"]["wayline.arrows"]
assert arrows["status"] == "clear" and arrows["cell"] == 600
```

Standalone [Wayline 0.300](../families/wayline/README.md#construction) uses `wayline.connections` with 63 tokens on that same `ss06` tag. To test this larger grammar use `toolkit.compatibility.inspect_font(path, CONNECTIONS)` with `CONNECTIONS` from `families.wayline`. The CLI’s `--require wayline.arrows` checks the version 2 mixer behavior. Keep both meanings separate in profiles, tests and compatibility reports.

`wayline.nodes` adds a separate `ss10` contract for labels. [bounded_span](opentype.py) recognizes complete runs and replaces each cell separately. [Wayline](../families/wayline/nodes.py) supplies the brackets, interior glyphs, space handling and length limit. Use [check_cell_sets](fonts.py) to compare every combination of switches against independently expected glyphs and source positions. Signal also uses this check.

A package can pass its own map of IDs to `(tag, samples, guard_characters)` tuples as `probes=` on [StaticFamily](static.py). Before invoking the installer the pipeline checks the exact pinned instance, the declared cell width and tags, and any unacknowledged discretionary ligature interactions. Feature tests must include a valid example and a nearby control. Update the assumptions, contract, fixture and proof together when the grammar changes.

## Portable source adapters

A profile records the meaning of a choice. A [SourceAdapter](adapters.py) binds that meaning to a pinned font. Run `./beck adapters --out dist/adapters` for five JSON examples. A different project can load one without importing Pairwise or evaluating any code from the document.

```python
import json
from pathlib import Path
from toolkit.adapters import SourceAdapter

def load(name):
    doc = json.loads(Path("dist/adapters", name + ".json").read_text())
    return SourceAdapter.from_dict(doc)

old, new = load("inter"), load("ss3")
old.check_source("vendor/inter/roman.ttf")
new.check_source("vendor/ss3/roman.ttf")
choices = dict(old.defaults, tailed_l=True)
preview = old.migrate(choices, new)
assert preview["compatible"]
assert old.resolve(choices)["cv05"] is True
assert new.resolve(preview["choices"])["cv04"] is False
```

Version 1 documents contain `id`, `sha256`, `bindings` and optional fixed `axes` and `contextual` drawings. Each binding has a stable ID and Boolean `default`. Keep that meaning across sources. Allocate a new ID for a different meaning. Never match by list position or similar glyph names.

| Kind | Required data | Resolved value |
|---|---|---|
| `tag` | `tag`, `active` and optional expected `glyph` | Enable the tag when the choice equals `active` |
| `axis` | `tag` and two `values` | Coordinate for false or true |
| `advance` | Two `values` | Change in em for false or true |

`settings(choices)` returns tags, axes and an advance. The family compiler applies them, checks the actual glyphs and handles any contextual drawing. A descriptor has no code or file paths. The host supplies a trusted local source and verifies its bytes via `check_source`. Matching a digest alone cannot establish the meaning of a switch. Review a positive and a nearby unchanged example before accepting a new binding.

Implement `source_adapters()` and `migrate(profile, target)` in a family package for the [CLI](cli.py). The [Pairwise registry](../families/pairwise/adapters.py) validates the input schema, checks both pins, transfers by ID and plans the resulting version. Its local choices use false as the portable default. A drawing that ships enabled upstream may therefore require a tag to switch it off. A target receives defaults for new IDs. The preview lists preserved IDs, added defaults, omitted defaults, unsupported requests and changed bindings. No shared IDs or any unsupported request blocks conversion. `MIGRATION_UNSUPPORTED` contains no migrated profile. A successful `--out DIR` writes only `profile.json`. Keep the input file separate.

For a browser, include [transfer.html](transfer.html), [transfer.css](transfer.css) and [transfer.js](transfer.js). Supply the trusted adapter map, labels, feature titles and options, a resolver returning a loaded CSS font family, a comparison sample, a save callback and an apply callback. Refresh with the selected source and choices on every edit. The [cross-runtime check](../qa/probes/transfers.py) covers every input profile against every target, including identity transfers. [Browser tests](../tests/transfer_browser.py) verify that previews use real files and private text stays out of profiles.

## Compose cell features

[Pairwise Mono](../families/pairwise/mono.py) binds [Wayline](../families/wayline/) and [Signal](../families/signal/) to a single digest-checked Plex source. The [versioned examples](../families/pairwise/mono.json) exercise touching tokens, malformed neighbors and unchanged text. Try both styles with the CLI.

```sh
./beck inspect --family pairwise
./beck plan --profile examples/mixer.json
./beck mix signal.bars wayline.arrows --weight 700
./beck build --profile dist/BeckPairwiseM1100-Bold.json
```

The [mixer](mixer.py) accepts trusted `Package(version, probes, install)` objects. Each installer gets a private static font and the selected IDs for its package, in registration order. It appends only those sets. Group features that share outlines in a single installer. Keep the registry order stable within a profile version. Use the semantic IDs in saved files. The four bits in the font name only identify profiles within the current series.

```python
from families.pairwise.mono import MIXER, SOURCE

raw = SOURCE.source_bytes("Regular")
font = MIXER.compose(raw, ["signal.status", "wayline.arrows"])
assert font.getBestCmap()
```

By default `compose` returns a working TTFont with the selected stylistic sets off. Use the family build for licensed, renamed exports. Pairwise passes `defaults=True` so those same lookups also run through `calt`. Disable contextual alternates for literal text, or disable them and turn on individual installed sets to narrow the selection. The unmodified mix has no added lookups.

The resolver rejects duplicate IDs, missing features and tag collisions. Preflight checks the source before drawing, including metrics, optional ligatures and any existing `calt` when requesting defaults. Unrelated packages can still interact through context. Always verify mixed inputs, unchanged controls and both build orders. [Composition tests](../tests/test_mixer.py) compare the full TTF, decoded web font, regenerated profile and license. A family can opt into the `mix` shorthand by implementing `mix(features, weight, out)` alongside its regular profile API.

## Compile many choices from one template

[Pairwise Series X](../families/pairwise/extended.py) resolves ten independent Inter letterforms from one static font. The template carries all the drawings and layout. Each switch changes selected Unicode mappings, the install name and the required checksums. Use this path when every switch can be expressed as a disjoint set of one-to-one glyph substitutions. Build contextual behavior such as the [adapted r](../families/pairwise/rn.py) into the template first.

```sh
./beck schema --family pairwise
./beck plan --profile examples/extended.json
./beck build --profile examples/extended.json
```

The [version 3 profile](../examples/extended.json) carries the base and named booleans. The catalog’s key order determines the bits of the install name, independent of the order in a saved JSON file. Profile versions 1 and 2 continue to resolve their existing letterforms and diagram features.

1. Prepare a renamed, uncompressed static TrueType font with matching format 4 Unicode maps in the Basic Multilingual Plane. Include the series marker and one zero per switch in its family, unique ID, full name and PostScript name.
2. Call `template(font, maps, marker)` from [instances.py](instances.py) with ordered feature keys and source-to-alternate glyph name maps. It consumes the prepared font and returns its serialized bytes and a program of aligned edits. Two switches touching the same code point raise `INSTANCE_CONFLICT`. An unused switch raises `INSTANCE_EMPTY`.
3. Give `instance(data, program, choices)` the original bytes and trusted program. It checks the template digest and requires exactly the declared boolean keys. Verify each emitted TTF with `check_tables` and compare its default shaping with the prepared source using the selected tags. Repeat the shaping check on decoded web fonts.
4. To use the same program in a specimen, pass the template through `page.asset` and inline [instances.js](instances.js). Call `createInstances({source, program}, assets, prefix)`. Await `load(bits)` for a CSS family and `bytes(bits)` for the download. Build the bit string from validated choices in program order. Keep offsets and glyph IDs in the trusted build. The browser checks the template digest when Web Crypto is available.

Pairwise checks the two extremes and ten isolated switches during each collection build. The [release probe](../qa/instances/README.md) compares all 1,024 exports and 5,120 pairs that differ by one setting. The [browser test](../tests/extended_browser.py) verifies the template request, blind rounds, saved profiles, downloads and CLI reproduction.

## Release inputs and integrity

A trusted family exposes `release_recipe(profile)` on its project or package. Validate with the same plan used for building, then return a canonical `profile`, a versioned `adapter` with an ID, a `sources` list and ordered `features`. [Pairwise](../families/pairwise/release.py) uses checked adapters for reading and coding and a separate contract for the diagram mixer. [StaticFamily](static.py) uses reviewed comparisons and canonical style order. [Starter](starter.py) describes the single alternate. Use the optional `ink` value to select an existing proof color.

Each source needs a name and version in `name`, an upstream `url`, a local `path` and `license` relative to the checkout, plus pinned `sha256` and `license_sha256` values. Each feature needs an `id`, `title`, selected `value`, build `detail`, a short `sample`, a nearby `control` and output `settings`. Settings are OpenType switches on the finished font. A baked-in choice uses an empty object. A global axis change can affect both samples.

[The verifier](integrity.py) reads a bounded, canonical ZIP without extracting files or importing its compiler. It checks the file set, sizes, digests, source references, adapter identity and matching TTF and WOFF2 names. It rejects duplicate paths and JSON keys, symlinks and ambiguous names. The limits are 64 MiB, 512 entries, 255 characters per path and 2 MiB per JSON file. The manifest covers every other file. Only a separately trusted whole-archive digest establishes that this is the expected delivery. [Integrity tests](../tests/test_integrity.py) exercise both layers.

### Create and reproduce a delivery

`uv run --locked python becktype.py release --family my-font` uses the registered example unless you pass `--profile`. The CLI stages the ZIP and its checksum together with [Outputs](outputs.py). It prints `files`, `fonts`, `sha256`, `bytes`, `entries`, `family`, `name`, `font_version`, `adapter` and `compiler`. Record the full ZIP digest. The twelve characters in a filename are a convenient identifier.

In Python, start from a trusted, registered package. Only declare source files that a recipient needs to build that profile. Do not enumerate the working tree, include private text or copy previously built fonts. The [registry](../families/release.json) lists the inputs for each built-in family and dependencies between families. [New projects](../families/release.py) include their module, catalog, manifest, example and the HTML, CSS and JavaScript inputs for the comparison. The optional `release_comparison(profile, built)` hook returns a self-contained HTML document. Use the canonical profile and the staged `Outputs` to reuse the selected font bytes. Add any new imports and data dependencies explicitly. Update [COMPILER](releases.py) for changes shared across all projects.

```python
import json
from pathlib import Path
from families import collection
from families.release import compiler_inputs
from toolkit.outputs import Outputs
from toolkit.releases import release, check

family = next(f for f in collection() if f.id == "pairwise")
profile = json.loads(Path("examples/adaptive-coding.json").read_text())
out = Outputs("dist/coding")
receipt = release(family, profile, compiler_inputs(family.id), out)
out.publish()
verified = check(receipt["files"][0]["path"], receipt["sha256"])
assert verified["pinned"]
```

| Member | Contract |
|---|---|
| `profile.json`, `schema.json`, `adapter.json` | Canonical choices, accepted input schema and the source-specific mapping used by the build |
| `compiler/` | Reproduction snapshot with Python sources, templates, project metadata, lockfile and only the selected donor binaries and licenses under `vendor/` |
| `fonts/` | Installable TTF and decoded-and-checked WOFF2 pairs with a copy of the matching OFL notice |
| `features.json`, `FEATURES.md`, `specimen.html` | Machine-readable examples, resolved choices and an interactive proof with the exact TTFs embedded |
| `comparison.html` (starter) | Original and alternate drawings, example and control, plus both pinned profile downloads. Opens on the release choice. |
| `manifest.json` | Format `beck-type.release`, version 1, versions and digests for the font sources, adapter and compiler, and an inventory with sizes and SHA-256 for every other member |
| `README.md` | Recipient instructions for a clean build using only `compiler/` and `profile.json` |

The compiler identity covers declared compiler files, templates, catalogs and dependency lock. Vendor inputs have separate pins. The outer archive stores sorted members without compression, uses the ZIP epoch and fixed file modes, and omits timestamps from the host, Git state and output paths. Editing a release template can change the ZIP digest while leaving all font digests unchanged. The snapshot supports `release`, `plan` and `build` with its supplied profile. Use the project checkout for the complete specimen site and development tools.

A successful `verify` checks structure and hashes. It never runs the supplied code. `rebuild` checks those hashes, reads the profile, selects a trusted local family from the registry and compares the full regenerated file. An unrecognized family is rejected. A trusted original snapshot is the way to reproduce older compiler versions. Review its code before use. Publishing is a separate action. The project has not granted a general software license for this snapshot.

| Failure | Recovery |
|---|---|
| `RELEASE_DIGEST`, `SOURCE_CHANGED` | Recheck the trusted digest, then replace the named input with the pinned version |
| `RELEASE_PATH`, `RELEASE_ARCHIVE`, `RELEASE_LIMIT`, `RELEASE_JSON`, `RELEASE_MANIFEST`, `RELEASE_FILES` | Obtain a fresh, unmodified release. Repacking can change paths, metadata or file order. |
| `RELEASE_INPUT`, `RELEASE_DEPENDENCY` | Check the input list and run `uv sync --locked` in the correct project |
| `RELEASE_EXAMPLE`, `RELEASE_SWITCH` | Reproduce the named feature and case in both formats. Check shaping and the documented switch. |
| `RELEASE_MISMATCH` | Compare the first differing member and `compiler_changed`. Use the pinned snapshot when your checkout has moved on. |

## Review a font change

Generate a self-contained specimen and a machine-readable report with [diff](diff.py). In the first example the two files are deliberately the same. Turn on just one feature in the second column.

```sh
./beck build --family signal
./beck diff dist/BeckSignal-Regular.ttf dist/BeckSignal-Regular.ttf --feature ss08 --text '[1254376589]' --out dist/review
```

Open `dist/review/diff.html` for the comparison at 48, 24, 16, 14 and 12 px, an outline overlay for the first changed line and per-cluster details. Read `dist/review/diff.json` for the exact inputs, coordinates, outline digests and affected clusters. The HTML embeds the font files. Both outputs retain the text. Focus a marked sample to scroll horizontally with the arrow keys. **Wrap long lines** reflows both views at shared cluster boundaries. A line break can affect the displayed shaping. Measurements always use the original lines. Use licensed fonts and synthetic examples when sharing reports.

| Mode | Behavior |
|---|---|
| Two paths only | Compare default shaping on a mixed synthetic sample |
| `--feature ss08` | Force the feature off in the first input and on in the second |
| `--feature ss08 --both-on` | Enable the same feature in both files for release-to-release comparison |
| `--fail-on-change` | Keep both reports and exit 1 on changed sampled clusters, changed horizontal header line metrics or absence of the requested feature where enabled |

To check a reviewed baseline, supply the real old and new files, the same feature setting on each side and a meaningful sample. For example, after saving an approved build at `approved.ttf`, run the following.

```sh
./beck diff approved.ttf dist/BeckSignal-Regular.ttf --feature ss08 --both-on --text '[1254376589]' --fail-on-change --out dist/regression
```

The engine takes uncompressed TrueType fonts with `glyf` outlines at default axis positions. It shapes one run per line with HarfBuzz, compares shared cluster boundaries and normalizes distances by units per em. It reports missing characters and changed advances, offsets, glyph names and decomposed outlines. Naming or point order alone can trigger a difference. Identical sampled clusters say nothing about untested text, hinting, wrapping, pixel equivalence or other engines. Very long lines and large fonts skip the optional [SVG overlay](overlay.py).

### Gate the collection against reviewed outlines

After `./beck site`, run `uv run --locked python qa/visual.py`. Open `dist/visual/index.html` or parse `dist/visual/changes.json`. This comparison shapes fixed examples from current site assets and checks their paths, placement and line metrics against a [reviewed baseline](../qa/visual-baseline.json). To isolate an example use `--case BeckWayline-Regular` with a separate `--out` directory.

A mismatch fails the check and retains its proof. On pull requests the [quality workflow](../.github/workflows/quality.yml) includes the previous snapshot when available and attaches the proof under `visual/` in `type-proofs`. Use the [review procedure](../qa/README.md#review-drawing-changes) for intentional drawing changes. Keep raster checks for hints, clipping and joins.

## Extend a family

1. Review its executable Python and template before running it. The [registry](../families/__init__.py) derives the module name from a validated local folder. A manifest cannot redirect imports or choose another profile path. Profiles are data. Pairwise and Wayline use explicit registrations. Family routes match their IDs. The full site reserves its root for the collection. The CLI accepts a `site_index(out)` callback for an unfiltered site build. It runs after every family has staged its assets and before publication. Return the result of `out.add("site/index.html", html_bytes)`. [The Beck Type cover](../families/cover/__init__.py) uses only filenames in the staged output to avoid linking stale builds. Pass an ordered `parts=` tuple of additional assets to `StaticFamily` to share markup and styles across specimens.
2. Use [Starter](starter.py) for a single existing one-to-one alternate. For independent opt-in sets, use [StaticFamily](static.py) and the [Signal example](../families/signal/__init__.py). Supply the pinned source, feature metadata, an installer and a verifier. Package the source alongside its original license and a digest manifest in `vendor/`. For variable sources [pin all axes per style](../vendor/inconsolata/source.json). The pipeline checks the original digest and axis bounds, instantiates a static source and verifies the derived font against that instance. Pass a shared specimen path with `template=` when two families use the same interaction.
3. The [cell rule builder](opentype.py) accepts ordered passes of contextual single substitutions. Only use it for a compatible static source. Define positive and unchanged examples, interactions and any geometry checks. Add public fixtures to the catalog’s `comparisons` map. The static pipeline checks the expected number of changed clusters and rejects movement or missing glyphs before publishing feature reports.
4. For a different kind of family, implement the following five functions. Queue writes in the output layer. Run `list`, `schema`, `inspect`, `plan`, `build` and `check` for the project. Finish with collection-wide `proof` and `site`.

| Function | Return value and side effects |
| --- | --- |
| `schema()` | A JSON Schema for the family’s versioned input |
| `inspect()` | The source pins, feature descriptions and sample cases |
| `plan(profile)` | Validated settings and expected inputs or artifacts, without writing files |
| `build(profile, out)` | A JSON-compatible report. Queue checked bytes with `out.add(relative_path, bytes)` and include the returned hashes and paths |
| `matrix(page=None)` | Verify the family’s declared test cases and return a report. State which combinations were checked and use a separate release probe for large spaces. If a page was requested, add files with `page.asset(name, data)` and include `page.render(template_path, payload)` in the report |

Raise `Fault("STABLE_CODE", **details)` for a failed invariant. Keep examples synthetic. Include the family or style, case, expected and actual values when possible. Check the [CLI](cli.py) and [output layer](outputs.py) for the full interface. The runner stages all requested families in memory, rejects duplicate output names and only starts writing after verification. It replaces a file atomically and skips unchanged bytes. A filesystem failure during publication can still leave a partially updated directory.

## Reuse the processing steps

- [fonts.py](fonts.py) verifies pinned inputs and handles timestamp-stable serialization, static naming, WOFF2 decoding and HarfBuzz signatures. Pass a verifier to `woff2` to apply the same checks after decompression.
- `check_substitution` checks a specific class of feature. On a one-glyph-per-character sample, pass an expected mapping of character indices to new glyph IDs. The checker compares the entire run, including cluster, advances and offsets. An empty mapping checks an unaffected control. Supply `cell` for fixed-pitch samples. Use separate checks for ligatures or complex-script shaping.
- [outputs.py](outputs.py) gives the same template base64 data for offline use and content-addressed relative URLs for hosting. Each template needs exactly one `/*assets.js*/` and one `/*DATA*/null` placeholder. [assets.js](assets.js) supplies a shared `specimenAssets(data.site)` loader and download helper. Use a distinct CSS family name per font file.
- [benchmark.py](benchmark.py) reports on/off shaping timings and whether glyphs or positions changed. See [Wayline’s measurements](../families/wayline/README.md) before applying its feature to long runs.
- [proofs.py](proofs.py) supplies optional matrix checks for a collection of binary preferences. The calibration UI is useful for Pairwise. A family with one optional setting can instead render the choice directly, as Wayline does.

## A blind fitting for another family

The smallest reusable part is [CalibrationSession](calibration.js). It takes an ordered list of binary features and one starting value per feature. No font names, glyphs, storage or DOM are involved. This example runs with Node from the repository root.

```js
const {CalibrationSession} = require('./toolkit/calibration.js');
const fitting = new CalibrationSession({
  keys: ['open_four', 'crossed_seven'],
  initial: {open_four: true, crossed_seven: false},
});
const first = fitting.round();
// Render first.a and first.b on identical text, without the feature labels.
fitting.answer('b');
fitting.answer('same');
console.log(fitting.choices(), fitting.results());
```

- `round()` returns `{index, total, key, a, b, answer}`. Both candidates are complete settings objects. Only `key` differs. At the end it returns `null`.
- `answer('a' | 'b' | 'same')` moves forward. A tie keeps the starting value. `choices()` combines the accepted answers with all remaining defaults.
- `back()` revisits the same pair and previous answer. Changing it discards answers that depended on it. `results()` lists completed decisions in trial order.
- The constructor balances the number of true values on each side, then shuffles once. Tests can pass a `random` function returning a number in [0, 1).

## Supply the charts

Use [catalog.json](../families/pairwise/catalog.json) as a working example. The UI reads `bases[id].label`, `features[key]` and `fitting`. Give each feature a `title`, a representative `glyph` and two `options` labels in false, true order. Set `fitting.family`, a fresh `sample` passage and one round per key. A round looks like this.

```json
{"key":"open_four","lines":["4","1 4 7","Gate 42","Meet me at gate 42 at 4 pm."]}
```

The four lines progress from a character to a sentence. Keep them short enough for narrow screens. Every line must show the change being tested. Include all features in the final passage. Trial order is independent of the profile’s bit order.

## Adaptive fitting

Load [adaptive.js](adaptive.js) alongside the fixed session. Pass `{keys, initial, random}` to `new AdaptiveSession(...)`. The optional random function returns a number in [0, 1). Use `round()`, `answer("a" | "b" | "same")`, `back()`, `choices()` and `results()` as for a fixed session. The trial index advances through visits. Look up the text by `round.key` and zero-based `round.visit`. The projected `total` can grow when the reader abstains or contradicts an earlier vote. A sequence has at most `2n + min(n, 2)` trials for n switches.

Supply `fitting.adaptive = true` and a `visits` array of three different four-line charts per key. Optionally supply `fitting.letters` as a short display string. [Pairwise’s chart adapter](../families/pairwise/charts.py) joins the rehearsed examples to existing titles by ID. Each abstention gets a reversed second visit, along with up to two sampled explicit decisions. A split gets a third. The session counts only explicit votes and falls back to the starting value on a tie. Each result reports `trials` and `status`. A split remains `mixed` even after a deciding vote. Save only `choices()`. [Session tests](../tests/adaptive.test.cjs) cover changed histories and scheduling.

For metric switches, [createInstanceBank](instances.js) routes the leading bits to equally sized template IDs. The suffix edits disjoint letter mappings within that template. [Series R and C](../families/pairwise/studies.py) each use four pinned templates. Small sets can combine changes in outline, weight and tracking this way without prebuilding every download. This strategy still grows exponentially in the number of template bits. Check [real pixel differences](../qa/instances/studies.py) for every chart and [actual exports](../tests/adaptive_browser.py) for representative paths.

## Connect a browser

Include [the markup](fitting.html) once inside a container. Load [the styles](fitting.css), then the session and [browser adapter](fitting.js) as classic scripts. [lab.html](../families/pairwise/lab.html) supplies the shared button, action and note styles, palette variables `--paper`, `--ink`, `--line`, `--hot`, `--dim` and the `--ui` font. The CLI inlines these assets for Pairwise’s hosted and offline specimens.

Call `createFitting({container, catalog, resolve, show, edit, study})` and use the returned `start(baseId, defaults)` and `toEditor()` methods.

| Function | Host responsibility |
| --- | --- |
| `study(baseId)` | Optional. Return `features`, `fitting` and any `defaults` needed for choices absent from the previous base. The adapter uses the main catalog when omitted. [Pairwise](../families/pairwise/lab.html) uses this to switch between four and ten rounds. |
| `resolve(baseId, choices)` | Load the requested font, register it in `document.fonts` and return a promise for `{face, name, font, profile}`. Use a distinct CSS family in `face` and a human-readable family in `name`. The two callbacks save the exact font and settings used for that preview. Reject on failure to allow retry. |
| `show(id)` | Show the requested section (`exam` or `result`) and hide other views with the HTML `hidden` attribute. |
| `edit(baseId, choices)` | Open the host editor with the choices made so far. |

The browser adapter loads both alternatives before accepting a vote. It uses the selected file from the final pair for the reading proof and download. There is no collection of answers. Requests for prebuilt font URLs can disclose settings to the host. Series X loads a single template and resolves its choices locally. The offline proof embeds the files.

## Verify the choices

[verify_pairs](proofs.py) takes a catalog, base ID and a mapping from bit strings to font bytes. For each base, generate all combinations in the insertion order of `features`, with a shared glyph order. The check shapes all lines and the final passage with HarfBuzz. It rejects missing characters and comparisons with identical glyph sequences, including spacing-only differences. Review the actual drawings at reading sizes too. Different glyph IDs alone cannot establish that two shapes are visibly distinct.

### Mix and compare in a specimen

Pass shared filenames in `parts` to [Specimen.render](outputs.py) and use explicit `Path` objects for local family fragments. Each template slot must occur once. [Pairwise](../families/pairwise/__init__.py) uses both kinds of slots to produce one HTML document.

[createMixer](mixer.js) binds the finite table of exports to semantic profiles. Provide a catalog with ordered features, supported styles, a base ID and a series, a bank keyed by style and bits, a family name, a unique CSS alias prefix and the [specimen asset loader](assets.js). Call `resolve(profile)` to validate and canonicalize the selection before updating controls. The result has a loaded-face promise from `load()`, a font download from `font()` and a settings export from `save()`. Fall back to a visible error and retry on a failed load. Only the latest selection may update the proof or enable the download. [The diagram editor](../families/pairwise/mono.js) shows this pattern.

For a second blind comparison, include [replay.js](replay.js) and [replay.css](replay.css). Mount `const replay = createReplay(element)`. Call `replay.clear()` before a profile change, then `replay.set({selected, original, mode: "mono"})` with two loaded CSS aliases. The default reading passages exercise I, l, a, 0 and rn. Supply `passages` for other features, `selectedSettings` and `originalSettings` for different OpenType settings and `same: true` for an unchanged profile. The reveal identifies the sides. Voting never edits or serializes a preference.

A bank of ready-made files grows to 2^n entries for n independent switches. For larger sets of disjoint letterforms, [compile from one template](#compile-many-choices-from-one-template). The reusable calibration session works with either resolver.

## Maintaining Beck Type

Run the following commands from the repository root. The [design guide](../DESIGN.md) covers visual review.

### When the task is maintainer migration

For a downstream repository, start with the [maintainer CLI](../toolkit/beck_cli/) and [migration controls](../qa/projects/). Name the downstream step someone could retire. Run the wheel smoke test and use the build extra for source operations. Compare an unmodified external source or a small faithful fixture at the same revision. Record what Beck still delegates. Keep collection commands, the standalone CLI and the browser workbench distinct. Preserve the maintainer’s fallback. Creator tasks can use these capabilities without replacing anyone’s pipeline.

### Make a font for someone

Start with [SKILL.md](../SKILL.md) for a font or workbench task. It is also the source for the public `/skill.md` and the repository skill. Use `./beck agent` to compile a local runner. Use fresh output directories, check the actual font files and compare a replayed kit. Keep private drafts out of examples and deliverables.

When the runner, templates, source or sample drawings change, review the `./beck agent` digest and update the `BECK_SHA256` line in SKILL.md. A full site build checks the pin. Retain old hashed runners when deploying so cached copies of the skill still work.

### Run the smallest relevant loop

1. Set up with `uv sync --locked`. Run `uv run --locked python becktype.py list` to discover family IDs, commands and examples. Use `schema`, `inspect` and `plan` with the relevant `--family` before changing a profile.
2. For a feature or adapter change, add a positive case and a nearby unchanged control. Run `build` and `check` for that family, then `uv run --locked python -m unittest discover -s tests -v`. Verify both the installable font and the decoded web font where available.
3. For a specimen, generate `proof` and `site`. Run the relevant browser checks in [README.md](../README.md) and inspect desktop and mobile proofs. Test keyboard interaction, narrow widths, errors, a real download and its default behavior. For shared work run the whole collection, including the Node tests.
4. On failure, report the command, stable error code when available, expected and actual behavior and a minimal synthetic example. Keep private reader text out of profiles, fixtures, logs and shareable reports.

### Review a release

For release changes, run `uv run --locked python qa/reproduce.py` and the [offline proof checks](../qa/README.md#rebuild-the-release-collection). Include new compiler inputs explicitly. Require equality of the full archive before calling a release reproducible. For a docs-only trial give a fresh participant the ZIP, checksum and trusted digest, with no commands or prior session. Record failures and distinguish an agent trial from a designer study. Publishing an archive or assigning a software license requires a separate decision.

### Engineering boundaries

Keep family logic in `families/`, shared collection code in `toolkit/`, licensed upstream files beside their licenses in `vendor/`, and generated artifacts in `dist/`. Review executable family packages before running them. Pin source digests. Version choices by their meaning and resolve tags per source. For source changes, compare both a successful and a blocked migration with `./beck migrate`. Run `uv run --locked python qa/probes/transfers.py` after generating the site when changing transfer semantics. Keep unsupported operations explicit. Preserve default text, upstream features and cell positions where promised. Distinguish measured results, visual judgment and proposed budgets.

Inspect Pairwise’s cap line, x-height and baseline, confirm one change per blind pair and verify the chosen glyphs in the export. Check Wayline joins and Signal charts at reading sizes and fractional zoom. Preserve the Pages checkout’s `CNAME`, `.nojekyll` and cached assets on releases. Keep unrelated changes out of commits.
