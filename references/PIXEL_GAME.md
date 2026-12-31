# A pixel font a player can use

> Make a cheerful pixel font for my game. English and Russian players can name their characters. Keep the score steady. I want to redraw details myself.

> Now make zero easier to tell from O. I changed the exclamation mark yesterday. Keep my drawing and the spacing.

These are the requests behind [C6 and C5](../PLAN.md#current-sequence). A good result is a pair of working, editable examples another creator can build through the Glyphry CLI. Show both in the same small local game interface. A reviewer should be able to type a name, change the score and see why the design works. The agent chooses the art direction, tools, target and implementation.

## Two independent starting points

**Draw from a blank grid.** Give the game an original voice across capitals, lowercase, numbers and punctuation. Show a characteristic detail that survives at play size in both scripts. The [timer](MERIDIAN.md#a-second-different-test) is a useful small study. The finished face should handle names the artist never saw. Keep the editable artwork independent of the licensed example.

**Adapt a real face.** Repair the pinned Pixelify Sans at Regular 400. Give the derivative its own name, record the source, preserve existing artwork and metrics, and carry the [applicable notices](REUSE.md) into the kit. Explain the choice of shapes for the two missing letters. A static Regular is sufficient. The input's other weights remain outside that claim.

**Compose where useful.** Either design can share stems, corners, metrics or other construction rules. Show where sharing helps, and how an artist can override one glyph. A construction that changes several drawings is worth testing against a protected neighbor. The examples can use different internal representations.

## What the player sees

| Question | Evidence that would convince a reviewer |
|---|---|
| Does a new name stay in character? | Exercise the game alphabet, fresh names, `Олег и Паша`, `Алёна` and its decomposed spelling (`е` + U+0308). Check the actual selected face, shaping and unchanged text. A Latin O substituted in the string would break copy and search. |
| Does it read at play size? | Compare at native scale and 2×. Inspect `Ж`, `ё`, `й`, `Щ`, `O0О`, `1Il`, punctuation and long labels. Check clipping, accents and crowding. Record the renderer and effective size. [Pixel rendering notes](README.md#when-a-pixel-font-looks-blurry) cover Godot. A browser trial supports a browser claim. |
| Is the score usable? | Try `111111`, `000000`, `888888` and `105080` in the same field. Check both visible edges and alignment as digits change. For the original face, design stable figures. Pixelify has [unequal advances](README.md#a-passing-alphabet-can-still-overflow-the-scoreboard). Use a layout solution for the repair or demonstrate a separate opt-in variation. |
| Does the tool know its limits? | Test the unmodified font and a deliberately damaged export. Show which input, output or renderer lost the letter. `Әлия` probes beyond the Russian alphabet. Report a gap or a deliberate companion when needed. |
| Can someone use it tomorrow? | Include TTFs, editable inputs, source and rights records, metadata, checks and the shortest build and integration instructions. Replay in a clean directory without a model. A second creator should be able to change text or artwork without changing Glyphry code. |

For this game, the minimum direct repertoire is 52 English letters, 66 Russian letters including Ё and ё, ten digits, space, `!`, `:` and `-`. Other projects choose their own. A successful trial covers this brief only.

## Revision and transfer

After a human-style edit to `!`, reopen the project and revise `0`. Compare against the hand-edited baseline, including the protected exclamation mark, advances and unrelated drawings. Try a competing edit to the same zero. A useful conflict leaves the last good work recoverable. This is [C5](../PLAN.md#current-sequence), independently assessable once a kit exists.

A fresh agent with only the brief, project and public instructions is a strong test. Where the agent has to infer missing information, improve the product or its instructions and repeat. The [Meridian trial](MERIDIAN.md) challenges the same diagnosis in a different setting, where the source already has the lost character. Keep results and open questions in the [plan](../PLAN.md#how-this-plan-stays-useful).

## Independent reference measurements

The [upstream variable file](https://github.com/googlefonts/Pixelify-Sans/blob/39df74aba80df8157546034b878e8be1eb565ced/fonts/variable/PixelifySans%5Bwght%5D.ttf) has 574 Unicode mappings. The missing Russian capitals are **О (U+041E)** and **П (U+041F)**. In a local Chromium 158 test on Linux, Liberation Sans drew two glyphs in `Олег и Паша`, while Pixelify Sans drew the other nine. `Алёна` stayed entirely in Pixelify Sans.

A separate FontTools experiment at weight 400 copied the Latin O outline to a Cyrillic mapping and constructed П using the lowercase п and capital Н as references. Chromium used that derivative for all eleven glyphs. The Ә in `Әлия` still fell back. Glyphry now [reproduces both observations](../arcade/proof/) in Chromium 156 on Linux with the [Port Picnic repair](../arcade/port/). Fallback family names can vary by system.

Use the [selective checkout](SOURCES.md#clone-only-what-you-need) with `googlefonts/Pixelify-Sans` if the pinned source is useful. From the repository root, check that input independently.

```sh
base='../glyphry-refs/googlefonts/Pixelify-Sans/39df74aba80d/fonts/variable/PixelifySans[wght].ttf'
uv run --locked python qa/pixel_game.py --pixelify "$base"
```

For built candidates, substitute the paths to the real exports.

```sh
uv run --locked python qa/pixel_game.py path/to/original.ttf
uv run --locked python qa/pixel_game.py --pixelify "$base" path/to/repair.ttf
```

The [independent probe](../qa/pixel_game.py) checks direct mappings, basic ink bounds and positive advances. With the pinned source it also compares default-instance outline commands and horizontal metrics for every existing mapping. That comparison is intentionally strict for this two-letter repair. Equivalent contours with a different point order can differ. These checks cannot judge legibility, originality, permissions, actual fallback or visual quality. No upstream checkout is required for the [synthetic tests](../tests/test_pixel_game.py).
