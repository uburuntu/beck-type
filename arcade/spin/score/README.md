# Midnight Sprint

[![Five choices for the zero in Spin Star’s high score](card.png)](card.html.in)

Can you tell the digit from both letters in **O0О**? Open the card offline,
tap a zero or press ← and →. Check the 20 px and 16 px scores too. The
artist preferred **Fine slash**. The dot shrinks to a speck, the lightning
bolt fills the counter and the first slash leaves little room for the
shadow. The final cut opens each side of the slash by 25 font units.

Run from the repository root with [Glyphry](../../../README.md#develop-glyphry)
on your PATH, or pass `--binary path/to/glyphry`. Choose a new HTML filename.

```sh
python3 arcade/spin/score/build.py Midnight-Sprint.html
python3 arcade/spin/score/check.py Midnight-Sprint.html --screenshots shots
```

The [build](build.py) copies the [Spin Star source](../../../outlines/spin/project/),
applies the [dance game’s kick](../../../outlines/spin/kick.svg) and copies
in a [hand-edited exclamation point](bang.svg). Look for two clipped corners
on its dot. All five fonts start with these details. Only the zero varies.

The first three alternatives use `glyphry propose DIR --detach 0 NEW.svg`
on the shared drawing for Latin O, Cyrillic О and zero. The build accepts
[Slash](slash.svg), then refines the independent digit with an ordinary
`glyphry propose DIR 0 fine.svg`. Both letters still share their drawing.

Each preview keeps the other 20 characters, every original advance and
the positioning of all 441 ordered pairs, including spaces. The build checks
clearance in both titles and the score. Both accepted fonts must match their
previews byte for byte after installation and a fresh export. The preexisting
SVGs must also survive both edits intact.

The optional [replay](check.py) uses Python Playwright and offline Chromium.
It checks five distinct zero images, identical title pixels, taps and keys
at six widths down to 320 px. The card, pixel art and zero designs came
from an agent trial. Keep this proof private. The HTML embeds all five
TTFs and the [draft notice](../../../outlines/spin/project/RIGHTS.txt).
