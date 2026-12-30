# Can a maintainer replace a build step?

These are engineering trials on pinned upstream sources. None of the upstream projects has been asked to adopt Beck. Start with the [standalone guide](../../toolkit/beck_cli/). The [project files](#repeat-a-trial) contain the actual metrics, contextual examples and feature names. No upstream font is vendored here.

## Results

| Project and revision | Accepted outputs | Same-source control |
|---|---|---|
| [Fira Code](https://github.com/tonsky/FiraCode/tree/5374c782344b36eaf1dda39247f9140bc653aa98) · [project](fira-code.json) | Six OTFs, six hinted TTFs, one variable TTF, five WOFFs and five WOFF2s | All 13 desktop files byte-identical to the unmodified upstream script. All 10 web files match every decoded table after excluding only the container-dependent head checksum adjustment. Compressed bytes differ. |
| [Fira Code custom](fira-variant.json) · same revision | Regular TTF and WOFF2 with cv01 and ss02 enabled by default through calt | The TTF matches the independently compiled upstream custom source byte for byte. All 4,390 exported source layers passed the width check. The WOFF2 is a Beck regression fixture. |
| [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono/tree/19371302b95d218af43299bce79ddbddd0bc364d) · [project](jetbrains-mono.json) | Regular TTF and WOFF2 | The Glyphs TTF matches a separate direct fontmake invocation byte for byte. |
| [Roboto Mono](https://github.com/googlefonts/RobotoMono/tree/7bf0b33178844cc7d0c9915b746ece1be7f46bea) · [project](roboto-mono.json) | Upright Regular and variable TTFs and matching WOFF2s | Both TTFs match separate direct fontmake invocations byte for byte. The standalone quadratic UFO requires the upstream choice to keep overlaps. |

Independent clean builds of the three main projects produced identical full ZIPs within each pair. The [recorded controls](controls.json) distinguish the unmodified upstream build, direct fontmake checks and Beck-generated web references. The latter check regressions only. Neither JetBrains Mono nor Roboto Mono underwent a comparison against its entire upstream release pipeline.

Linux x86-64, CPython 3.12.14 and the [locked build environment](../../toolkit/uv.lock) were used. The checks cover the specified versions. No cross-platform identity claim is implied.

## Repeat a trial

Use a fresh, reviewed, detached checkout of the revision in the results table. The example assumes an installed [maintainer CLI](../../toolkit/beck_cli/) and starts at the root of Beck Type. Use a clean, disposable working directory for upstream scripts. Do not run a release or tag action.

```sh
source_repo=/path/to/FiraCode
project=fira-code
cp -n "qa/projects/$project.json" "$source_repo/beck.json"
beck plan "$source_repo/beck.json"
beck build "$source_repo/beck.json" --out dist/candidate-a
beck build "$source_repo/beck.json" --out dist/candidate-b
beck check "$source_repo/beck.json" --artifacts dist/candidate-b --baseline dist/candidate-a --match bytes
UV_PROJECT_ENVIRONMENT="$PWD/.venv-project" uv run --locked --project toolkit --extra build python qa/projects/replay.py "$project" dist/candidate-a --repeat dist/candidate-b
```

Choose fresh paths and the appropriate project ID for each trial. For the Fira variant use a separate clean checkout with its `features/` directory. The [replay script](replay.py) checks all source and license digests in the build report, the project digest, declared output set, license bytes, archive member hashes, recorded controls and optionally the entire second ZIP. It performs no downloads. Review a changed control against its upstream process before updating the record.

## Fira Code reference procedure

Use the 7.0 development source at the specified revision. The published 6.2 archive has different outlines, units per em and coverage. Its digests cannot serve as this control.

1. Install the [upstream requirements](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/requirements.txt) in an independent environment. The control used native ttfautohint 1.8.4, woff2_compress and sfnt2woff-zopfli. Set `SOURCE_DATE_EPOCH=1796072570`, `PYTHONHASHSEED=0` and `TZ=UTC`.
2. In a disposable clone run the unmodified [build script](https://github.com/tonsky/FiraCode/blob/5374c782344b36eaf1dda39247f9140bc653aa98/script/build.sh) without arguments. It replaces output directories. Copy the 23 font files from `distr` into a fresh flat control directory using their unique filenames. Run `beck check beck.json --artifacts candidate --baseline control --match tables` from the Beck project's directory, supplying the real directory paths. This compares each decoded table, mapped outlines, positions and selected metadata. The project itself runs 167 HarfBuzz feature tests across all outputs.
3. For the separate variant, use `./script/build.sh -g -f ss02,cv01,ss02 -n features`, then `fontmake -g 'Fira Code cv01 ss02.glyphs' -o ttf --output-path Custom-Regular.ttf -i '.* Regular'`. This control is unhinted. Compare the named default glyphs of a, <= and -> and an unchanged b. The Beck recipe accepts literal single substitutions only.
4. For the other desktop controls use the same timestamp and fontmake 3.12.2. Run `fontmake -g sources/JetBrainsMono.glyphs -o ttf --output-path JetBrainsMono-Regular.ttf -i '^JetBrains Mono Regular$'`, `fontmake -u sources/RobotoMono-Regular.ufo -o ttf --keep-overlaps --output-path RobotoMono-Regular.ttf` or `fontmake -m sources/RobotoMono.designspace -o variable --output-path RobotoMono-VF.ttf` in the appropriate disposable clone.

The Beck and upstream Fira sets each passed OpenType Sanitizer 9.2.0 on 23 files and a separate one-off 644 exact shaping assertions covering contextual sequences, feature controls and Vietnamese composition. The persistent comparisons are the project cases, source hashes and binary or decoded table controls. OTF and TTF must compile independently. A combined invocation removed all 1,017 Regular TTF composites.

**Remaining differences.** The controlled ZIP contains flat fonts, the original license and a build report. Upstream distribution resources, specimen, CSS, version changes, tag automation and publishing remain outside the job. Native compressor output is not reproduced. The optional FontBakery universal profile on upstream Regular reported five failures covering script tags, Windows metrics, integer ppem, nested components and transformed components. Retain existing quality gates and review these issues explicitly. A byte match preserves upstream faults too.

## Ukrainian restoration trial

A fresh agent received a wheel, its documentation, a damaged copy of the upright Roboto Mono sources and trusted earlier masters. It received no implementation or suggested commands. The exercise took about six minutes. Thin, Regular and Bold each lost two direct outlines and two composites, ҐґЇї. Direct Ukrainian alphabet coverage fell from 66 to 62 letters. The Cyrillic repertoire was already part of this design.

- The agent restored the three UFOs exactly and preserved all 12,134 original input file hashes. Both rebuilt formats were byte-identical to a fresh reference build. Independent checks confirmed the 1,002 surviving glyphs retained drawings, advances and variation data. The only new mappings were the four expected ones. The trial covered upright sources only.
- The agent needed separate commands to stage the masters, check the exact new mappings and investigate a false alarm about missing combining marks. The [updated workflow](../../toolkit/beck_cli/README.md#recover-a-variable-family) restores a whole Designspace in one transaction, checks exact additions, and separates direct coverage from NFC and NFD shaping. All 20 Ukrainian spelling comparisons passed in each repaired format across five weights. Combining diaeresis and breve still lack standalone mappings.
- To repeat the failure, work in copies. Keep the original UFOs under `prior/` and place the upright Designspace, its three UFOs and the license under `sources/`. Remove the four GLIFs indexed by `uni0490`, `uni0491`, `uni0407` and `uni0457` and their entries from each copied `glyphs/contents.plist`. Follow the guide using RobotoMono in place of Example. Keep the project license at the manifest root or adjust its relative path. Rebuild with the same timestamp, compare against the approved reference with `--match bytes`, and inspect the offline proof.

## Rehearse the handoff on both styles

The italic follow-up recovered the same four characters in the Thin Italic, Italic and Bold Italic masters. Its TTF and WOFF2 matched a clean rebuild exactly. The mapped count went from 870 to 874 with no changed advances or outlines among existing mappings. An early rehearsal incorrectly enforced 1,229 units for both styles. The italic source requires 1,202, so the fixture checks each style independently. Both formats passed all 20 Ukrainian spelling comparisons.

[Rehearse the handoff](recovery.py) with an installed wheel, Git and the pinned Roboto Mono checkout. Use a fresh work directory outside both repositories. This harness intentionally removes drawings only in a disposable copy. It builds clean and damaged controls, checks that both styles fail the right requirements, restores all six masters and applies a separate binary-safe patch for each to another damaged copy. It verifies every source digest before building the patched copies and requires byte identity against the clean fonts. Inspect the two resulting HTML proofs. Keep the license with any shared files.

```sh
uv run --locked python qa/projects/recovery.py /path/to/RobotoMono /path/to/fresh-trial --beck "$HOME/.venvs/beck/bin/beck"
```

The first successful replay applied six patches changing exactly 30 files. The six index changes and 24 restored drawings reproduced every original master digest. All four variable TTF and WOFF2 files matched the clean reference builds byte for byte. The four outputs passed 80 Ukrainian normalization comparisons in total. The first harness run is internal evidence. A designer still needs to assess localized forms, anchors, kerning and rendering in use.

**Stop before adoption** if the repertoire is genuinely new, sources are incompatible or any difference remains unexplained. Keep the current release and parallel job intact. Revert the CI change to resume the old pipeline. New drawing quality, italic forms, layout in applications, native-reader sign-off and continued maintainer use remain open.
