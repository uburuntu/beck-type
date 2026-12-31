# Comb Club · РОЙ / SWARM

[![Loading sign with a bee coin above three styles and a wing study](comb-club.png)](comb-club.png)

The bee is a single character, **U+E071** in the Private Use Area. Look at
the left wing in the 80 px study, then try to spot it at 16 px. The
[wing edit](wing.json) changes only the first four rows in Regular. In
Bold the two wings meet on the second row. Check the openings in both.

## Open the sign offline

From the repository root with the [arcade setup](../README.md), choose a
new filename and directory.

```sh
python3 arcade/comb/replay.py --sign comb.html --keep hive
```

Open `comb.html`. The [page](sign.html.in) embeds both editions of all
three fonts and their notice. The loading sign and bee samples are live
text. The captions use system fonts. Each style covers [13 characters](fonts/project.json)
for this sign, including Latin **P** and **O** for Cyrillic **Р** and **О**.

The [replay](replay.py) starts with one space per style. It derives the
[first drawings](seeds.json) and the wing edit, checks each preview
against apply, rebuilds and matches all six original TTF digests.
In each style only the bee changed. The other 12 drawings, all advances
and all left bearings survived. Omit `--keep hive` to discard the working
copies. Use `--binary glyphry` for a CLI on your path.

## Try another brush stroke

```sh
glyphry studio hive/fonts --cuts arcade/comb/cuts.json hive/bees.html
```

Open `hive/bees.html` and enter **U+E071** to find the [bee in Studio](studio.png).
Choose **Insert U+E071** to include it in the sample.
On the Regular bee, fill the second cell from the
left in the top row. Watch the [rules](cuts.json) add a cell of weight
in Bold and shift that row two cells right in Italic. Then try the
**W**. Bold keeps its hand-drawn split tail. The [accepted rows](fonts/family.json)
are editable without replaying either patch.

With Playwright and Chromium, check which font drew each of the 14 live
samples at the original desktop size of 1280 × 930.

```sh
python3 arcade/comb/check.py comb.html --screenshot checked.png
```

A Codex agent drew the family and loading sign for a fictional game.
Keep this [private draft](fonts/RIGHTS.txt) with its notice. Verify
ownership and permission before sharing.
