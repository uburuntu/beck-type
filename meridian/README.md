# Meridian display name study

Use **[full](full/)** for the open-ended field and preview if the extra 27,992 bytes over [expanded](expanded/) fit the budget. Both restore the missing letters in the brief. Full also kept the double-struck ℤ in the unseen handle `ℤoe`. Neither covers the Persian or Han examples. This [local equivalent](index.html) uses synthetic text only. It never runs the displayed command.

Two newer experiments explore hard limits. The [Lantern Bay map](lantern/)
extends a 35 KB text face to Greek. The [Night shift notebook](radio/)
retains all mappings and code ligatures in 74 KB. See the [feature
trade-offs](../WEB.md#choose-opentype-features) before choosing a profile.

## Try it

Run `python3 -m http.server 8000 --bind 127.0.0.1 --directory meridian` from the repository root. [Type a sample](http://127.0.0.1:8000/?face=full&sample=Łukasz) and switch versions. Links carry the sample in the URL. Use `?face=full&zero=0` to compare the default zero.

For a separate project, keep the kit’s `font.woff2`, `font.css` and `OFL.txt` together, load its stylesheet and target **both** elements explicitly.

```html
<link rel="stylesheet" href="/full/font.css">
<style>
  #builder-displayName, #builder-cmd {
    font-family: "Meridian Trial", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
    font-feature-settings: "zero" 1;
  }
</style>
```

Retain the editable kit for revisions. From the repository root with [the project Python environment](../WEB.md) active, rebuild into a new directory with `cargo run --locked -p glyphry-cli -- web meridian/full/recipe.json /tmp/meridian-rebuild`. Run `python3 meridian/replay.py` against the debug build to compare both kits and exercise failure cases.

## What Chromium drew

Debian 13, Chromium 156.0.8078.79, Playwright Python 1.62.0, 360 × 800 and 1280 × 800 CSS pixels. [Rows](evidence/rows.tsv) use [face IDs](evidence/faces.tsv) × glyph count. The browser exposed the actual input as well as the visible proxy. They agreed. Both kits use the CSS alias Meridian Trial and retain the internal JetBrains Mono names.

* **Cascade control.** With the mono family set on `pre` alone (`?face=raw`), the nested `code` used the browser’s monospace rule. All 38 preview glyphs for `Алёна` used system DejaVu Sans Mono. The field used five custom JetBrains Mono glyphs. The current control explicitly inherits the family on `code` to isolate coverage.
* **Coverage.** The current control used five custom glyphs and one system glyph for `Łukasz`, 38 and one in context. Both kits used six and 39 custom glyphs respectively. They also recovered `Đorđe`, `Әлия`, `Айгүл`, `Ηλίας` and held-out `Žofie` and `Bảo`. Composed and decomposed `Алёна` each produced five custom glyphs even in the split control. `Марія` and `Љиљана` stayed intact.
* **Failure and recovery.** Narrowing only the loaded face’s CSS range to ASCII kept `Il1 O0` custom and sent all five Russian glyphs to DejaVu. Reloading the original stylesheet restored the custom face in both kits.
* **Unplanned fallback.** `آلیس` used DejaVu Sans Mono. `王伟` used Noto Sans CJK JP on English and Noto Sans CJK SC with `lang=zh-CN`. No companion was provisioned. Test an Arabic-script companion for joining, bidi order and line fit and a Simplified Chinese companion for regional forms and double-cell alignment with fluent readers before claiming support.

| Font response bodies | Mappings | Initial ASCII | First Cyrillic added | First Greek added |
| --- | ---: | ---: | ---: | ---: |
| Current split | 343 | 15,124 B | 8,184 B | 0 B, fallback |
| Expanded | 702 | 51,840 B | 0 B | 0 B |
| Full | 1,363 | 79,832 B | 0 B | 0 B |

These are cold local WOFF2 body bytes in request order. Stylesheets cost another 573, 966 and 2,342 bytes respectively. HTTP headers, other page assets and cache reuse are outside the measurement. Both exports retain all layout features, so the smaller feature-filtered sizes in [the brief](../references/MERIDIAN.md) do not apply. The [expanded](expanded/report.json) and [full](full/report.json) reports pin the response digests.

## Reading-size review

| Current subsets | Full |
| --- | --- |
| ![Current field and command with a substituted Ł](evidence/current-360-pl.png) | ![Full field and command with a matching Ł](evidence/full-360-pl.png) |
| ![Current dotted zero](evidence/current-360-zero.png) | ![Full slashed zero](evidence/full-360-zero.png) |

The restored Ł has a taller, more even stroke alongside the lowercase letters. The lowercase l bends at the foot, the capital I has two bars and 1 has an angled flag. I prefer the slashed zero here because the original dot is tiny at 14 px. The slash remains visible next to O. This is a visual judgment on one display scale.

At weight 400, the 14.08 px field (normal line height) kept focus, its outline and a height of 42 px. The 14.4 px preview (24.48 px line height) wrapped short samples to two lines on mobile and one on desktop. The 113-character control scrolled to the end inside the input and wrapped to six and two lines in the preview. Box sizes matched across versions. I saw no clipped marks in the reviewed samples.

## Replay the browser check

```sh
# Python with Playwright installed, and chromium on PATH or playwright install chromium
python3 meridian/study.py /tmp/meridian-study
```

The script starts a loopback server, checks [source hashes](sources.sha256), compares response URLs and SHA-256 against disk and uses Chromium’s `CSS.getPlatformFontsForNode` after font readiness. The output directory receives screenshots, TSVs and a detailed `report.json`. Locale trials set document language and direction on the same fixture, with left-to-right code even for Persian. The field width caps at 320 px. Other fields, copy button, translated UI strings and surrounding site are omitted. This evidence covers the fixture on Linux Chromium. Other engines, real phones, native IMEs and creator preference remain unverified.

## Font provenance

Copyright 2020 The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono). [SIL OFL 1.1](OFL.txt), no Reserved Font Names declared. All fonts here remain under that license, which permits modification, embedding and redistribution with the notice and prohibits standalone sale. The source notice is beside the controls and copied into each kit.

* [JetBrains Mono v2.304](https://github.com/JetBrains/JetBrainsMono/tree/cd5227bd1f61dff3bbd6c814ceaf7ffd95e947d9) supplied `fonts/variable/JetBrainsMono[wght].ttf` as `base.ttf` and `OFL.txt`, both byte-for-byte. Glyphry restricts weight to 400–600, selects mappings and encodes WOFF2. No new drawings.
* [Meridian’s published files](https://github.com/getmeridian/meridian/tree/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website/public/fonts) supplied the unmodified `jetbrains-mono-{latin,cyrillic}.woff2` controls, renamed by dropping the prefix. Both retain the same author and license metadata. The local control declares the published ranges. The fixture independently models the display-name field and command preview at that revision.
