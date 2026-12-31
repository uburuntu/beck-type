# Roller Daze

A private, single-player score attack for the Sunwheel Roller Rink flyer. The skate rolls out of the poster onto a three-lane pier. A run lasts 47 seconds. Reach **7,777 points** to win, then keep skating for a higher score.

[![The jackpot lights after the seventh star on the pier](proof/desktop-jackpot.png)](../../outlines/sunwheel/)

[Title screen](proof/desktop-title.png) · [Phone course](proof/phone-rink.png) · [Phone jackpot](proof/phone-jackpot.png)

## Play

Open the generated HTML in a browser and select **Play**. The same file works offline on a phone.

- Tap or click a lane, drag between lanes, or use Left and Right to move one lane at a time. Up returns to the middle. A, D and W work too.
- Each star earns 100 points and lights one letter of JACKPOT. Lighting all seven pays an extra 777 and starts a fresh meter. A cone clears unfinished lights. Passing through an empty lane leaves them in place. Banked points are safe.
- Use the pause button, P or Escape to take a break. Switching away also pauses the run. Choose **Resume** to continue. Enter or Space activates the focused button.
- The course speeds up and mirrors on replay. All 60 stars and eight bonuses total **12,216**. The browser keeps the best score locally when storage is available. Without storage the best lasts for the open session.

## Build and verify

[Install Glyphry](../../README.md#develop-glyphry) and the pinned web
dependencies for the independent shaping check. From the repository root
build [Sunwheel](../../outlines/sunwheel/) and pack the game.

```sh
python3 -B outlines/sunwheel/replay.py studio
python3 -B arcade/rink/build.py studio Roller-Daze-Game.html
```

Optionally run the keyboard and touch checks with Playwright.

```sh
python3 -B arcade/rink/verify.py Roller-Daze-Game.html checks
```

The build uses the Python standard library. It reads the skate, palm, wheel, lace, flash and patterns from `../../outlines/sunwheel/art`. The enamel star and rubber cone live in `prizes.svg`. The canvas draws the pier, rotating Ferris wheel, skyline, checkerboard, rails, light trails and pickup effects. The build embeds the TTF bytes and notice directly in the HTML. Keep the draft private. Distribution rights have not been established.

Verification uses a Python environment with Playwright and Chromium on PATH. It opens the HTML with `page.set_content` offline, advances the browser clock and drives ordinary keyboard and touchscreen inputs. The test reads the lane sequence from the built game. It never writes the score or the game state. It checks the first pickup, pause, resume, cone reset, idle loss, replay, seven-star payout, goal, perfect run and a phone rotation. The output directory contains PNGs and `checks.json`. The phone tests use Chromium touch emulation.

## Fitting the flyer type to a game

- **The edited 7 matters.** The accepted font has a separate crossbar on the 7. Rebuilding from the revised drawing sheet alone would restore the plain diagonal. Both versions advance 650 units, so a width check would miss the change. The verifier renders the embedded 7 at 500 px per em and samples the left end of the bar, plus clear spots directly above and below. It also records the TTF digest.
- **The counter needs five places.** The four-digit proof covers the goal but a perfect run passes 9,999. Five tabular digits occupy 3,250 font units. The clock uses 2,880 including the colon. The score label sits on its own line, with tracking confined to labels. The verifier measures the actual score and timer as well as sample strings. The phone moves the seven lamps to a second row so the crossed 7 stays legible.
- **The face has a small alphabet.** All visible game text uses the embedded Sunwheel capitals, figures and supported marks. The game says `777 BONUS!` because there is no plus sign. Counters omit thousands separators. Arrows and pause marks are drawn shapes. The title gets its tilt, outlines and pink depth from the layout, leaving the counters upright.
