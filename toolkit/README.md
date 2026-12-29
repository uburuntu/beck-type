# Beck Type toolkit

The CLI knows commands. Each registered family supplies the behavior behind them. [Pairwise](../families/pairwise/) builds a matrix of reader choices. [Wayline](../families/wayline/) adds a contextual feature to two fixed-pitch styles. Both produce installable fonts, verified web fonts, offline proofs and hosted specimens.

## Add a family

1. Create a reviewed Python package under `families/<id>/`. Include the source pins, cases, compiler, specimen template and a profile example in `examples/`. Place original fonts with their license in `vendor/`. Preserve the source license, reserved names and authorship.
2. Register a `Family` in [the collection](../families/__init__.py) with a unique stable ID, display name, import path, example path and relative site directory. The first entry is the default for single-project commands. The command line accepts only registered IDs. Project packages are trusted executable code. Profile JSON never selects an import path.
3. Implement the five functions below. Keep all file writes in the runner. Use [the collection tests](../tests/test_collection.py) to check registration, profile rejection, collisions, reproducibility and failure isolation.
4. Run `list`, then `schema`, `inspect`, `plan`, `build` and `check` with `--family <id>`. Finish with collection-wide `proof` and `site`. An omitted family on `check`, `proof` and `site` selects every registered package.

| Function | Return value and side effects |
| --- | --- |
| `schema()` | A JSON Schema for the family’s versioned input |
| `inspect()` | The source pins, feature descriptions and sample cases |
| `plan(profile)` | Validated settings and expected inputs or artifacts, without writing files |
| `build(profile, out)` | A JSON-compatible report. Queue checked bytes with `out.add(relative_path, bytes)` and include the returned hashes and paths |
| `matrix(page=None)` | Verify every supported combination and return a report. If a page was requested, add files with `page.asset(name, data)` and include `page.render(template_path, payload)` in the report |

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

## Connect a browser

Include [the markup](fitting.html) once inside a container. Load [the styles](fitting.css), then the session and [browser adapter](fitting.js) as classic scripts. [lab.html](../families/pairwise/lab.html) supplies the shared button, action and note styles, palette variables `--paper`, `--ink`, `--line`, `--hot`, `--dim` and the `--ui` font. The pilot CLI inlines these assets when building both specimens.

Call `createFitting({container, catalog, resolve, show, edit})` and use the returned `start(baseId, defaults)` and `toEditor()` methods.

| Function | Host responsibility |
| --- | --- |
| `resolve(baseId, choices)` | Load the requested font, register it in `document.fonts` and return a promise for `{face, name, font, profile}`. Use a distinct CSS family in `face` and a human-readable family in `name`. The two callbacks save the exact font and settings used for that preview. Reject on failure to allow retry. |
| `show(id)` | Show the requested section (`exam` or `result`) and hide other views with the HTML `hidden` attribute. |
| `edit(baseId, choices)` | Open the host editor with the choices made so far. |

The browser adapter loads both alternatives before accepting a vote. It uses the selected file from the final pair for the reading proof and download. There is no collection of answers. In the hosted pilot the requested font URLs can disclose settings to the host. The offline proof embeds the files.

## Verify the choices

[verify_pairs](proofs.py) takes a catalog, base ID and a mapping from bit strings to font bytes. For each base, generate all combinations in the insertion order of `features`, with a shared glyph order. The check shapes all lines and the final passage with HarfBuzz. It rejects missing characters and comparisons with identical glyph sequences, including spacing-only differences. Review the actual drawings at reading sizes too. Different glyph IDs alone cannot establish that two shapes are visibly distinct.

The static pilot stores 2^n files per base for n choices. For larger families, provide a different resolver and validation strategy. The Pairwise compiler, manual editor and v1 profile schema are family-specific. The reusable session does not depend on them.
