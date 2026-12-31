# Port Picnic Regular

A two-letter repair for the English and Russian game. The released drawing
is a static 400. Use the supplied PortPicnic.ttf and keep OFL.txt beside it.
Use fixed slots for a changing score because the original digits vary in width.

## What changed

* **О U+041E** takes the exact Latin O drawing, including its stepped corners,
  and its 586-unit advance. It has its own glyph and Unicode mapping. Input,
  copy and search retain the Cyrillic text.
* **П U+041F** grows the straight-sided lowercase п up to the height of Н.
  Its stems span 60–161 and 423–525 units, its roof sits at 631 with
  a 101-unit bar, and its feet sit at −12. It borrows Н's horizontal metrics.

In a FreeType proof at 18 and 36 px, the new capitals sit comfortably next
to Н and п in “Олег и Паша”. The inherited zero and both O forms have
identical outlines and widths. Avoid this face for mixed alphanumeric codes.
The repair adds no new kerning pairs or other weights. Ә remains missing.

## Replay from the repository root

```sh
uv run --locked cargo run --locked -- build arcade/port
uv run --locked python qa/pixel_game.py --pixelify arcade/port/base.ttf arcade/port/PortPicnic.ttf
```

The independent probe checks all 132 game characters and compares outlines
and horizontal metrics for all 574 upstream mappings. The result has 576
mappings. Edit [additions.json](additions.json) to change either addition.
Each entry specifies a missing character and either a copy donor or a
metrics donor plus one clockwise polygon in 1000-unit, y-up coordinates.
Keep the leftmost x at the donor's left bearing. For example, moving both
inner roof points down ten units thickens the new П without touching п.

Every added character is checked, including those outside the project's
required set. Copy a donor with an outline for a visible character.
Whitespace stays blank. A space can supply metrics for a drawing. A spacing
character needs a positive advance. Nonspacing and enclosing marks can
keep a zero advance. Check mark placement in a proof because this recipe
leaves positioning rules unchanged. [Forest Express](../stress/) adds
18 explicit stress placements in a separate editable copy.

## Credits and terms

Copyright 2021 The Pixelify Sans Project Authors (https://github.com/eifetx/Pixelify-Sans).
Original designer Stefie Justprince. Glyphry freezes the default instance,
adds the two capitals and renames the result. The source and modified
font software, including the two-letter artwork, remain under the
[SIL Open Font License 1.1](OFL.txt). No Reserved Font Names are declared.
The original trademark notice stays in the font alongside the source
copyright, designer and license records. Include the complete notice with
desktop, game and web copies. The font may be bundled with a game and
cannot be sold by itself.

The following files are unchanged from
[googlefonts/Pixelify-Sans at 39df74aba80df8157546034b878e8be1eb565ced](https://github.com/googlefonts/Pixelify-Sans/tree/39df74aba80df8157546034b878e8be1eb565ced).

| Upstream | Here | SHA-256 |
|---|---|---|
| `fonts/variable/PixelifySans[wght].ttf` | base.ttf | `9ba86cd010a4de309d263ceff8e8044092c9db7efda869620cb9ff1c4389e8a5` |
| OFL.txt | OFL.txt | `b66ba46f511a851ab09998b5a5a9fdbb102545a3864cb993095e1745996873a7` |

## Deterministic table layout

With identical FontTools versions, installing uharfbuzz changed the
packing of GPOS and GSUB. That also changed the head checksum. The
repair explicitly selects the FontTools serializer to keep TTF bytes
identical in both environments. The web path selects the pinned HarfBuzz
repacker. [CI](../../.github/workflows/glyphry.yml) replays the repair
before and after installing the extra dependencies.
