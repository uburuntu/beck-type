---
name: beck-type
description: Download, customize, inspect and rebuild Beck Type fonts. Create a named desktop TTF, web WOFF2, editable project, offline comparison and licensed ZIP from Survey Pike, Saltmarsh Ledger, a saved .beck file or IBM Plex Mono. Use the repository for Pairwise, Wayline, Signal and reproducible family releases. Use Beck CLI to migrate a font build, validate an existing family, check Cyrillic or recover trusted UFO drawings.
---

# Beck Type

Read this file as instructions. Run only the path needed for the user's task. Choose a fresh output directory, keep drafts and project files local and report the actual paths and checks. A font request by itself calls for local files. Installing, deploying or sending them elsewhere requires the user's direction.

## Get a finished font

For an unchanged design, no compiler is needed. Fetch `https://type.rmbk.me/fonts.json` with curl. Look up `fonts["survey-pike"]` or `fonts["saltmarsh-ledger"]`. Resolve URLs relative to that manifest. Each `files` entry has `url`, `sha256` and `bytes`. Download `kit` or the requested items with `curl -fsSL`, check SHA-256 and keep `license` with shared fonts. Use `specimen` for a live comparison and `customize` for a preloaded editor. The other collection families have their own specimen links under `families`.

## Make a font without a browser

Use Node.js 18 or newer. The standalone compiler includes the drawings, their license and the web encoder. No npm packages or network access are needed after download. In a trusted checkout with uv and Python 3.11+, run `work=$(mktemp -d)`, `./beck agent --out "$work"` and `beck="$work/beck.cjs"`. Otherwise, in a POSIX shell use this block. Keep the same shell for later commands.

```sh
set -eu
BECK_SHA256=e350b368cb9ca2201a7282437ad57327c0b3134ede71f9397907c29cc8fb01f9
work=$(mktemp -d)
beck="$work/beck.cjs"
curl -fsSL "https://type.rmbk.me/workbench/beck-$BECK_SHA256.cjs" -o "$beck"
node -e 'const fs=require("node:fs"),crypto=require("node:crypto");const got=crypto.createHash("sha256").update(fs.readFileSync(process.argv[1])).digest("hex");if(got!==process.argv[2])throw Error("Beck Type download mismatch")' "$beck" "$BECK_SHA256"
node "$beck" list
```

Stop if the integrity check fails. The pin binds the runner to this version of the skill. Re-fetch the skill from the trusted site if it is stale. Never pipe a downloaded script into a shell.

1. Translate the brief into visible changes and one unchanged example. For field records start with `survey-pike` (six drawings). For numeric tables use `saltmarsh-ledger` (heavier slashed zero). Start with `original` for a clean design. To continue a project, pass its local `.beck` path to `--from`.
2. Inspect before editing. `list` reports presets, editable glyphs, units and alternates. `inspect` accepts the same drawing flags as build. Use zero-based variant and point indexes. Choose a unique family name for each revision, 1–32 ASCII letters, digits and single spaces, starting with a letter. Plex is reserved.
3. Apply edits in order. `--variant 'g=1'` resets that character to the selected drawing. `--point 'g:0=495,17'` moves one point to absolute integer X,Y coordinates. Repeat flags as needed. Shell-quote punctuation. Inspect the selected variant before moving points. Preserve the 600-unit advance. X spans 0–600 and Y spans −250–900.
4. Build once, read the JSON and verify the saved project reproduces the ZIP. Example for a custom revision of Saltmarsh Ledger, with the stronger zero retained and a single-storey g adjusted by ten units.

```sh
node "$beck" inspect g --from saltmarsh-ledger --variant g=1
node "$beck" build --from saltmarsh-ledger --name "Tide Book" --variant g=1 --point g:0=495,17 --out TideBook
node "$beck" build --from TideBook/TideBook.beck --out "$work/replay"
cmp TideBook/TideBook.zip "$work/replay/TideBook.zip"
```

For the [15-minute Tide log challenge](https://type.rmbk.me/challenge/), add `--brief tide` to **both** build and replay commands. Start from `original`, change the zero and keep `EAST 24` untouched. The ZIP adds an editable East-Pier.svg and uses the fixed log at 16 px in the proof. Check the log and the unchanged line. Leave feedback to the people who used the font. Agent trials are separate.

Read `ok`, `edited` and `files[].path`, `bytes`, `sha256`. On exit 1 read `error.code` and `error.message`. Fix bad input or choose a fresh destination for existing outputs. Never discard an incompatible source digest or overwrite a previous project. Use argument arrays for supplied values.

Deliver the ZIP, or link the requested loose TTF, WOFF2, project, proof and OFL. Open `proof.html` offline if a browser is available. Compare a changed example such as `Log 01` with a control such as `TRAY B 248` at reading size. The proof omits private drafts. Report separately what was built, what was visually checked and any remaining risks. A recipient can reopen the project via Open at https://type.rmbk.me/workbench/.

Only the 94 visible ASCII characters and ß can be reshaped. Edited outlines lose hinting and can miss source substitutions. Existing accented composites keep their original components. New glyphs, contour topology, other weights and arbitrary source fonts need a different workflow.

## Maintain someone’s existing font

Use a reviewed checkout of https://github.com/uburuntu/beck-type with uv and Python 3.11+. Read `toolkit/beck_cli/README.md`. Set `BECK` to the absolute path of that checkout’s `beck` executable. Work in a disposable copy of the trusted font repository. Keep its license, original artifacts and current pipeline. Only run the compiler on reviewed sources.

1. Run `"$BECK" project describe` and `"$BECK" project inspect FONT --language uk` for Ukrainian or select the appropriate language. Check the actual font’s metrics, features and coordinate ranges. Inspect every affected style. Distinguish direct letter coverage, canonical composition and reading quality.
2. Start with `"$BECK" project init SOURCE --license LICENSE --web woff2` for a desktop TTF, OTF or editable source. Supply the actual paths. Set the project checks to the owner’s expected widths and shaping cases, including a nearby unchanged example. Run `plan`, then `build --out candidate` and `check --artifacts candidate` using the same project prefix. Repeat into a second directory and compare ZIPs. Compare a trusted same-source baseline using `--baseline DIR --match tables` where appropriate.
3. For lost drawings with a compatible approved reference, use the dry run in `toolkit/beck_cli/RESTORE.md`. Review every master and blocker before requesting a fresh output. Rebuild and compare with `--expect-additions CHARS`. Produce an offline `proof BEFORE AFTER --language uk --out review.html` for a reviewer. For genuinely missing material, identify what must be designed and what needs native review.
4. Report tool versions, paths, digests, checks, unexplained differences and any manual steps. Keep the old job available for rollback. No deployment, external contact or sign-off is implied.

## Work on the collection

Use this route for registered families, OpenType features, source changes or site development. In a trusted checkout of https://github.com/uburuntu/beck-type use a current Git with SHA-256 repository support. Read AGENTS.md and PLAN.md for scope. Run `uv sync --locked`, `./beck list`, then `./beck schema --family ID`, `./beck inspect --family ID` and `./beck plan --family ID` before changing a profile. The CLI prints JSON.

- For Pairwise fitting, pass the user's saved profile with `./beck build --family pairwise --profile FILE.json --out DIR`. For a feature mix use `./beck mix wayline.arrows signal.bars --out DIR`.
- For Wayline, Wayline Narrow or Signal use `wayline`, `wayline-narrow` or `signal`. Start with `./beck check --family ID`, then `./beck build --family ID --out DIR` and `./beck proof --family ID --out DIR`.
- For a registered starter, run `./beck inspect --from plexmono`, then `./beck new my-font --character a` with an unused slug. Edit its generated catalog, following the generated README. Test the changed drawing and a control.
- For a registered release, use `./beck release --family ID --out DIR`, then `./beck verify FILE.zip` and `./beck rebuild FILE.zip --out NEW_DIR`. A workbench kit replays with the Node command above. It has no embedded compiler.
- For a local copy of the editor use `./beck workbench`. For the full site use `./beck site --out FRESH_DIR` with Node installed. Review the generated site and run the repository checks before a requested deployment. The public site is a separate gh-pages branch.
