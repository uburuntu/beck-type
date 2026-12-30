# Reading a Cyrillic coverage report

Use `missing` to make a drawing list. A gap includes its character, Unicode
code point, Unicode name and reason. `unmapped` means there is no usable
mapping in the preferred Unicode cmap. `notdef` means glyph zero or
`.notdef`. Some cmap readers drop glyph-zero entries during decoding, so
those entries can appear as `unmapped`. `blank` means zero signed outline
area after expanding components. Opposite contours can cancel. Check the
drawing before replacing it.

## What counts

Each profile counts uppercase and lowercase separately. The alphabets in
[repertoire.py](repertoire.py) were checked against the main exemplar
characters in Unicode CLDR 47. The links below point to that fixed release.
The CLI uses the local lists and Python's Unicode names and normalization.

| Profile | Required | Examples to inspect | CLDR source |
| --- | ---: | --- | --- |
| `ru` Russian | 66 | Ёё Йй Ъъ Ыы | [ru.xml](https://github.com/unicode-org/cldr/blob/release-47/common/main/ru.xml) |
| `uk` Ukrainian | 66 | Ґґ Єє Іі Її | [uk.xml](https://github.com/unicode-org/cldr/blob/release-47/common/main/uk.xml) |
| `be` Belarusian | 64 | Ёё Іі Ўў | [be.xml](https://github.com/unicode-org/cldr/blob/release-47/common/main/be.xml) |
| `bg` Bulgarian | 60 | Йй Щщ Ъъ Ьь | [bg.xml](https://github.com/unicode-org/cldr/blob/release-47/common/main/bg.xml) |
| `sr-Cyrl` Serbian Cyrillic | 60 | Ђђ Јј Љљ Њњ Ћћ Џџ | [sr.xml](https://github.com/unicode-org/cldr/blob/release-47/common/main/sr.xml) |

Belarusian дж and дз use their constituent letters. The Ukrainian modifier
apostrophe U+02BC from the main exemplars is checked separately. Selected
apostrophes, stress marks, Bulgarian Ѝ/ѝ and components of decomposed
spellings appear in `review.optional`. Gaps there appear in
`review.optional_missing` and do not change the alphabet count.
Optional here means outside the score. A reader may need those characters.

`complete` only means every required letter maps to a nonzero glyph with
nonzero signed area at default axes. A repeated box can pass. A font that
relies on composition may show a gap even when a particular shaper draws
the text. The check excludes punctuation inventories, historical spelling,
bitmap and color layers, and other writing systems.

## Check the reading experience

1. Compare `review.sample` and `review.control` in a target application with
   fallback disabled. Verify spacing, clipping, stroke weight and contrast.
2. Compare each precomposed letter and its decomposed spelling from
   `review.decompositions`. The two dots of ї should survive. Belarusian
   Й uses И and a combining breve when decomposed, although И is outside
   the Belarusian alphabet.
3. Test localized forms in upright and italic with a reader. For a design
   intended to switch Bulgarian shapes through OpenType `locl`, these
   project cases compare the same letters under two language tags.

```json
[
  {"id":"bg-local","text":"бгдпт","language":"bg","feature":"locl","expect":"change"},
  {"id":"ru-control","text":"бгдпт","language":"ru","feature":"locl","expect":"same"}
]
```

The repository's Source Sans 3 Roman passes these two cases. Inter Roman
also covers the Bulgarian alphabet, but the same Bulgarian probe found
no change. A font can already have the intended shapes by default.
Choose expectations from the design and inspect the rendered result.

## Read the normalization report

`inspect --language uk` checks both direct letters and canonical spellings. A project can enforce them independently with `"checks": {"languages": ["uk"], "normalization": ["uk"]}`. The second check shapes every required letter with a canonical decomposition in both forms. It compares glyphs, advances and offsets. Cluster indices can legitimately differ between input strings. A zero glyph in either result fails. A passing pair with an unmapped standalone mark appears in `composed_without_direct_marks`. That result applies to the sampled pair only. Standalone marks and arbitrary combinations need their own tests.
