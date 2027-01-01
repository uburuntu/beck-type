# Glyphry field guide

Choose the question blocking the next change. Read the relevant chapter, check the actual font and save one positive example and one nearby control. [Source checkouts](SOURCES.md) gives pinned repositories and a selective clone command. [Reuse](REUSE.md) covers rights and attribution.

## When names appear in a different typeface

The [game trial](PIXEL_GAME.md) shows two letters missing from a licensed basis. The [Meridian measurements and browser test](MERIDIAN.md) show how a web export can lose letters that exist upstream. Check where the character was lost. Compare the original source, compiled file, web subset, CSS range, selected font and final rendering. Repair the earliest wrong step. A narrower export can be the whole problem.

Use [Glyphsets](https://github.com/googlefonts/glyphsets) for design repertoires and [Shaperglot](https://github.com/googlefonts/shaperglot) or [Hyperglot](https://github.com/rosettatype/hyperglot) for language-specific probes. Run broad discovery on available data. Test actual strings, names and combining sequences in the target. Report what each test covers.

## Two open books

- **[Design With FontForge](https://github.com/fontforge/designwithfontforge.com/tree/7f7c2fd3c9b1c1675a642e3bab8db050035aaa6c/en-US)** by the FontForge community. Begin with [Trusting Your Eyes](https://github.com/fontforge/designwithfontforge.com/blob/7f7c2fd3c9b1c1675a642e3bab8db050035aaa6c/en-US/Trusting_Your_Eyes.md) and [Spacing, Metrics and Kerning](https://github.com/fontforge/designwithfontforge.com/blob/7f7c2fd3c9b1c1675a642e3bab8db050035aaa6c/en-US/Spacing_Metrics_and_Kerning.md). Compare a word at its final size before correcting individual pairs. Inspect the spaces inside letters as well as the gaps between them.
- **[Fonts and Layout for Global Scripts](https://simoncozens.github.io/fonts-and-layout/)** by Simon Cozens. Use [Unicode](https://simoncozens.github.io/fonts-and-layout/unicode.html) for missing characters, [substitution and positioning](https://simoncozens.github.io/fonts-and-layout/features-2.html) for contextual behavior and [layout](https://simoncozens.github.io/fonts-and-layout/layout.html) for interactions with the consuming app. Turn the smallest surprising sequence into a shaping test.

## When the brief is about style

A term like “playful” gives a direction. Translate it into a few editable decisions such as a broad bowl, stepped corners and a raised terminal. Compare a short screen of text against a neutral control. If the distinguishing detail disappears at use size, simplify the shape. Let the creator judge the mood.

For spacing try `nnonoo`, `HOHO`, `AVATAR` and the project’s longest label. Set sidebearings before kerning individual pairs. For a score try `000000`, `111111`, `888888` and a changing timer. A fixed advance guarantees a fixed pen step. The visible gaps can still look uneven. See [Spacing](https://glyphsapp.com/learn/spacing).

Before writing an optical spacing algorithm, compare [FontForge Auto Width](https://fontforge.org/docs/ui/dialogs/autowidth.html), [CounterSpace](https://github.com/simoncozens/CounterSpace) and [HT Letterspacer](https://github.com/huertatipografica/HTLetterspacer). Pick a practical baseline for the [same drawings and unseen words](../qa/TYPE-DESIGN.md#optical-spacing). Compare where each approach puts too much or too little space, how much hand correction remains and which decisions survive a revision. Treat these as research leads. [Check terms and record provenance](REUSE.md) before bringing code into Glyphry.

## A passing alphabet can still overflow the scoreboard

The [Pixelify Sans reference](https://github.com/googlefonts/Pixelify-Sans/tree/39df74aba80df8157546034b878e8be1eb565ced) draws `PLAY`, `ИГРАТЬ`, `СЧЁТ` and `O0` without a missing glyph in this probe. At the default weight of 400, a six-digit field with a **proposed** budget of 48 px at 16 px/em gives a different result.

| Text | Advance in font units | Advance at 16 px/em | Within budget |
|---|---:|---:|---|
| `111111` | 2,424 | 38.784 px | Yes |
| `105080` | 3,334 | 53.344 px | No |
| `000000` or `888888` | 3,516 | 56.256 px | No |

Reproduce with [HarfBuzz](https://harfbuzz.github.io/harfbuzz-hb-shape.html) on `fonts/variable/PixelifySans[wght].ttf` in the [pinned checkout](SOURCES.md). The measured file has SHA-256 `9ba86cd010a4de309d263ceff8e8044092c9db7efda869620cb9ff1c4389e8a5`. With HarfBuzz 10.2.0, shape each string separately with default features and a scale of 1,000 units per em. Sum horizontal advances and multiply by 16/1,000. Enabling `tnum` produced the same widths. This file has no `tnum` feature.

These are pen advances before rasterization and engine rounding. Check ink bounds, clipping and the actual control separately. If the score field is fixed, try a narrower digit design or choose another basis. If the field can grow, changing the layout might preserve the design with less work. Keep that choice explicit.

## When a pixel font looks blurry

1. Start with an integer design grid. At 1,024 units per em, a 64-unit cell covers one device pixel at 16 pixels per em with an aligned origin and no further scaling. This says nothing about cap height. Check the baseline, advance and sidebearings against the grid. See [Making a pixel font](https://glyphsapp.com/learn/pixelfont).
2. Inspect the compiled glyph at its native scale and 2×. Check counters, diagonal joins, single-pixel gaps, accents and descenders. Try one fractional scale to expose sensitivity. Record the actual effective scale.
3. Check the importing application. In [Godot’s font guide](https://docs.godotengine.org/en/stable/tutorials/ui/gui_using_fonts.html), see “Pixel art” and “Subpixel positioning”. Try nearest filtering, integer positioning and disabled subpixel positioning for a dynamic pixel-style vector font. Record local import settings. Avoid changing a whole game’s rendering settings to fix one label.
4. Separate design from export. Compare the source grid, rasterized TTF and engine screenshot at the same size. A mismatch between the first two implicates generation or rasterization. A difference only in the engine warrants checking import settings, font selection and viewport scaling.

## When a change reaches too far

An encoded character, an outline component and a stylistic alternate can have different sets of dependants. In the [pinned IBM Plex Mono Regular](../vendor/plexmono/IBMPlexMono-Regular.ttf), inspect Latin `a` (U+0061), Cyrillic `а` (U+0430), `á`, `ǎ` and `ą`. The caron form uses the base component but stays unchanged under `ss01`. The ogonek form has its own outline and changes under that feature.

Reproduce this with the collection’s Python environment from the repository root. The example inspects direct components and actual single-character shaping with both feature values. It does not modify the file.

```sh
uv run --locked python - <<'PY'
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

path = Path("vendor/plexmono/IBMPlexMono-Regular.ttf")
font = TTFont(path)
face = hb.Font(hb.Face(path.read_bytes()))
cmap = font.getBestCmap()

def shaped(text, enabled):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf, {"ss01": enabled})
    return [font.getGlyphName(info.codepoint) for info in buf.glyph_infos]

for char in "aаáǎą":
    name = cmap[ord(char)]
    components = font["glyf"][name].getComponentNames(font["glyf"])
    print(f"U+{ord(char):04X}", name, components, shaped(char, False), shaped(char, True))
PY
```

Before applying an edit, map transitive dependencies and compare the requested words and scripts. For example, test `Málaga` and `мама` separately. A design request may preserve one and change the other. Check precomposed and decomposed input, such as `ё` and `е` plus U+0308. A language claim requires more evidence than the presence of each code point. See [HarfBuzz shaping](https://harfbuzz.github.io/shaping-concepts.html) and [Hyperglot](https://github.com/rosettatype/hyperglot).

## When deciding whether to deliver

| Question | Inspect | Evidence to keep |
|---|---|---|
| Does the intended font load? | [OpenType tables](https://learn.microsoft.com/en-us/typography/opentype/spec/otff), [names](https://learn.microsoft.com/en-us/typography/opentype/spec/name), [OS/2](https://learn.microsoft.com/en-us/typography/opentype/spec/os2) | Reopened files, names in the target menu, version, style linking and font selection without fallback |
| Does the text work? | [Maintainer checks](../toolkit/beck_cli/README.md#write-the-contract) | Coverage, shaped sequences, advances, offsets and control strings in each promised format |
| What did an independent tool find? | [Google Fonts QA guide](https://googlefonts.github.io/gf-guide/qa) | Tool version and profile, failures, warnings, skipped checks and tool errors reported separately |
| Is the change worth keeping? | [Visual review](../DESIGN.md) and the actual target surface | Matched before/after views, the reviewer’s decision and any remaining limitations |
| Can someone revise it safely? | [Reproducible release](../README.md#package-a-reproducible-release) and [reuse checklist](REUSE.md) | Reopen the editable input, change one form, compare controls and rebuild using the recorded inputs |

Keep real project strings, screenshots and unreleased art local unless their owner requests sharing. Use synthetic examples for public evidence.
