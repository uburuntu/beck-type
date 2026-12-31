# Moon Café · Toovo

[![A fox, a hare and a bear order hot drinks at a snowy mountain café. Each cup takes two flavors.](desktop.png)](desktop.png)

## Play a shift

From the repository root with [Glyphry installed](../../README.md#develop-glyphry),
choose a new directory and run

```sh
python3 -B arcade/cafe/build.py Winter
```

Open **Winter/Moon-Cafe.html** offline. Follow one guest’s order from
left to right. Tap the jars or press **1** through **6**. The last tap
serves the drink. Start the next drink with the flavor you just used to
earn a second star. For a five-star opener try milk → berry, berry → cocoa,
then cocoa → mint. Each new table has a single five-star route.

- **Cozy shift** gives you three tables and all the time you need. Aim for 15.
- **[60s rush](rush.png)** keeps the customers coming for one minute.
- **Backspace** undoes the last ingredient or cup while the guests are
  seated. **Esc** pauses or resumes. **?** opens the rules and motion control.
- Switch between English and Russian at any time. On a
  [phone](portrait.png), swipe through the rules or tab to Resume.

This is a silent game. It remembers a best score per mode when browser
storage is available. Toovo draws the sign, clock and score. The captions
and controls use the system font.

## Follow the lettering from the window to the receipt

[![A green brass-trimmed cash register and receipt showing the same brew time and a full set of star-cut figures.](register.png)](register.png)

Open **Winter/Register.html**. Enter **0100** and start the timer.
Watch both readouts roll over to **00:59**. The 64 px clock and the
36 px receipt each keep a steady width.

The [build](build.py) replays two agent trials and keeps both projects editable.

1. The [original café sign](../../outlines/toovo/) shares a T between
   scripts. The illustrator separated Cyrillic Т to draw a [snowflake and an
   icicle](winter.svg). The icicle closed the gap to О to 15.29 units.
   Changing just ТО from −89 to −54 opened it to 46.20. The two intended
   round joins stayed intact. See **Winter/winter.svg** and **Winter/Sign/**.
2. The next artist drew [ten figures and a colon](digits/). In the first
   attempt they needed a scratch project and manually edited two manifests.
   The replay uses one proposal against the approved winter sign. Each
   digit advances 650 units, the colon 300. The slashed zero and the
   letter O have separate drawings. The preview, applied **Winter/Toovo/**
   and clean rebuild match the manually staged font byte for byte.

Try a shorter proposal on the preserved sign. Keep the colon proportional.

```sh
d=arcade/cafe/digits
glyphry propose Winter/Sign --add 1 "$d/1.svg" --add 7 "$d/7.svg" --add : "$d/colon.svg" --tabular 17 > mini.patch
glyphry preview Winter/Sign mini.patch "17:11" timer.svg
glyphry preview Winter/Sign mini.patch --fonts Mini
```

**Winter/Studio.html** opens the full batch. Pick a locked pair to inspect
its gap. On the second label, tighten **T:** to move the digits. The guard
blocks download until you reset that change. A saved patch belongs to
**Winter/Sign/**. The full proposal has already been applied to **Winter/Toovo/**.

## Return for one change

[![16 px receipt and timer crops enlarged to show two different drawings of 1 beside 7](summit/pixel-view.png)](summit/pixel-view.png)

The returning artist wanted a clearer difference between 1 and 7 on a
crowded receipt. The [new 1](summit/summit.svg) has a steeper flag and a
firmer foot. At 16 px its star shrinks to a pinprick. The same cutout
is easier to see at 36 px. Try both drawings before choosing.

```sh
python3 arcade/cafe/summit/replay.py Winter Summit
```

Open **Summit/proof.html**, pick **17:17** and switch between Before
and After. **Summit/Moon-Cafe.html** uses the new figure in the game.
The original kit remains unchanged. In the optional 64 px stress view
on a narrow phone, the serial splits into two lines to keep all ten digits
visible. The regular receipt uses one line.

## Repeat the checks

Both builds accept `--binary PATH`. For the browser checks put `glyphry`
on PATH and install Python Playwright with Chromium. Use a new directory
for each replay.

```sh
python3 -B arcade/cafe/check.py Winter
python3 arcade/cafe/test_game.py Winter/Moon-Cafe.html
python3 arcade/cafe/summit/replay.py Winter SecondPass --browser
python3 arcade/cafe/test_game.py SecondPass/Moon-Cafe.html
```

The [register checks](check.py) reopen the original glyphs, widths,
line metrics and eight kerning adjustments. **TOOVO** and **ТООВО**
keep their winter widths of 3,507 and 3,557 units. All 121 digit and
colon pairs clear a 32-unit minimum. The closest pair is **44** at
34.83 units. Chromium measured all 6,000 valid times and checked the
positions of individual characters in eleven examples.

The [second pass](summit/check.py) compares 36 shaped labels and
3,000 element measurements across three emulated screens. The [game
checks](test_game.py) exercise both languages, both modes, 11 viewport
sizes and 100 generated tables. An independent agent playthrough found
an Escape key that closed the pause sheet as it opened and a landscape
Help view that skipped the first instruction. Both have regression checks.

These are agent trials and offline Chromium observations on Linux. No
human recognition study, physical device or screen reader test was run.
Keep the kit private until the owner confirms
[distribution rights](../../outlines/toovo/project/RIGHTS.txt).
