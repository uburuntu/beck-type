# Sugar Lamp · Сахарный фонарь

![A black cat watches a glowing cup above a bilingual drinks menu.](revised.png)

Look inside the **A** in SUGAR. In the first sign, the shadow crowds the
opening. In the second, the crossbar sits one row lower. The cup beside
the hours picked up a six-pixel heart to match the lantern.

| View | First sign | Studio revision |
| --- | --- | --- |
| Desktop, 1130 × 800 | [First](first.png) | [Revised](revised.png) |
| Phone, 390 × 844 | [First](phone-first.png) | [Revised](phone-revised.png) |

On the phone the heart looks more like a dot. Check **LATTE** too. Lowering
the thick bar in Bold leaves little space beneath it.

## Open both signs offline

From the repository root with the [arcade setup](../README.md), choose two
fresh filenames. Append `--binary target/debug/glyphry` to either command
if the local CLI is outside your path.

```sh
python3 arcade/lamp/build.py first.html
python3 arcade/lamp/build.py revised.html --revised
```

Each HTML file contains the live [menu](sign.html.in), [layout](sign.css),
[pixel art](art.js), four fonts and their notice. Bold Italic spells out
the shop name. Bold labels the drinks in English, Regular handles Russian
and the hours, and Italic draws the prices. Each style has [49 characters](fonts/project.json)
for this menu, including ten fixed-width digits.

## Reopen the edit

[![Studio shows a slanted R and four live price labels](studio.png)](studio.png)

For a blank editing session on the first sign run
`glyphry studio arcade/lamp/fonts first-studio.html`. Open **R** and
choose **Bold Italic**. Try **SUGAR LAMP ✦ 250 ₽** in Live lettering.
Switch styles with the cards or step through the letters with the
arrows beside the character code. **Save draft** downloads a private
file with the sample and edit history. Choose **Resume** on the same
page to continue.

The [revision](revision.json) keeps the proposed drawings and links from
the creator’s Studio patch. Generate a fresh patch against the [first
drawings](fonts/family.json) and open it in Studio.

```sh
work=$(mktemp -d)
glyphry propose arcade/lamp/fonts arcade/lamp/revision.json > "$work/family.patch"
glyphry studio arcade/lamp/fonts "$work/family.patch" "$work/review.html"
```

Try **SUGAR LAMP ☕ САХАРНЫЙ ФОНАРЬ** in the review. In each cut, Cyrillic
А (U+0410) follows Latin A (U+0041). The cup changes only in Regular.
That makes nine redraws. The revised build checks preview against apply,
rebuilds from source and compares the exported fonts for exactly those
redraws and zero metric changes. All builds use temporary project copies.

With Playwright and Chromium, compare the two pages offline.

```sh
python3 arcade/lamp/check.py first.html revised.html --screenshots lamp-screens
```

The check asks Chromium which font drew each of 20 labels, compares their
positions and checks that only labels containing A, А or ☕ change pixels.
Omit `--screenshots lamp-screens` to skip saving the four views. Use
`--chromium PATH` for a browser outside your path.

A Codex agent drew both editions for a fictional café. These are
[private drafts](fonts/RIGHTS.txt). Verify ownership and permission
before sharing.
