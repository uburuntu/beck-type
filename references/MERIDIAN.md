# Meridian trial · names people actually type

**Request.** “Give my site a distinctive monospaced face. When someone types their name in another language, keep it looking like the rest of the interface.”

Use the title field and live text preview in [Meridian](https://github.com/getmeridian/meridian/tree/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website). Test a local copy or a minimal equivalent. Keep the site untouched. The same problem appears when a player names a character in a game with an English UI.

## A measured baseline

The [field and preview](https://github.com/getmeridian/meridian/blob/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website/src/components/CommandBuilder.astro) use the site's [mono stack](https://github.com/getmeridian/meridian/blob/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website/src/styles/tokens.css). Its [font declarations](https://github.com/getmeridian/meridian/blob/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website/src/styles/fonts.css) restrict the [WOFF2 assets](https://github.com/getmeridian/meridian/tree/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/website/public/fonts) by Unicode range. The [subset builder](https://github.com/getmeridian/meridian/blob/2b50071b4c0b2b7999c36189ebac83a830ab5f3e/scripts/subset_fonts.py) identifies JetBrains Mono v2.304 as the source.

FontTools found 245 mapped code points in the Latin asset and 98 in the Cyrillic asset. Together they contain the entire modern Russian alphabet, including both cases of ё. The issue to investigate is what happens when a name goes beyond the shipped subsets. This is an audit of files and CSS. The actual fallback font depends on the renderer and device.

| Synthetic text | Missing from existing mono subsets | Result in the expanded candidate |
|---|---|---|
| `Алёна`, `Марія`, `Љиљана` | None | All three shaped without missing glyphs |
| `Đorđe` | Đ, đ | Both restored |
| `Łukasz` | Ł | Restored |
| `Әлия`, `Айгүл` | Ә, ү | Both restored |
| `Ηλίας` | Η, λ, ί, α, ς | All restored |
| `آلیس`, `王伟` | Arabic-script and Han letters | Still absent in the upstream face. Plan and verify a suitable companion for each requested script. |

### What a different export buys

A local probe used [the tagged variable TTF](https://github.com/JetBrains/JetBrainsMono/tree/cd5227bd1f61dff3bbd6c814ceaf7ffd95e947d9/fonts/variable), SHA-256 `662a196d58f1183bf2d77428b6d5283fe3f45161ab021bea4036bc98e5cac016`. The site builder fetches a release archive. Compare the inputs before expecting identical binaries. With FontTools 4.57.0, restrict weight to 400–600, save and reload the variable font, retain the builder's code features, all name IDs and languages and the missing-glyph outline. Add the OpenType `zero` feature for the two new designs. Count the best Unicode cmap after reopening each WOFF2.

| Export | Mapped code points | WOFF2 bytes |
|---|---:|---:|
| Published Latin and Cyrillic files together | 343 | 23,308 |
| Local rebuild of those ranges as one file, original feature list | 343 | 19,748 |
| Expanded ranges in one file with `zero` | 702 | 29,608 |
| All source mappings in one file with `zero` | 1,363 | 58,272 |

The expanded design unions the existing ranges with U+0100–024F, U+0370–052F and U+1E00–1FFF, intersected with upstream mappings. This is a comparison of file sizes, not page transfer cost. The split site can load Latin alone. Measure the common page and first use of a new script separately. Consider a lazily loaded additional face or one complete asset for the input surface. Check marks, shaping and consistency across file boundaries. Generate CSS from the delivered coverage so it cannot hide the extra characters.

After decoding the expanded WOFF2, HarfBuzz 10.2.0 at the default weight produced the same glyphs and positions for `Алёна` and `Але\u0308на` (Cyrillic е plus combining diaeresis). Switching `zero` on changed the zero glyph in `O0` while preserving both advances at 600 units each. The missing glyphs for Persian and Chinese are useful negative controls. Do not infer language-wide support from these examples.

## Acceptance test in a real browser

1. Open a local page. Use the visible display name field (`#builder-displayName`) and preview (`#builder-cmd`). Try names on the English page as well as the matching locale. Use synthetic input only. Inspect text without executing any previewed command.
2. Test the current files, then apply the candidate and its CSS only to those elements. Cover representative mobile and desktop widths. Match the real font weight, line height, direction and size. Verify text fidelity, expected wrapping, input scrolling, focus, clipping and a reload. Compare with the previous state at the same viewport.
3. After the text appears and `document.fonts.ready` resolves, inspect the actual fonts used by a visible text node. In Chromium use a Playwright CDP session with `DOM.enable`, `CSS.enable`, `DOM.getDocument`, `DOM.querySelector` and [CSS.getPlatformFontsForNode](https://chromedevtools.github.io/devtools-protocol/tot/CSS/#method-getPlatformFontsForNode). Record family, PostScript name, custom-font flag and glyph count against the intended faces. Check the response URLs and digests as well. A locally installed copy can conceal a failed web font.
4. The protocol reports usage per font for child text nodes. A field value may require a visible mirror with identical computed typography. Label it as a proxy and inspect the actual field visually. Test whole names in isolation as well as in the preview. Avoid splitting joining sequences or combining marks. [FontFaceSet.check](https://developer.mozilla.org/en-US/docs/Web/API/FontFaceSet/check) alone cannot prove coverage.
5. Intentionally remove the Cyrillic face or narrow [unicode-range](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@font-face/unicode-range) while leaving the underlying font intact. The test must report unexpected substitution on Russian input while Latin controls pass. Restore the font and confirm recovery. Distinguish a deliberate companion from unplanned system fallback.
6. Show one stylistic choice at reading size. For instance, compare lowercase l, capital I and digit 1 in the preview and explain the choice. Record any changes to appearance, dimensions or legibility.

## A later revision

[Milestone C5](../PLAN.md#current-sequence) tests a separate request after a usable kit exists. Save a manual edit to the exclamation mark, reopen the project and make the zero distinctive without changing the remaining glyphs, widths or the user's edit. Show the before/after names at reading size. Keep a record of what actually ran and which other platforms remain unverified.

## A second, different test

On a local mock of the [LITUK practice experience](https://lituk.org/practice/), try a compact set of original numerals and a colon. Compare equal-length timers such as `44:44` and `11:11`, then `8:08` and `0:00`. At `10:00` → `9:59`, the digit count changes. Check the right edge, colon and neighboring content for unintended movement. Keep the reading face unchanged. Test light and dark backgrounds at mobile size. This checks whether the same intent and revision workflow can handle original drawings and a different set of constraints.
