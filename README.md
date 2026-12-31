# Glyphry

**Your personal type foundry.** Turn a brief into a font you can use, trust and refine.

> Make a cheerful pixel font for my game. When someone names their character Алёна, keep the same style. Tomorrow I might want to redraw just the zero.

Glyphry is a font toolkit for people and their agents. The goal is a usable font, editable artwork and evidence that the result works where people will see it. The [first game brief](references/PIXEL_GAME.md) asks for an original pixel face and a licensed adaptation. Both have to handle names the designer never saw. A [web trial](references/MERIDIAN.md) explores what happens when letters disappear during delivery.

[Roadmap](PLAN.md) · [Creator scenarios](INTENTS.md) · [Architecture](ARCHITECTURE.md) · [Contributing](AGENTS.md) · [Field guide](references/README.md)

## Game showcase

[Apple Run](arcade/proof/) · [Moon Harvest](arcade/godot/) · [Moon Bazaar](arcade/bazaar/) · [Morning Market](arcade/grove/) · [Pine Post](arcade/post/) · [Berry Rally](arcade/rally/) · [Snail Mail](arcade/snail/) · [Nectar](arcade/nectar/) · [Wren Express](arcade/wren/) · [Rescue Signal](arcade/fathom/) · [Spin Star](arcade/spin/) · [Moon Café](arcade/cafe/) · [Splash!](arcade/splash/) · [Seed Library](arcade/seed/) · [Beacon Bay](arcade/beacon/) · [Nightline](arcade/nightline/) · [Bobbin](arcade/bobbin/) · [Roller Daze](arcade/rink/) · [Puffin Pocket](arcade/puffin/) · [Mothlight Fair](arcade/fair/) · [The Last Ferry](arcade/ferry/) · [Miri! Moonlight Run](arcade/miri/) · [Letters to the Mountains](arcade/karpaty/)

[Install Glyphry](#develop-glyphry) once to build the games below. Open
each generated HTML file offline. Moon Harvest and Beacon Bay run in Godot.

### Apple Run · Pip Orchard

[![A fox catches apples under the name Олег и Паша and a score of 105080 in Pip Orchard](arcade/proof/apple-run.png)](arcade/proof/revised-32.png)

Catch apples in the browser. [Pip Orchard](arcade/pip/) started on a blank
grid. Look for the seed inside each zero and the hand-drawn exclamation
point in **Собери яблоки!** [Compare both revisions at 16 and 32 px](arcade/proof/).

Run `python3 arcade/standalone.py Apple-Run.html` and open the new file.
You can type a name, change the score and switch between four fonts.

### Moon Harvest · Port Picnic

[![A rabbit collects stars at dusk in Moon Harvest, with a Russian prompt and the same name and score in Port Picnic](arcade/godot/proof/port-2x.png)](arcade/godot/)

[Play in Godot](arcade/godot/) and press **F** to swap fonts.
[Port Picnic](arcade/port/) adds Cyrillic **О** and **П** to Pixelify Sans.
Both letters appear in **Олег и Паша**. Press **S** to watch the score
change while its edges stay put.

### Moon Bazaar · Studio edits

[![Two potions for sale under a crescent sign with gold coins and pixel prices](arcade/bazaar/bazaar.png)](arcade/bazaar/)

[Pick a potion and spend your coins](arcade/bazaar/). A creator drew
the crescent and coin in Studio. The Latin O in **MOON** and Cyrillic О
in the test word **МООН** share a drawing. A second pass on a phone
changed both letters and kept the seed in each price.

With Glyphry installed, run `python3 arcade/bazaar/build.py moon.html`
and open the file offline.

### Morning Market · Pip Grove

[![A basket order at a Latvian and Lithuanian fruit stall with three crates and adjustable accents](arcade/grove/stall.png)](arcade/grove/)

[Fill the basket](arcade/grove/) in order. Switch between **1 px** and
**2 px** to see the bars thicken on **Āboli** and **Ūla**. The narrow **ī**
keeps its thin bar. Run `python3 arcade/grove/build.py market.html` with
Glyphry installed. [See the phone layout](arcade/grove/phone.png).

### Pine Post · Sprigpost

[![A fox with a letter for Pip Willow and three delivery routes outside the woodland post office](arcade/post/desktop.png)](arcade/post/)

[Deliver twelve letters](arcade/post/). Match **Moss Lane 2** to the
right road and number range. Press **L** to switch languages mid-round.
The address uses Sprigpost Regular. The recipient and counters use Bold.
Run `python3 arcade/post/build.py pine-post.html`.
[See the Russian phone layout](arcade/post/phone.png).

### Berry Rally · Regular and Italic

[![A puppy in kart seven racing the pit clock on the second lap with 0.19 seconds to go](arcade/rally/desktop.png)](arcade/rally/)

[Stop the clock at **05.00**](arcade/rally/). The pit sign leans into
the race while the timer holds steady. Press **Space** or tap the pedal
and try for three perfect laps. Run `python3 arcade/rally/build.py rally.html`.
[Try the portrait dashboard](arcade/rally/phone.png).

### Snail Mail · Knotbit

[![A cheerful snail with a letter waits for the player to rotate meadow tiles and connect the path to a mailbox](arcade/snail/en.png)](arcade/snail/)

Deliver a letter in six puzzles. Turn tiles, follow the golden path
and try the [Russian phone layout](arcade/snail/ru-phone.png).
[Knotbit](outlines/knotbit/) gives the courier's sign rounded corners
and keeps the move counter steady from **00** to **99**.

Run `python3 arcade/snail/build.py snail-mail.html` and open the new file.
Tap the globe to switch languages mid-puzzle. Try [a leaf in the zero](arcade/snail/#try-a-change-before-accepting-it)
and compare both counters at phone size. [Fit the letters in START and СТАРТ](outlines/spacing/)
while keeping the timer steady.

### Nectar · Leaflet

[![A striped bee trails a golden line between poppies and daisies, seven of thirteen flowers visited](arcade/nectar/flight.jpg)](arcade/nectar/)

[Fly home through 15 meadows](arcade/nectar/). Visit every flower once
and follow the numbers in order. The bee and lettering came from a
[packet of poppy seeds](outlines/leaflet/). Look for the open **4** on
[Honey Moon](arcade/nectar/phone.png) and the glowing **6**, **8** and
**9** on [Star Dew](arcade/nectar/night.png).

Run `python3 arcade/nectar/build.py nectar.html`. Drag from the bee,
use the arrow keys or tap the dotted rings. Press **H** for a hint.

### Wren Express · Night train

[![A moonlit train ticket and three possible ticket codes. A star distinguishes each zero from the letters.](arcade/wren/desktop.png)](arcade/wren/)

[Ride five stops to Port](arcade/wren/). Punch the ticket that fits
each clue. The opening code mixes Latin **O**, Cyrillic **О** and
a zero cut twice for [a clearer star at small sizes](arcade/wren/ticket.png).
Run `python3 arcade/wren/build.py Wren-Express.html`. Press **1**, **2**
or **3**, or tap a ticket. [Portrait](arcade/wren/phone.png) ·
[Landscape](arcade/wren/landscape.png)

### Rescue Signal · Fathom Flora

[![A sprout-topped submarine meets a lantern fish in a garden of glowing sea lilies. The first call is for hull 107-701.](arcade/fathom/desktop.png)](arcade/fathom/)

[Rescue five lantern fish](arcade/fathom/). Tap the arrows to pick a
pilot, then signal the matching hull. Look for the little light in
each zero and the diver’s hook on seven. Run
`python3 arcade/fathom/build.py Rescue-Signal.html` with the
[web tools](WEB.md) installed. [See a rescue in Russian](arcade/fathom/phone.png)
or [try a 320 px screen](arcade/fathom/compact.png).

### Spin Star · Volt!

[![A pixel cat kicks toward a purple sky, with a pink sun, matching arrows and a score of 055000](arcade/spin/dance.png)](arcade/spin/)

[Help the cat finish all 24 steps](arcade/spin/). Run
`python3 arcade/spin/build.py Spin-Star.html`. Match the first arrow
with a key or tap. Take your time or chain quick steps for a bonus.
[Play in Russian](arcade/spin/phone-ru.png) ·
[See the victory pose](arcade/spin/clear-ru.png) ·
[Spot the two letters that started touching](outlines/spin/)

[![A crowned cat leaps above a city while five alternate zeros compete for the score card](arcade/spin/score/card.png)](arcade/spin/score/)

[Choose a zero for the high score](arcade/spin/score/). Run
`python3 arcade/spin/score/build.py Midnight-Sprint.html` and use
**←** and **→** to compare five drawings. Check the 16 px score too.
The lightning bolt nearly fills the opening.

### Moon Café · Toovo

[![A fox, a hare and a bear order cocoa under the northern lights. Six bright jars sit on the counter.](arcade/cafe/desktop.png)](arcade/cafe/)

[Serve a five-star table](arcade/cafe/). Run
`python3 -B arcade/cafe/build.py Winter` and open **Winter/Moon-Cafe.html**.
Follow one guest’s order from left to right. Start the next cup with
the last flavor you used for a bonus star.
[Try the Russian rush](arcade/cafe/rush.png) ·
[See it on a phone](arcade/cafe/portrait.png) ·
[Set the register timer](arcade/cafe/#follow-the-lettering-from-the-window-to-the-receipt) ·
[Compare 1 and 7 on the receipt](arcade/cafe/#return-for-one-change)

### Splash! · Splish Splash

[![A purple narwhal balances a yellow duck under bright bubble lettering in a coral reef](arcade/splash/home-desktop.png)](arcade/splash/)

[Free the ducks](arcade/splash/). Drag to aim and release to shoot.
Bounce off starfish and send the star through paired shells.
Can you earn all 36 stars in twelve levels?

```sh
python3 -B outlines/splash/replay.py Drops
python3 -B arcade/splash/build.py Drops/final Splash.html
```

[See a later puzzle](arcade/splash/level-6.png) ·
[See the Russian phone layout](arcade/splash/opening-phone-ru.png) ·
[Follow the title from brush strokes to a bubble-bath label](outlines/splash/)

### Seed Library · Mallow Cache

[![A bespectacled mouse waits by an order for seeds, a watering can and a lantern](arcade/seed/ready-to-pack.png)](arcade/seed/)

[Pack five greenhouse orders](arcade/seed/). Run
`python3 -B arcade/seed/build.py Greenhouse` and open
**Greenhouse/Seed-Library.html**. Tap a tile or press **1–8**.
One small font draws every object in the tray.
[See the phone layout](arcade/seed/phone.png) ·
[Compare the two lanterns at five sizes](arcade/seed/specimen.png)

[![An order arrives after sunset for a crescent key, a lantern and a starry mushroom](arcade/seed/night/night.png)](arcade/seed/night/)

[Stay for the night order](arcade/seed/night/). Run
`python3 -B arcade/seed/night/build.py moonrise` and open
**moonrise/Seed-Library.html**. Finish the daytime orders to unlock
a ninth item and a secret delivery.
[Play on a phone](arcade/seed/night/phone.png) ·
[See all nine drawings and compare the two keys](arcade/seed/night/drawer.png)

### Beacon Bay · Port Picnic and Mallow Cache

[![An otter waits for the ferry by a sunset lighthouse. A pixel-art satchel holds nine colorful items.](arcade/beacon/proof/satchel-2x.png)](arcade/beacon/)

[Light the lighthouse in Godot](arcade/beacon/). Give Otto a seed
and a drink. Which light grows from a Star cap and Sun dew?
Try all six combinations. Press **L** to switch languages.
[See the Russian clues](arcade/beacon/proof/beacon-ru.png) ·
[Watch the ferry come home](arcade/beacon/proof/home.png) ·
[Spot the heart in the lantern](arcade/beacon/proof/heart.png)

### Nightline · Moonrise tram

[![An amber tram crosses the mountain bridge beside a golden boarding pass and twelve hand-drawn station symbols](arcade/nightline/screenshots/nightline-en.png)](arcade/nightline/)

[Stamp a pass at all seven stops](arcade/nightline/). Run
`python3 -B arcade/nightline/build.py transit` and open **transit/index.html**.
Pick a stop, log your visit and ride on to the moon ferry. Move the slider
to **16 px** to compare the cable car windows.
[Switch to Russian on a phone](arcade/nightline/screenshots/nightline-ru.png) ·
[Catch the ferry](arcade/nightline/screenshots/new-stop-16px.png)

### Bobbin · Alder Bark

[![A beaver winds red thread around floating letter spools in a sunlit river puzzle](arcade/bobbin/proof/play-en.png)](arcade/bobbin/)

[Wind every spool once](arcade/bobbin/) and finish on the heart. Twelve
puzzles spell words in English and Russian. Switch languages on the
title screen and look for the heart inside the Cyrillic **О**.
[Meet the beaver](arcade/bobbin/proof/title-en.png) ·
[Play in Russian on a phone](arcade/bobbin/proof/play-ru-phone.png) ·
[See the six lettering trials](outlines/bobbin/)

### Roller Daze · Sunwheel

[![A winged roller skate flies above a pink checkerboard at the sunset roller rink](arcade/rink/proof/desktop-title.png)](arcade/rink/)

[Skate the pier](arcade/rink/). Tap a lane or use the arrow keys. Catch
seven stars for a 777-point bonus and reach **7,777** in 47 seconds.
The crossbar on each 7 was drawn by hand after the first poster.
[Hit the jackpot](arcade/rink/proof/desktop-jackpot.png) ·
[Try the phone course](arcade/rink/proof/phone-rink.png) ·
[Compare the round rivets and stars](outlines/sunwheel/)

### Puffin Pocket · Toy shop

[![Ziggy the wind-up dragon, Пёрышко the puffin pilot and Jojo the rabbit wait for a gift](arcade/puffin/proof/shop.png)](arcade/puffin/)

[Pack five gifts](arcade/puffin/). Match the ribbon to a toy, then switch
to Russian and play another shift. Look for the tiny star over the **j**
in Jojo. [See the phone layout](arcade/puffin/proof/phone.png) ·
[Check all the name tags](arcade/puffin/#check-the-name-tags)

<p align="center"><a href="outlines/spring/"><img src="outlines/spring/Pocket-Parade.png" width="410" alt="Jiji the puffin leads the spring parade with six friends and flower lettering"></a></p>

[Meet the spring cast](outlines/spring/). The flower above the **i** in
Jiji shares its petals with the dot in Квітка. Look closely at the **j**
to find the original star.

### Mothlight Fair · Thistlewax

[![A fox and an owl at a lantern-lit fair with Nguyệt’s ticket for Hội Đèn](arcade/fair/proof/guest.png)](arcade/fair/)

[Issue tickets to 18 guests](arcade/fair/). Try **Nguyệt** and toggle
**NFC** and **NFD**. The character count changes while the printed name
stays the same. [Compare the round dots and stars](arcade/fair/proof/marks.png).

### The Last Ferry · Nightline

[![Pip the mouse waits beside a moonlit harbor with a ticket for the teahouse, planetarium, lighthouse and ferry](arcade/ferry/proof/trip-1-en.png)](arcade/ferry/)

[Catch the last boat](arcade/ferry/). Stamp each ticket in order and
visit every stop at most once. The third ticket has a single solution.
[Play in French on a phone](arcade/ferry/proof/phone-1-fr.png) ·
[Compare the planets at 16 px](arcade/ferry/proof/optical.png)

### Miri! Moonlight Run · Puffin Pocket

[![Miri the hedgehog in a knitted cap rides a sled under snowflake lettering and a full moon](arcade/miri/proof/miri-en.png)](arcade/miri/)

[Ride the moonlit trail](arcade/miri/). Hold the jump to catch a string
of golden flakes. The same snowflake crowns both **i** letters in Miri.
[Jump the first log](arcade/miri/proof/jump-en.png) ·
[Watch the sunrise in Russian](arcade/miri/proof/dawn-ru.png) ·
[Compare the two posters](arcade/miri/proof/poster.png)

### Листи в гори · Letters to the Mountains

[![A cat in a red engine aims a letter at Квітка’s mailbox above a flower-lined mountain railway](arcade/karpaty/proof/desk.png)](arcade/karpaty/)

[Deliver seven letters](arcade/karpaty/) as the sun crosses the valley.
Hold Space and release over the green band. **Друзі** opens the route book.
[Meet the friends](arcade/karpaty/proof/book.png) ·
[See the phone layout](arcade/karpaty/proof/mobile.png)

### Make your own

[Pass your artwork to the next illustrator](outlines/#hand-off-an-outline)
with `glyphry pack DIR Handoff.html`. This offline type tester carries
the accepted outline project, including spacing, hand edits and notice.
Run `glyphry unpack Handoff.html NewProject` to reopen it.

[Redraw a tile](arcade/#paint-instead-of-editing-rows) · [Share accents](arcade/#share-accents-across-letters) · [Fix stress marks on Forest Express](arcade/stress/) · [Deliver a web font](WEB.md) · [Fit a map in 35 KB](meridian/lantern/)

[Build a family](arcade/FAMILIES.md) with separate cuts and a shared character set.
[Redraw the pit sign](arcade/FAMILIES.md#update-related-styles) or try
[one edit across four styles on the Kite Cup poster](arcade/pennant/).
Keep games using the original draft faces private until the owners
confirm attribution and distribution terms. Port Picnic is an OFL derivative.

## From illustration to type

[![A sailboat and lighthouse under TIDE / ПРИЛИВ, with a tiny wave in every zero](outlines/foamline/postcard.png)](outlines/#foamline)
[![A purple Saturn trading card with a split O in ORBIT / ОРБИТА and a diamond in each zero](outlines/orbit/shop.png)](outlines/#orbit-ticket)

Look inside the zeros. [Foamline](outlines/#foamline) curls a wave
into the date. [Orbit Ticket](outlines/#orbit-ticket) repeats the
currency symbol in the price. Each started as 22 editable SVG drawings.
[Try a redraw](outlines/) or run `glyphry init flare Flare --outline`
to start a private display face. [Keep groups and strokes in the originals](outlines/orbit/editor/)
or [redraw three letters on a lemonade cart](outlines/fizz/).

[![The warm lights of Moon Café under a hand-lettered TOOVO sign at twilight](outlines/toovo/sign.png)](outlines/toovo/)

[Zoom in on the sparkle](outlines/toovo/). The two O forms are meant to
join. The T needs a little room. The [spacing editor](outlines/spacing/)
measures the ink as you move it.

### One letter, two scripts

[<img src="outlines/naxos/after.svg" width="450" alt="A sailboat off Naxos, with a star inside the Greek omicron">](outlines/naxos/)

[Give Greek Ο its own drawing](outlines/naxos/). The artist picked up
a sparkle from the water and left the Latin O alone. [Adjust the fit](outlines/naxos/editor.png)
and save the drawing and both spacing changes in one proposal.

[![A Greek island map with sunny lettering, fishing boats and a windmill](outlines/naxos/islands/map.png)](outlines/naxos/islands/)

[Travel on to Paros, Ios and Milos](outlines/naxos/islands/). Eight
drawings add eleven letters. Tap an island for its postcard or try
the names at five sizes.

## Redraw a licensed letter

[![A slashed zero between Latin O and Cyrillic О at 16, 32 and 64 px in June Port](meridian/june/first.png)](meridian/june/)

[Open the zero in a vector editor](arcade/fathom/), try the cut in
your game and come back for a second change. [June Port](meridian/june/)
keeps the round bowl from JetBrains Mono. In [Fathom Flora](arcade/fathom/)
a tiny lantern marks the zero in a submarine's hull number.

## Interactive type specimen

[![A pixel octopus beside an English field guide with weight, size and OpenType controls](meridian/nori/desktop.png)](meridian/nori/)

[Meet the three residents of Nori Aquarium](meridian/nori/).
Switch from **Thin 100** to **Black 900**, then try the same heading
at two optical sizes. Tap the animals to say hello. The
[Russian phone view](meridian/nori/phone.png) uses the same 58,096-byte
Inter web font. Build the offline field guide with
`python3 meridian/nori/replay.py --standalone Nori-Aquarium.html`.

## Draw in Studio

[![A glowing coffee cup and black cat above the Sugar Lamp café menu in English and Russian](arcade/lamp/revised.png)](arcade/lamp/)

[See both editions of Sugar Lamp](arcade/lamp/). The artist lowered the
crossbar in **A** and **А** across four styles and drew a little heart
on the cup. All 20 labels stayed in place. Run
`glyphry studio arcade/lamp/fonts menu.html` to try the
[offline editor](arcade/lamp/studio.png) on the original lettering.
Save a private draft at any point, then reopen it with **Resume**.

[Try a wing edit on the Comb Club loading sign](arcade/FAMILIES.md#see-the-related-cuts-while-drawing).
Draw on the [bee in Regular](arcade/comb/studio.png) and compare its
[three styles at game size](arcade/comb/comb-club.png).

## Develop Glyphry

Install [rustup](https://rustup.rs/) and [uv](https://docs.astral.sh/uv/).
From the repository root on Linux or macOS run

```sh
uv sync --locked
. .venv/bin/activate
cargo install --locked --path crates/glyphry-cli
glyphry doctor
glyphry guide
glyphry show arcade/shout 'GO! ДА!'
glyphry proof arcade/pip/revised.ttf 'Алёна 105080' orchard.svg
```

Cargo uses the [pinned Rust toolchain](rust-toolchain.toml). The installed
binary includes its guide, studio and FontTools adapters. Keep the Python
environment active for builds and WOFF2. TTF inspection and SVG proofs
work with just the executable. [Check a multilingual label](LABELS.md)
with a clock, an accent or localized forms.

Try `glyphry init my-clock "My Clock"` for a private draft, then
`glyphry studio my-clock clock.html` for an offline brush. The
[Jetty Signal timer](arcade/jetty/) and [Shout prompts](arcade/shout/)
started from blank grids. For an existing design, follow the [arcade
walkthrough](arcade/) or [deliver a web kit](WEB.md).

The [Rust SDK](crates/glyphry/) owns font behavior. The [Python and
Node.js adapters](bindings/) use the same process interface. Run
`glyphry describe` for protocol, versions and command usage.

For local development use `cargo build --locked` and
`./target/debug/glyphry`. With Python 3.11+ and Node.js 24 run
`python3 tools/check.py` for the roadmap, formatting, Clippy, Rust tests,
API docs and both adapters. [CI](.github/workflows/glyphry.yml) also runs
`python3 arcade/replay.py` and `python3 meridian/replay.py`.
The [collection workflow](.github/workflows/quality.yml) independently
exercises the original Beck Type tools and releases.

## Beck Type

**Beck Type** is the showcase collection, including Beck Pairwise, Beck Signal and Beck Wayline. The visual workbench and agent skill below work today. Existing projects keep their names, files and `beck` commands.

[**Collection**](https://type.rmbk.me/) · [**Draw with Signal**](https://type.rmbk.me/signal/) · [**Try Wayline**](https://type.rmbk.me/wayline/) · [**Narrow**](https://type.rmbk.me/wayline-narrow/) · [**Fit Pairwise**](https://type.rmbk.me/pairwise/) · [**Feature mixer**](https://type.rmbk.me/pairwise/#mixer) · [Toolkit](toolkit/README.md) · [Roadmap](PLAN.md) · [Design](DESIGN.md)

## Give an agent one skill

```sh
curl -fsSL https://type.rmbk.me/skill.md
```

Give the returned [skill](SKILL.md) and a brief to your agent. For example, ask it to start from Saltmarsh Ledger, keep the slashed zero, give g a single storey, name the result Tide Book and deliver a verified ZIP. The skill includes a SHA-256 pin and uses one self-contained Node.js 18+ file. It can build and replay projects offline after the first download.

From a checkout with [uv](https://docs.astral.sh/uv/) you can also run the [headless editor](toolkit/workbench/#edit-from-the-command-line) directly.

```sh
./beck agent
node dist/beck.cjs list
node dist/beck.cjs build --from saltmarsh-ledger --variant g=1 --name "Tide Book" --out dist/tide
```

## Start with a working font

[**Open the workbench**](https://type.rmbk.me/workbench/) or [save the offline editor](https://type.rmbk.me/workbench/workbench.html). Choose a font below, test your own text, then open the saved drawings in the editor. The ZIP includes a desktop TTF, web WOFF2, editable project, interactive proof and license.

| Design | Try it | Customize | Download |
|---|---|---|---|
| Survey Pike | [Field notes and measurements](https://type.rmbk.me/survey-pike/) | [Edit six drawings](https://type.rmbk.me/workbench/?font=survey-pike) | [Font kit](https://type.rmbk.me/survey-pike/SurveyPike.zip) |
| Saltmarsh Ledger | [Codes and numeric columns](https://type.rmbk.me/saltmarsh-ledger/) | [Edit the slashed zero](https://type.rmbk.me/workbench/?font=saltmarsh-ledger) | [Font kit](https://type.rmbk.me/saltmarsh-ledger/SaltmarshLedger.zip) |

## [Take the 15-minute font challenge](https://type.rmbk.me/challenge/)

The night shift needs a zero that stands apart from O in a tide log. Draw one, compare it at 16 px and send a colleague an [editable link or kit](toolkit/workbench/#share-a-font). A week later, [tell us whether either of you chose it again](https://type.rmbk.me/challenge/#follow-up). Anyone can try this without an account. Submitting a public report requires GitHub.

## Maintain an existing font

[Install the standalone Beck CLI](toolkit/beck_cli/) to check an existing build or compile trusted Glyphs, UFO and Designspace sources in your own repository. Compare mapped outlines and advances, enforce HarfBuzz examples and review Cyrillic coverage. See the [same-source comparisons](qa/projects/) for Fira Code, JetBrains Mono and Roboto Mono. With a checkout and uv, start here.

```sh
./beck project describe
./beck project inspect vendor/plexmono/IBMPlexMono-Regular.ttf --language uk
```

## Draw a font in the browser

Use the [workbench](toolkit/workbench/) to reshape a letter, compare a whole line and export your own font. Build a portable copy once with [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
./beck workbench
```

Open `dist/workbench.html`. Pick a drawing for `g`, drag a point and try **Both** in the live proof. Click the name to rename your font. **Export font → Font kit** downloads a TTF, WOFF2, editable project, interactive proof and license. **Open** resumes a saved `.beck` project. The page works offline. This first editor supports 95 characters in IBM Plex Mono Regular.

For a working example, open [Survey Pike](examples/field-notes/survey-pike/SurveyPike.beck) in the editor. Install its TTF and try the [editable field card](examples/field-notes/survey-pike/field-card.svg). The [handoff notes](qa/ADOPTION.md#survey-pike-in-the-workbench) include a Linux check for the installed font and Inkscape.

## Make a font

Start with a word you want to see differently. The starter uses the licensed drawings in IBM Plex Mono Regular. Choose a single-storey `a` or `g`, a rounded `ß` or a slashed `0`. Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. In a fresh checkout, pick an unused lowercase project name.

```sh
uv sync --locked
./beck inspect --from plexmono
./beck new my-font --character a
```

Open `families/my-font/catalog.json`. Keep the mapping and give it your own examples. Use a short `proof` like `an`, a word with the letter in `positive`, a line **without** it in `control` and a passage containing it in `sample`. Use public examples. The [project guide](toolkit/templates/README.md.in) is generated in the same folder with commands for your family.

```sh
./beck check --family my-font
./beck build --family my-font
./beck proof --family my-font
./beck release --family my-font --out dist/share
```

Open `dist/my-font.html`. Switch between A and B on the same passage. **Changed** shows your example and **Unchanged** shows the control. Download either font. The build writes the selected TTF, WOFF2, profile and license to `dist/`. The ZIP includes `comparison.html` with both drawings and `specimen.html` with the selected font. The ZIP and checksum in `dist/share/` let someone else [rebuild the design](#package-a-reproducible-release). Use a development checkout for experiments. The project joins collection builds automatically. Without a POSIX shell, replace `./beck` with `uv run --locked python becktype.py`.

For two complete examples, [replay Fen Margins and Sedge](qa/ADOPTION.md#replay-both-designs). Both started from a short field note and one change to a lowercase letter.

For a live proof, run `./beck dev --family my-font` in the same checkout and open the local address it prints. Edit the specimen and save. The page reloads with the checked fonts. Change a drawing and the server rebuilds the font too. Errors appear over the last good proof. Stop with Ctrl+C. The [development guide](toolkit/DEVELOPMENT.md) explains which files the server follows and when to clear its cache.

## Package a reproducible release

Use a profile from the [reading fitting](https://type.rmbk.me/pairwise/#adaptive) or the example below. Run from the repository root after `uv sync --locked`. The last two commands accept the same ZIP.

```sh
mkdir -p dist
./beck release --profile examples/adaptive-reading.json --out dist/hand-off > dist/release.json
bundle=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["files"][0]["path"])' < dist/release.json)
./beck verify "$bundle"
./beck rebuild "$bundle" --out dist/rebuilt
```

`release` prints JSON with the exact paths and SHA-256 digests. For automation take `files[0].path` from that response. Each ZIP has a matching `.sha256` file. Use `--sha256 DIGEST` with `verify` or `rebuild` when you have a digest from a trusted channel. `verify` checks the package as data. `rebuild` uses your installed checkout, compiles from the saved choices and checks the entire ZIP for byte equality before writing anything.

To reproduce the release without a checkout, send the ZIP and checksum. Follow `README.md` inside the ZIP. The [instructions](toolkit/REBUILD.md.in) used in the [independent rebuild](qa/HANDOFF.md) extract only the pinned sources, compiler and profile for the build. Use Python 3.12 and uv. The first run needs PyPI or a populated uv cache. The offline `specimen.html` works without either. It previews the shipped fonts, shows the resolved settings and lets you try new text.

```sh
./beck release --family wayline --out dist/diagrams
./beck release --family wayline-narrow --out dist/narrow
./beck release --family signal --out dist/charts
```

All Pairwise profile versions and new `./beck new` projects use the same commands. Release files stay local. See the [toolkit contract](toolkit/README.md#release-inputs-and-integrity) for extending the format and the [reproduction check](qa/README.md#rebuild-the-release-collection) for all nine examples.

## Check a candidate source

```sh
./beck compatibility vendor/plexmono/IBMPlexMono-Regular.ttf 'vendor/inconsolata/Inconsolata[wdth,wght].ttf' --out dist/compatibility
```

Open `dist/compatibility/compatibility.html` to compare glyphs, metrics and the effects of existing substitutions. Select Inconsolata and inspect a Wayline arrow with discretionary ligatures turned on. Add `--require wayline.arrows` to require compatibility with the three arrows in the Pairwise mixer. For the full standalone grammar use [Wayline’s source check](families/wayline/README.md#construction). The [toolkit guide](toolkit/README.md) covers the CLI and Python API.

## Inspect a change

```sh
./beck build --family signal
./beck diff dist/BeckSignal-Regular.ttf dist/BeckSignal-Regular.ttf --feature ss08 --text '[1254376589]' --out dist/review
```

Open `dist/review/diff.html` to see the actual font at five sizes with the feature off and on. Read `dist/review/diff.json` for the changes in glyphs, outlines and spacing. [Try a published example](https://type.rmbk.me/signal/proofs/ss08.html). For a release check, compare the two versions with `--both-on --feature ss08 --fail-on-change`. The [toolkit guide](toolkit/README.md) describes what the checks measure.

## Signal

**Beck Signal** turns a ten-digit series into a sparkline. [Draw a trend](https://type.rmbk.me/signal/), then copy it. The clipboard contains the original bracketed numbers. Turn on `ss07` for progress bars, `ss08` for sparklines and `ss09` for status marks. [Signal’s guide](families/signal/README.md) includes the exact grammar and a comparison for every set.

## Wayline

**Beck Wayline 0.300** draws labeled nodes and 63 arrows in plain text. In the [live specimen](https://type.rmbk.me/wayline/), choose a direction, line style and length. Copy an arrow and paste it into the editor. Each character keeps its original cell.

Repeat a hyphen, period or equals sign two to eight times. Add a left head, a right head or both. Try `A<---B`, `A....>B` or `A<========>B`. An entire run of `< > - . = !` must spell one arrow, so `-->!` and `-->.` stay literal.

Install Regular and Bold from **Download family** and enable **Stylistic Set 6** in your app. On the web use `font-feature-settings: "ss06" 1`. For `[Plan]-->[Build]-->[Ship]` use `font-feature-settings: "ss06" 1, "ss10" 1` and `text-rendering: geometricPrecision`. Set 10 adds frames to bracketed labels of up to 12 ASCII letters, digits and internal spaces. Enable it only in diagram text. A style change or line break can interrupt a sequence. The [Wayline guide](families/wayline/README.md) covers the grammar, original drawings, setup, tests and benchmark.

[**Wayline Narrow**](https://type.rmbk.me/wayline-narrow/) fits the same grammar to Inconsolata. Six characters take the space of five in Wayline Standard. Enable `ss06` and keep `dlig` off to avoid the native discretionary ligatures. Read the [design and installation notes](families/wayline-narrow/README.md).

## Pairwise

**Beck Pairwise** is the toolkit’s mix-and-match showcase. [Fit four letterforms](https://type.rmbk.me/pairwise/) on Inter or Source Sans 3, or [fit ten on Inter](https://type.rmbk.me/pairwise/#extended). Read down the two charts or switch between **A only** and **B only** in the same spot. Only one letterform changes per round. Choose A, B or **No preference** to keep the starting shape. Go back to revisit any pair.

After the last choice, try a fresh paragraph and review the shapes you picked. Download the exact TrueType file you saw, save a reusable profile or [fine-tune the shapes manually](https://type.rmbk.me/pairwise/#manual).

In “modern” the r has a shorter shoulder so it leaves more room before the n. In “river” it keeps its usual outline. Both forms retain the original advance and kerning.

### Build a ten-form reading font

Choose **Inter · 10 pairs** before the first vote. [Series X](examples/extended.json) adds independent forms for 1, 3, 4, 6, 9 and G to the four choices for I, l, a and 0. The browser creates any of 1,024 fonts on demand from one Inter template. Your selections stay local. To reproduce a font outside the browser, use your saved profile in place of the example.

```sh
./beck plan --profile examples/extended.json
./beck build --profile examples/extended.json
```

A version 3 profile specifies Inter and ten named booleans. The build writes a matching TTF, a checked WOFF2, the profile and the Inter license. Versions 1 and 2 retain their original reading and diagram choices.

### Fit reading and coding separately

| Fitting | What changes | Rounds | Files |
|---|---|---|---|
| [Adaptive reading](https://type.rmbk.me/pairwise/#adaptive) | Inter optical size 14 or 24, normal or +0.025 em spacing and ten letterforms | 14–26 | [Series R](examples/adaptive-reading.json) · 4,096 combinations |
| [Adaptive coding](https://type.rmbk.me/pairwise/#coding) | Inconsolata weight 400 or 550, 500 or 560 unit cells, zero, quotes and symbols | 7–12 | [Series C](examples/adaptive-coding.json) · 32 combinations |

Each pair differs by one setting. Choose **No preference** to see a new example later. The fitting also checks up to two explicit choices with the sides reversed. Two conflicting votes bring up a third example. With no deciding vote you keep the setting you started with. The receipt distinguishes repeated agreement, a split, one vote and no preference. These describe your choices in this session, without estimating reading ability.

Keep separate version 4 profiles for reading and coding. Each file contains only the version, source ID and final switches. To repeat a fitting, load the JSON under **Manual settings** and choose **Blind fitting**. To regenerate the TTF and WOFF2 locally, substitute your saved file for either example.

```sh
./beck build --profile examples/adaptive-reading.json
./beck build --profile examples/adaptive-coding.json
```

### Transfer your choices

In [Manual settings](https://type.rmbk.me/pairwise/#manual), open **Transfer choices to another font**. Compare the two drawings and the exact OpenType switches, then choose **Use these settings**. **Save source adapter** exports a reusable description of the current source. **Save profile** records your personal choices.

```sh
./beck adapters --out dist/adapters
./beck migrate --profile examples/reader.json --to ss3
./beck migrate --profile examples/reader.json --to ss3 --out dist/migrated
./beck build --profile dist/migrated/profile.json
```

Preview first by omitting `--out`. Targets are `inter`, `ss3`, `inter10`, `reading` and `coding`. For a tailed lowercase l, Inter needs `cv05` on and Source Sans 3 needs `cv04` off. The preference stays true. A transfer can omit an unavailable setting only at its declared default. Otherwise it names each unsupported choice and leaves the profile untouched. The version 2 diagram mixer uses its own feature IDs. See [portable source adapters](toolkit/README.md#portable-source-adapters) to integrate another source.

### Combine Wayline and Signal

Open the [feature mixer](https://type.rmbk.me/pairwise/#mixer) and try unchecking **Sparklines**. The ten digits reappear without moving the temperature. Edit the source, switch weights and use **Show original** to compare. **Download font** always saves your mix. **Save profile** records only the base, style and feature IDs with a version number.

**Letterforms** keeps the choices from the reading test. **Diagrams** works on the equal-width cells of IBM Plex Mono. Switch between the two without losing your work. Each mode can load a saved profile and reopen the appropriate editor. Use **Blind comparison** to see the selected font beside its original on unfamiliar text. The reveal leaves the settings unchanged.

```sh
./beck mix wayline.arrows signal.sparks --weight 700
./beck build --profile examples/mixer.json
```

The first command produces **Beck Pairwise M1010 Bold** with arrows and sparklines. The second builds all four features in Regular. The options in bit order are `wayline.arrows`, `signal.bars`, `signal.sparks` and `signal.status`. The [version 2 profile](examples/mixer.json) records the IDs and style. The CLI writes a TTF, WOFF2, reusable profile and license. Choose a different order and the bytes stay identical.

The mixer keeps the original `-->`, `---->` and `<-->` arrows for version 2 profiles. For longer, left-facing, dashed and double arrows use [Wayline](#wayline).

In a program with contextual alternates enabled, type `A-->B [#######---] [1342769586] (+)`. Selected drawings appear automatically. The characters stay editable and each occupies one cell. With contextual alternates off, the original characters appear. Editors can split shaping at a style boundary. See the [composition guide](toolkit/README.md#compose-cell-features) for individual tags and source checks.

## Build the collection

From the repository root, build the registered families and specimens. The full site build uses Node.js 18+ to compile the two field fonts with the same runner provided to agents.

```sh
uv sync --locked
uv run --locked python becktype.py list
uv run --locked python becktype.py build --family signal
uv run --locked python becktype.py build --family wayline
uv run --locked python becktype.py build --family wayline-narrow
uv run --locked python becktype.py proof
uv run --locked python becktype.py site
```

Run `./beck site` without a family filter to generate the collection homepage at `dist/site/index.html`. Its family routes are [Pairwise](https://type.rmbk.me/pairwise/), [Signal](https://type.rmbk.me/signal/), [Wayline](https://type.rmbk.me/wayline/) and [Wayline Narrow](https://type.rmbk.me/wayline-narrow/). Links to `/#manual`, `/#adaptive`, `/#coding`, `/#extended` and `/#mixer` forward to the same view under `/pairwise/`.

Open `dist/signal.html`, `dist/wayline.html`, `dist/wayline-narrow.html` or `dist/pairwise.html` offline. The Signal and Wayline ZIPs include both TTF and WOFF2 weights, a license, setup notes and a manifest with digests. Edit [the style list](examples/wayline.json) in a separate profile to build a single weight.

In Pairwise, choose a base design before the first answer. In **Manual settings** you can compare with the base design using **Show original**, enter your own passage and restore a saved JSON profile. Start a new blind fitting from there to use those settings as the starting point.

Pairwise uses renamed trial subsets of **Inter** and **Source Sans 3**. The alternatives come from the base designers. The contextual r is a new drawing for each reading base. Coding uses **Inconsolata** and retains its native forms. This is a tool for exploring individual preferences. Reading benefits have not been measured.

## Reproduce a Pairwise profile

```sh
uv run --locked python becktype.py schema
uv run --locked python becktype.py inspect
uv run --locked python becktype.py plan --profile examples/reader.json
uv run --locked python becktype.py build --profile examples/reader.json --out dist
uv run --locked python becktype.py check
uv run --locked python -m unittest discover -s tests -v
```

| Command | Behavior |
|---|---|
| `agent` | Build `beck.cjs`, the standalone Node.js editor for inspecting, changing and exporting workbench projects |
| `workbench` | Write the standalone browser editor to `workbench.html` in the output directory |
| `new` | Create a working family from the pinned starter and register its local manifest |
| `dev` | Serve one family on loopback, reload its proof after edits and stream build status as JSON lines |
| `diff` | Compare two uncompressed TrueType files and emit a visual HTML proof and JSON findings |
| `list` | Discover registered families, routes, profile examples and commands |
| `schema` | Print the JSON Schema for the selected family, including all three profile versions for Pairwise |
| `mix` | Build a Pairwise Mono profile from one or more feature IDs and an optional weight of 400 or 700 |
| `compatibility` | Inspect one or more local TrueType sources, report conflicts by feature ID and optionally save a private offline report |
| `inspect` | Read source metadata, features and specimen examples |
| `plan` | Resolve the selected settings or styles without writing files |
| `build` | Validate pinned sources and output fonts, then report file paths and hashes |
| `check` | Check the family’s profile, shaping, layout and feature invariants. Series X checks both extremes and each switch in isolation |
| `proof` | Check and write a self-contained HTML demo for each selected family |
| `site` | Build a static `dist/site/` with specimens, curated comparisons, on-demand font files, licenses and `.nojekyll` |

Use `--family` with any ID from `list` to select one project. The collection commands `check`, `proof` and `site` default to all registered families and report results under `families`. The profile commands and `dev` default to Pairwise.

For Pairwise use `--profile` to substitute a settings file saved by the demo. For example, the version 1 reading profile resolves to `1101`. The digits mean barred I, tailed l, single-storey a and slashed zero, in that order. Each digit is 1 for yes and 0 for no. The profile deliberately excludes the reader's text. The short ID is meaningful only alongside the base and this version of the catalog.

Commands print JSON. Expected input and verification failures exit with status 1 and an error object. Bad command-line syntax uses argparse and exits with status 2. Run `plan` before `build` if inspecting changes. Builds replace matching generated filenames within the output directory. There is no publication step.

## Reuse the blind fitting

The [toolkit guide](toolkit/README.md#a-blind-fitting-for-another-family) covers the session API, chart data and browser adapter. The session can run without the Pairwise compiler, a browser or a server. Pairwise keeps 16 four-form profiles for each of two bases and 16 diagram mixes in each of two weights. It adds [one template](toolkit/README.md#compile-many-choices-from-one-template) for ten-form Inter and four per adaptive fitting. The hosted site loads files on demand. The offline HTML embeds all 64 ready-made fonts and nine templates.

## Test the specimen

Run the collection build above first. Use Node.js 18+ for session tests. The browser scripts use a Python environment with Playwright, Pillow and FontTools and Chromium at `/usr/bin/chromium`.

```sh
node --test tests/*.test.cjs
python3 tests/cover_browser.py
./beck workbench
uv run --locked --with playwright==1.62.0 python tests/workbench_browser.py
uv run --locked --with playwright==1.62.0 python tests/workbench_presets.py
uv run --locked --with playwright==1.62.0 python tests/field_browser.py
uv run --locked --with playwright==1.62.0 python tests/challenge_browser.py
uv run --locked python qa/workbench.py
uv run --locked --with playwright==1.62.0 python tests/design_kit_browser.py
uv run --locked --with playwright==1.62.0 python tests/webfont_browser.py
python3 tests/calibration_browser.py
python3 tests/extended_browser.py
python3 tests/adaptive_browser.py
python3 tests/transfer_browser.py
uv run --locked python qa/probes/transfers.py
uv run --locked --with playwright==1.62.0 python qa/instances/studies.py
python3 tests/mixer_browser.py
python3 tests/browser_check.py
python3 tests/wayline_browser.py
python3 tests/arrow_raster.py
python3 tests/node_raster.py
python3 tests/signal_browser.py
python3 tests/signal_raster.py
python3 tests/diff_browser.py
python3 tests/compatibility_browser.py
```

The specimen browser tests block external traffic and use the offline document and a simulated subdirectory deployment. They exercise the charts, review and editor, check mobile and desktop layouts, verify profile privacy and inspect the actual TrueType downloads.

## Independent QA

On Linux, `python3 tests/installed_fonts.py` checks 66 Pairwise family and style combinations with `fc-match` in a temporary fontconfig directory. They include the 64 ready-made fonts, the Series X template and the CLI build of [the ten-form example](examples/extended.json). Chromium compares pixels from six installed examples with the same files loaded directly at 14, 18 and 24 px. The test leaves the system font library untouched.

After `./beck site`, run `uv run --locked python qa/visual.py` and open `dist/visual/index.html`. The [drawing check](qa/README.md#review-drawing-changes) compares selected outlines and positions with a reviewed baseline. The pull request workflow attaches the proof even when the comparison fails.

The [Series X check](qa/instances/README.md) compares all 1,024 ten-form exports and 5,120 pairs that differ by one choice. See the [audit instructions](qa/README.md) for source-relative Fontspector findings and Diffenator3 checks. The [shaping probes](qa/probes/README.md) exercise randomized diagrams, Pairwise exports and client-side HarfBuzz. These tools stay outside the production dependency lock.

## Deployment

Only publish a reviewed collection from a clean output directory. Reports embed fonts and sample text. Keep private comparisons out of the site. The public site is served from the root of the separate `gh-pages` branch. Source commits on `main` do not automatically publish. Build with `uv run --locked python becktype.py site` and run the checks above. For a release, update the Pages checkout with the contents of `dist/site/`, including the hidden `.nojekyll`. Review the diff, keep any existing `CNAME`, commit and push `gh-pages`. Confirm the Pages deployment succeeded, then verify the live HTML and font download match the build. Keep old hashed assets available for clients holding cached HTML or skills. Run `uv run --locked python qa/workbench.py --live` to compare Pages with your local site. For a different output folder pass `--site DIR/site`. Run `uv run --locked --with playwright==1.62.0 python tests/field_browser.py DIR/site --live` for both browser handoffs. Run `uv run --locked --with playwright==1.62.0 python tests/challenge_browser.py DIR/site --live` to verify the public challenge, ZIP, link and day-seven draft without posting feedback.

This GitHub repository uses SHA-256 object IDs. Use a current Git version. The [Cloudflare handoff](CLOUDFLARE.md) records how the custom domain was set up.

## Design notes

The [catalog](families/pairwise/catalog.json) records pinned sources, axes, positive cases, unchanged controls and adapters. The adapter tuple is the OpenType tag, the requested Boolean that activates it and the expected glyph when active. A tailed l uses cv05 in Inter and is already the default in Source Sans 3. Changing the base keeps the reader's intent.

The Python pilot subsets a Roman variable font, pins its axes, retains the layout closure and remaps Unicode entries for validated single substitutions. It compares exported glyph indices, clusters, advances and offsets with a reference that enables the corresponding features on the adapted subset before profile remapping. [The contextual r](families/pairwise/rn.py) is a separate GSUB substitution that inherits kerning from the original glyph. [Dedicated tests](tests/test_rn.py) check its drawing, exceptions, and placement against the unaltered r. The WOFF2 check decodes the compressed file before shaping. General contextual shaping, color layers, layout classes and interpolation need dedicated source-level implementations. Do not use this mapping approach for those cases.

Pairwise reading profiles include basic Latin text and selected accents and symbols. Missing characters can trigger fallback. Settings can change the width of text. Browser tests do not establish rendering equivalence in every application. The reading pilot builds at weight 400 and pins Inter's optical size to 14.

## Sources and licensing

See the [Meridian trial](meridian/) for the pinned JetBrains Mono and subset sources with OFL notices.

See [Port Picnic](arcade/port/README.md) for the Pixelify Sans source, OFL and repair details, and [Pip Orchard](arcade/pip/README.md) for original artwork and pending rights confirmation.

| Original | Upstream file | License |
|---|---|---|
| IBM Plex Mono 2.3, IBM Corp. | [Google Fonts, Regular 0c9770d and Bold 17b406d](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) | [IBM OFL](vendor/plexmono/OFL.txt) |
| Inconsolata 3.001, The Inconsolata Project Authors | [Google Fonts snapshot](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/inconsolata) | [Inconsolata OFL](vendor/inconsolata/OFL.txt) |
| Inter 4.001, Rasmus Andersson and contributors | [Google Fonts blob 047c92f](https://github.com/google/fonts/tree/main/ofl/inter) | [Inter OFL](vendor/inter/OFL.txt) |
| Source Sans 3 3.052, Paul D. Hunt and contributors | [Google Fonts blob d259aa4](https://github.com/google/fonts/tree/main/ofl/sourcesans3) | [Source Sans 3 OFL](vendor/ss3/OFL.txt) |

The fonts and their derivatives use SIL Open Font License 1.1. Keep their license and copyright notices with redistributed files. IBM reserves the name “Plex” and Adobe reserves “Source”. Signal, Wayline and Wayline Narrow each install as a separate family with Regular and Bold styles. Pairwise menu names use `Beck Pairwise`, the series letter (A for four-form Inter, B for Source Sans 3, X for ten-form Inter, R for adaptive reading, C for adaptive coding, M for IBM Plex Mono) and the profile ID. A software license has yet to be selected.

For the open books, pinned upstream projects and examples behind development decisions, see the [reference guide](references/README.md). Follow the [reuse checklist](references/REUSE.md) when bringing in third-party code or art.
