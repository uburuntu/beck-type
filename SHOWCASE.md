# Glyphry game showcase

[Back to Glyphry](README.md) · [Install Glyphry](README.md#develop-glyphry)

Explore all 23 projects. Each preview links to a project or a closer look at
its lettering. Run the build commands from the repository root and open the
generated HTML offline. Moon Harvest and Beacon Bay run in Godot.

Keep games that use original draft faces private until their owners confirm
attribution and distribution terms. [Port Picnic](arcade/port/) is an
[OFL derivative](arcade/port/OFL.txt).

[Pixel lettering](#pixel-lettering) · [Numbers and spacing](#numbers-and-spacing) · [Illustrated titles](#illustrated-titles) · [Icon fonts](#icon-fonts) · [Names and alphabets](#names-and-alphabets)

## Pixel lettering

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

## Numbers and spacing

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

## Illustrated titles

### Nectar · Leaflet

[![A striped bee trails a golden line between poppies and daisies, seven of thirteen flowers visited](arcade/nectar/flight.jpg)](arcade/nectar/)

[Fly home through 15 meadows](arcade/nectar/). Visit every flower once
and follow the numbers in order. The bee and lettering came from a
[packet of poppy seeds](outlines/leaflet/). Look for the open **4** on
[Honey Moon](arcade/nectar/phone.png) and the glowing **6**, **8** and
**9** on [Star Dew](arcade/nectar/night.png).

Run `python3 arcade/nectar/build.py nectar.html`. Drag from the bee,
use the arrow keys or tap the dotted rings. Press **H** for a hint.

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

## Icon fonts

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

### The Last Ferry · Nightline

[![Pip the mouse waits beside a moonlit harbor with a ticket for the teahouse, planetarium, lighthouse and ferry](arcade/ferry/proof/trip-1-en.png)](arcade/ferry/)

[Catch the last boat](arcade/ferry/). Stamp each ticket in order and
visit every stop at most once. The third ticket has a single solution.
[Play in French on a phone](arcade/ferry/proof/phone-1-fr.png) ·
[Compare the planets at 16 px](arcade/ferry/proof/optical.png)

## Names and alphabets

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

[Back to the top](#glyphry-game-showcase) · [Make your own](README.md#make-your-own)
