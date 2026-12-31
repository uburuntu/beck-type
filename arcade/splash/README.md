# SPLASH! / ПЛЮХ!

[![A purple narwhal surfaces with a duck on its head under a pink Splash! wordmark](home-desktop.png)](home-desktop.png)

[On a phone](opening-phone-ru.png) · [A later puzzle](level-6.png) · [Draw the title](../../outlines/splash/)

A private, silent game for desktop and phone. Open the built HTML in a modern browser. The game works offline. The English and Russian titles, highlights, medals and shooting star use real text from the bundled Splish Splash face. Instructions and counters use system fonts.

## Play

Free every duck before you run out of shots. A golden ring shows which bubbles the dotted path will pop. One shot can rescue several ducks. Bounce off the side walls and starfish, or aim through a purple shell to come out of its twin in the same direction.

Drag and release to shoot. Tap or click for a direct shot. Drag below the glowing star to cancel. The level grid opens each new puzzle as you finish the last. The number beside the three stars is the target shot count. Each extra shot costs one star. Your best rating survives replays.

Use ← and → to aim, Shift for fine adjustments and Space or Enter to shoot. Press Esc to pause or resume and R to restart a level. Tab moves through buttons. Switch languages on the title or pause screen.

The game respects reduced motion. It tries to save only your language and best stars on this device. In viewers that block local storage, progress lasts for the current page session. The game makes no network requests.

## Rebuild

From the repository root with Glyphry on PATH, run both commands.
Use fresh output names.

```sh
python3 -B outlines/splash/replay.py Drops
python3 -B arcade/splash/build.py Drops/final Splash.html
```

The first command rebuilds the three versions of the [bubble-bath
lettering](../../outlines/splash/) including the ✦ glyph. Compare the
variants in **Drops/label.html**. The second uses the final font and
its notice. Open **Splash.html** to play.

The build uses the standard library. It embeds all CSS, JavaScript, artwork, font bytes and the notice in one file. View the notice under **How to play**.

* `source/art.py` draws the original vector sprites, backgrounds and layered live type. The title composition uses the current glyph advances. Update the advance table if the type metrics change.
* `source/levels.js` holds all twelve layouts. Coordinates use a 640-unit-wide playfield. The launch point is at (320, 600) and positive angles lean right. Keep bubbles and obstacles at least 120 units apart.
* `source/physics.js` traces the same swept-disk collisions for preview, flight and scoring.
* `source/game.js` manages language, input, progress, effects and screen transitions.
* `source/game.html` and `source/style.css` define the accessible controls and responsive layout.

## Verify

The browser checks use Python Playwright, Chromium, an offline browser context and `set_content`. No web server is needed. The solver uses Node.js with no extra packages.

```sh
node arcade/splash/checks/solver.js --check
python3 -B arcade/splash/checks/play.py Splash.html --screenshots proof
python3 -B arcade/splash/checks/play.py Splash.html --quick --motion
python3 -B arcade/splash/checks/layout.py Splash.html --screenshots layout
```

The solver samples the entire launch fan at 0.05° intervals and finds a minimum-shot cover among the sampled paths. It reports the width of each aiming window. The playthrough uses actual touch drags, keyboard input and mouse positions to check that the displayed game awards all 36 stars. Reduced motion makes the screenshot steps repeatable. If you change a level, update the corresponding test angles in `checks/play.py`.

The independent player trial used Chromium touch emulation on Linux. It cleared five levels, switched languages twice and restored 15 stars after reload. An early landscape version made the star target hard to read. Check the small target and the Russian level counter on your own display.

This private draft includes a [font rights notice](RIGHTS.txt). Keep it with the font and verify the rights before any distribution.
