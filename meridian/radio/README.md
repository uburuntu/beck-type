# Night shift

June Vale is a fictional radio programmer. Her notebook has three receiver logs, a squelch patch and contacts in Greek and Cyrillic. Select a frequency or focus the dial and press the left and right arrow keys.

[![The night radio log and tuning dial above a sunset ridge](desktop.png)](desktop.png)

[Phone proof](phone.png)

## Replay

From the repository root, activate the environment recommended by `glyphry doctor` and use a fresh output directory.

```sh
python3 meridian/radio/replay.py --binary target/debug/glyphry --keep night-shift
```

The script stages the four editable assets and `recipe.json` alongside copies of [../base.ttf](../base.ttf) and [../OFL.txt](../OFL.txt). It compares the plan with the actual WOFF2, checks the editable files and rebuilds from the exported recipe. All kit files must reproduce byte for byte. Omit `--keep` for a temporary run.

To view the result, serve the kit from your computer and open [the notebook](http://127.0.0.1:8000/).

```sh
python3 -m http.server --bind 127.0.0.1 --directory night-shift/kit
```

## Optional browser proof

Add `--browser` with Python Playwright and either a system `chromium` or Playwright’s installed Chromium. This check serves all requests from the kit in memory.

```sh
python3 meridian/radio/replay.py --binary target/debug/glyphry --browser --keep radio-proof
```

The check verifies actual font selection through Chromium’s developer protocol, exercises keyboard wraparound and compares rendered pixels with the feature or weight changed and restored. Screenshots are saved as `radio-proof/desktop.png` and `radio-proof/phone.png`.

## Why the code profile

For this pinned JetBrains Mono source and toolchain, all three profiles preserve all 1,363 mappings when `ranges` is empty. The full profile takes 79,832 bytes. The text profile fits at 58,444 bytes but drops `calt`, which supplies these code ligatures. The code profile keeps `calt` and `zero` at **72,940 bytes** against a 74,000-byte WOFF2 limit.

Shortwave is the CSS alias. The face retains the JetBrains Mono name. The notebook sets weights 400 and 600, enables slashed zeros on callsigns and leaves other zeros dotted. Keep `font.css`, `font.woff2`, `OFL.txt` and the four preview files together when serving the page.
