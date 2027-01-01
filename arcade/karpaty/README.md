# Листи в гори · Letters to the Mountains

[![A cat delivers a letter to Квітка in a mountain village](proof/desk.png)](proof/desk.png)

Hold **Тримай** or Space. Release over the green band to post a letter.
A miss returns the letter to the engine. Choose **Далі** to travel.
Open **Друзі** to [choose a friend](proof/book.png). The **?** menu
has a slower setting. Try [touch play](proof/mobile.png) or press Escape
to cancel a throw. Deliver all seven letters before starting a new trip.

## Rebuild from one file

Use [Glyphry](../../README.md#develop-glyphry) on PATH and the
[Puffin Pocket](../puffin/) handoff. From the repository root, run

```sh
bash arcade/puffin/replay.sh toy-shop
glyphry pack toy-shop/font Puffin.html
bash arcade/karpaty/replay.sh Puffin.html mountain
python3 -B arcade/karpaty/verify.py mountain/game mountain/proof
```

Open `mountain/game/index.html` offline. Keep RIGHTS.txt with it. The
last check needs Playwright and Chromium. It uses timed animation frames
for keyboard, pointer and touch input and checks twelve viewport sizes.
The [illustrations and game](src/) are original SVG, CSS and JavaScript.
The [builder](build_game.py) places the flowers and villages with a fixed seed.

## What changed

The artist started with a private draft and a list of [42 labels](labels.json).
Only 16 passed. [Extend the sheet](extend.py) with six new panels for
**Ґ ґ Є є Ї ї**. Share three existing drawings for **І і ʼ**. The new
flag joins the shoulder of Г. The curved Є borrows its bowl from С.

Open `mountain/names.html` to compare all 42 labels. Try **Мар’ян** with
three apostrophes or **Їжачок** with І and a combining diaeresis.
The [font checks](verify_font.py) cover 66 Ukrainian letters, ten scores
and 19,860 pairs with a 26-unit minimum gap. The reference font from the
creator’s first attempt used three extra panels. The revised 141 groups
compile to the same bytes. All 158 earlier characters, 304 original
pairs and the independent star on j survive. The 61 new spacing pairs
follow [three right and two left relationships](sides.json). The
`optical --inherit` review takes the drawing proposal, checks a 26-unit
minimum and emits one combined edit. Inspect `mountain/spacing.png`
and `mountain/inheritance.json` for the donors and exact values.
The original master and accepted pairs stay in place until approval.

Keep `mountain/Karpaty.html` to reopen this edition. The lettering is a
private design draft. Distribution rights remain unconfirmed.
