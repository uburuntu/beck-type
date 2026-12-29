# A blind fitting for another family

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

Use [catalog.json](../catalog.json) as a working example. The UI reads `bases[id].label`, `features[key]` and `fitting`. Give each feature a `title`, a representative `glyph` and two `options` labels in false, true order. Set `fitting.family`, a fresh `sample` passage and one round per key. A round looks like this.

```json
{"key":"open_four","lines":["4","1 4 7","Gate 42","Meet me at gate 42 at 4 pm."]}
```

The four lines progress from a character to a sentence. Keep them short enough for narrow screens. Every line must show the change being tested. Include all features in the final passage. Trial order is independent of the profile’s bit order.

## Connect a browser

Include [the markup](fitting.html) once inside a container. Load [the styles](fitting.css), then the session and [browser adapter](fitting.js) as classic scripts. [lab.html](../lab.html) supplies the shared button, action and note styles, palette variables `--paper`, `--ink`, `--line`, `--hot`, `--dim` and the `--ui` font. The pilot CLI inlines these assets when building both specimens.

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
