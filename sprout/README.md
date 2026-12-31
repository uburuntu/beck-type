# Sprout Log · web handoff

[Install the kit](kit/INSTALL.md) or [try the editable page](kit/index.html).
The CSS alias uses [Port Picnic](../arcade/port/) for a bilingual gardening
journal. Keep its exact OFL notice. The internal font name stays Port Picnic.

![Browser proof of a gardening log](proof.png)

A fresh agent followed the [public instructions](../WEB.md) in about two
minutes including setup and checks. Deliberately withholding OFL.txt caused
exit 1 with no kit. Restoring the original notice yielded a 13,136-byte
WOFF2 in 1.3 seconds. A second build matched all seven generated files.
The agent then customized index.html and added INSTALL.md. Carry both forward
manually after regenerating. [Chromium selection](browser.log) shows the
custom face for English and three Russian names including decomposed Алёна.
Ә triggered the expected fallback.

With the environment and PATH from WEB.md active, run from this folder

```sh
python3 checks.py
python3 lint.py
fc-validate -l en kit/font.woff2
fc-validate -l ru kit/font.woff2
```

All 576 mappings matched by glyph ID and all 578 outlines and horizontal
metrics survived. Seventeen mapped glyph labels changed. The subsetter
dropped duplicate Mac names for Weight and Regular, preserving distinct
name values, credits and license. Layout table bytes changed. Feature and
script inventories and sampled shaping agreed. Checks are targeted.
FontBakery was unavailable in this trial.
