# Spin Star

[![The cat hits the fifth move under two VOLT! titles](dance.png)](game.html.in)

Run from the repository root with [Glyphry](../../README.md#develop-glyphry)
on your PATH. The build uses a temporary copy of the lettering.

```sh
python3 arcade/spin/build.py Spin-Star.html --proofs fits
```

Open the HTML offline. Tap the pad matching the first arrow, or use the
arrow keys. Each of the 24 steps earns 10,000 points. Get the next step
within 1.1 seconds for another 5,000. A miss breaks the combo and lights
up the right pad. Take as long as you like. Everyone gets the portrait.

**P** or **Escape** pauses and resumes. **R** restarts. Switch languages
or turn down motion at the top of the screen. This game is silent.

[Russian phone layout](phone-ru.png) · [Victory portrait](clear-ru.png)

## The high score

[Midnight Sprint](score/) compares five zeros. The first shares artwork
with both O forms. The last keeps the original letters and cuts a fine
staircase through the digit. Try the arrows to switch at actual size.

## Which T fits?

The original artist drew a little shoe on the T. Extending it equally
in both directions joined it to the previous letter in two languages.
The [second artist](../../outlines/spin/) kept the kick on the right.
Both proposals passed the same checks for advances and line spacing.

[![Two unexpected contacts with identical advances and a fixed score](../../outlines/spin/contact.svg)](../../outlines/spin/clear.svg)

[Build](build.py) checks both proposals, their shaped labels, the score
and the other 19 mappings. It verifies the accepted preview against a
fresh export. The title, score and combo use Spin Star. Supporting text
uses system fonts. The original drawings, game and reward were made in
agent trials. Keep the [draft notice](../../outlines/spin/project/RIGHTS.txt)
with the font. Release terms still need owner confirmation.

[Play through the game](check.py) with Python Playwright and Chromium.

```sh
python3 arcade/spin/check.py Spin-Star.html --screenshots shots
```

The replay checks both languages, keyboard and tap controls, paused
time, a missed beat, focus on resume and retry, reduced motion and
11 viewport sizes down to 320 × 480. The two runs finish at 355000
and 345000. These are browser checks on Linux.
