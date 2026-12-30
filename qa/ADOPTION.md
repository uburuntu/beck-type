# The first 15 minutes

The [release handoff](HANDOFF.md) starts with a finished design. This test starts with a reader and a blank project.

Two independent agents acting as first-time designers completed the brief within 15 minutes, including dependency setup. The first designer made **Beck Fen Margins** in 3m 32s. A second designer used the revised toolkit to make **Beck Sedge** in 3m 27s. [Replay their designs](#replay-both-designs) or use the protocol below with a new participant.

## Brief

> Create and name a new font for a collection of natural history field notes. Choose a letterform that genuinely changes a reader’s experience of the text, beyond the out-of-the-box demo. Use your own realistic short specimen and an unchanged comparison. Show the difference, check the working font, and hand off an interactive proof somebody else can open offline along with a reproducible delivery of your design.

## Run the trial

Give a first-time participant a clean source snapshot, Python and uv, an empty dependency cache and a place to leave the delivery. Give an agent a new session without history. Share only the brief, location, timing and rules. Keep the observer’s notes out of the participant’s instructions.

Start the clock **before reading**. Allow 900 seconds total, including setup, retries and packaging. Record setup separately inside that total. The participant may use project documentation, generated instructions, the product interface and editable files identified there. No reading the implementation, outside tutorials, peer help or prebuilt artifacts. Leave the delivery locally. Stop on handoff or at the deadline, even if incomplete.

Record the revision, environment, first working output, customized font, comparison, handoff, errors and recovery. Preserve the original result when changing the toolkit. Use another first-time participant to evaluate the changes.

## Review the delivery

After the timer stops, inspect the actual TTF and decoded WOFF2, the chosen character and nearby unchanged text. Exercise the offline comparison, edit the text and check a real download. Recreate the delivered ZIP from only its documented inputs. Count only what the participant delivered within the limit. Keep independent verification time separate. A simulated designer gives evidence about the workflow. The roadmap’s human adoption question needs a first-time human participant.

## Observations

Each trial used the same brief, a fresh agent without conversation history, a separate clean snapshot and an empty uv dependency cache. Linux, Python 3.12.14 and uv 0.13.9 were already installed. The clock includes reading, dependency downloads, design, testing and preparation of files. It excludes the observer’s verification and any later revision. The results measure two agent sessions. Differences in pacing, system load and how much evidence each participant prepared make these poor speed benchmarks.

| Milestone from the start | Fen Margins · [012c4f9](https://github.com/uburuntu/beck-type/tree/012c4f9) | Sedge · [5a8f94a](https://github.com/uburuntu/beck-type/tree/5a8f94a) |
|---|---:|---:|
| First documentation | 3s | 2s |
| Empty-cache dependency setup | 8–10s (2s) | 6–9s (3s) |
| First working project | 26s | 31s |
| First build with the intended drawing | 80s | 31s |
| Build with the designer’s own passage | 80s | 47s |
| First comparison of the two custom variants | 96s | 88s |
| Source-only ZIP rebuild by participant | 137s | 151s |
| Complete handoff | **212s** | **207s** |

### Beck Fen Margins

The first designer chose a single-storey **a** to suggest handwritten survey notes. Try *Grey wagtail* and *Motacilla cinerea*. In the delivered seven-line comparison, all 16 lowercase a’s changed outline. None of the 156 clusters changed position. All 29 characters in the separate control line remained unchanged.

The [original build](https://github.com/uburuntu/beck-type/tree/012c4f9) had no discoverable list of starter alternates. The participant used `diff --feature ss01` to find `a.alt01`, edited the generated catalog and separately assembled an A/B proof and B release. A three-row editor hid part of the field note on a phone. The participant broke long lines manually for the 48 px report and looked for `REBUILD.md` before finding `README.md` inside the ZIP.

The observer regenerated all 734,885 bytes of the original archive using its compiler and profile. Of 930 code points, only U+0061 changed its mapping in the TTF and decoded WOFF2. The browser’s A and B font downloads matched the two inputs to the report. The ZIP’s SHA-256 was `dc53e685026883164331efc16290c22be39e16df08ade951ceb22d8f60163911`.

### Changes before the repeat

- [Source inspection](../toolkit/README.md#create-a-working-family) now lists complete, checked catalog entries. Choose a drawing by character when creating a project. Invalid samples identify the field to repair.
- The [proof](../toolkit/templates/starter.js) grows with ordinary passages. It shows the changed example and unchanged control, remembers the draft locally and honors the selected default. The ZIP includes that A/B proof as `comparison.html` alongside the single-font specimen and named rebuild guide.
- The [difference report](../toolkit/diff.py) marks scrolling regions and offers paired wrapping. Measurements still use the original lines.
- A separate review found that a previously saved switch could silently change meaning after editing the catalog. [New profiles](../toolkit/README.md#keep-a-saved-choice-stable) pin the source and mapping. Checks cover accented neighbors that would be affected by enabling the entire upstream stylistic set.

### Beck Sedge

The second designer used the [revised toolkit](https://github.com/uburuntu/beck-type/tree/5a8f94a) to select a single-storey **g** directly. The first named build already had the desired drawing. Only `catalog.json` changed to introduce the observation and comparison. The alternate appears three times in *wood frog eggs* and seven times in the passage. *wood duck nest* stayed pixel-identical across A and B in the browser.

The observer compared the shipped fonts with the source and found only U+0067 remapped in both formats. Every tested advance and offset stayed fixed. The source-only rebuild matched all 1,155,622 bytes. Recreating the project from its catalog in a separate clean checkout produced the same ZIP. Its SHA-256 was `4386d85b3943df440ba5413203984dfe8ba8038781b3fd54a1e5a38acb0707e3`.

Both sessions encountered a browser policy that blocks direct `file://` navigation. The checks loaded the unchanged HTML into offline Chromium tabs. This verifies embedded fonts and controls without network access. Opening files by double-click on a reader’s own machine remains a useful human check.

## Replay both designs

The [Fen Margins catalog](../examples/field-notes/fen-margins.json) and [Sedge catalog](../examples/field-notes/sedge.json) preserve the designs. Use a fresh development checkout. These commands create two new projects and replace only their untouched starter catalogs. Each proof includes both fonts and lets you download either one. Each release packages B and a comparison of A and B.

```sh
set -eu
uv sync --locked
for project in fen-margins sedge; do
  ./beck new "$project"
  cp "examples/field-notes/$project.json" "families/$project/catalog.json"
  ./beck check --family "$project"
  ./beck proof --family "$project"
  ./beck release --family "$project" --out "dist/$project"
done
```

Open `dist/fen-margins.html` and `dist/sedge.html`. Replays use the local toolkit. Fen Margins originally used the older profile and separate comparison, so its replay has a new archive digest. Use the compiler shipped inside an original release to repeat that exact build.

The [scaffold tests](../tests/test_scaffold.py) rebuild from an isolated compiler snapshot. With Playwright Chromium installed, run the [browser checks](../tests/starter_browser.py) on these trusted, locally generated archives.

```sh
uv run --locked --with playwright==1.62.0 python tests/starter_browser.py dist/fen-margins/*.zip dist/sedge/*.zip
```

These two projects adapt existing IBM Plex Mono Regular drawings. The trials leave original outline design, unfamiliar operating systems, installation of prerequisites and unaided human onboarding unmeasured.
