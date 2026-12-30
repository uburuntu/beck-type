# Beck for font maintainers

Keep the existing source tree and release process while you try one job alongside it. Start with the font you ship today. Beck can inspect and check finished TTF, OTF, WOFF and WOFF2 files, compile trusted Glyphs, UFO and Designspace sources and prepare an offline review. This CLI runs independently of the Beck collection and browser workbench.

## Install from a reviewed checkout

Use Python 3.11 or newer and [uv](https://docs.astral.sh/uv/). From the root of the Beck Type checkout, run the following commands. Set the first path to a fresh environment. A local wheel with the build extra works in place of the toolkit directory.

```sh
uv venv --python 3.12 "$HOME/.venvs/beck"
uv pip install --python "$HOME/.venvs/beck/bin/python" './toolkit[build]'
export PATH="$HOME/.venvs/beck/bin:$PATH"
beck describe
```

For binary inspection and checking, omit `[build]`. For a locked compiler from the checkout, use `/path/to/beck-type/beck project` in place of `beck`. The repository's `./beck` alone manages its sample collection. There is no package index release. Record the checkout revision and keep the lock file with your build environment.

## Start with a finished file

In the font repository, replace the paths with yours. `inspect` reports gaps without failing the command. Only require languages you intend to support. `init` creates `beck.json` and refuses to overwrite it. Omit `--pin` for sources expected to change.

```sh
beck inspect fonts/Regular.ttf --language uk --language bg
beck init fonts/Regular.ttf --language uk --license OFL.txt --pin
beck plan
beck check
beck build --out candidate
beck check --artifacts candidate --baseline previous
```

Commit the reviewed project file. Pass a project path after `plan`, `check` or `build` to run elsewhere. Source and license paths resolve from its directory. Output and artifact arguments resolve from the caller. Baseline directories contain the expected output filenames at their root. The project inputs must be present for all three commands.

## Compile editable sources

Use a separate project for the source build. Supply a license file that covers the outputs. Check authorship, reserved names, notices and redistribution rights yourself. Only build reviewed sources in a disposable environment. A source can contain compiler instructions or reference other files. Beck stages declared sources and Designspace UFO masters. It provides no sandbox. External includes, packages, custom plugins and absolute paths are outside the supported contract.

```sh
beck init sources/Regular.ufo --project source.json --license OFL.txt --web woff2
beck plan source.json
beck build source.json --out first
beck build source.json --out second --baseline first
beck check source.json --artifacts second
```

For quadratic UFOs already free of overlaps, add `--keep-overlaps` to `init`. Check the upstream settings first. A Glyphs or Designspace input defaults to variable TTF. Pass `--instance "My Family Regular"` for a static instance. Edit `file` for a different basename or static OTF output. To compare archives exactly, run the second build with identical arguments apart from its output path, including the same baseline setting. Compare `archive_sha256` or run `cmp first/fonts.zip second/fonts.zip`.

## Write the contract

A working example for a family with contextual programming ligatures follows. Replace the metrics, glyph names and examples with your own. No feature or language is required by default.

```json
{
  "version": 1,
  "family": "Fira Code",
  "license": "LICENSE",
  "epoch": 1796072570,
  "checks": {
    "fixed_pitch": true,
    "widths": [0, 1200],
    "upem": 2000,
    "languages": ["uk", "ru"],
    "features": ["calt"],
    "cases": [
      {"id": "arrow", "text": "->", "feature": "calt", "expect": "change",
       "preserve_positions": true, "on_glyphs": ["hyphen_start.seq", "greater_hyphen_end.seq"]},
      {"id": "plain", "text": "axb", "feature": "calt", "expect": "same"}
    ]
  },
  "targets": [
    {"source": "FiraCode.glyphs", "file": "FiraCode-Regular.ttf",
     "instance": "Fira Code Regular", "hint": "ttfautohint", "web": ["woff", "woff2"],
     "checks": {"weight": 400}}
  ]
}
```

- `version` and a nonempty `targets` array are required. Unknown keys, duplicate checks, output collisions and paths outside the project fail. `epoch` sets SOURCE_DATE_EPOCH, default 1577836800. `family` matches the preferred family name. Each target declares `source`, a flat output `file` and optional `sha256`. A UFO digest covers all regular files by relative path. A Designspace pin covers its XML only. Review the separate master digests in `inputs`.
- Each TTF or OTF can add `web` formats. An existing binary keeps its format. For editable sources choose a static instance, a standalone UFO or `"variable": true`. Variable Glyphs targets can specify `"exclude_instances": ["Retina"]`. Use `"keep_overlaps": true` where the source requires it. Explicit hint policies are `ttfautohint` for static TTFs and `nonhinting` for variable TTFs without hint programs. Otherwise the compiler uses its source defaults.
- Global and per-target languages, features and cases accumulate. A target overrides individual metric expectations. `widths` allows every listed advance across all glyphs at default axes. `features` checks GSUB and GPOS tags. A case tests actual HarfBuzz behavior with a tag off and on. Set `expect` to `same` or `change`. Use synthetic text. Reports include glyph IDs and positions. Optional `language`, `at` (for example `{"wght": 700}`), `preserve_positions` and `on_glyphs` constrain the run. Named outputs need retained glyph names.
- Reports are JSON on stdout. Check the process exit status first. Zero means success, one indicates a failed check or operation and two indicates invalid arguments. Read `error.code`, `fonts[].issues` or restoration `blockers`. An unsuccessful compile or check publishes no candidate. Use a fresh directory for each attempt.
- Successful builds write all checked fonts, an unchanged license as `LICENSE.txt`, a `build.json` report and a deterministic `fonts.zip` containing those files. Store the archive digest separately. Keep your sources and manifest in version control. Compare rebuilt bytes in your own pinned environment.

## Review a change

```sh
beck compare previous/Regular.ttf candidate/Regular.ttf
beck proof previous/Regular.ttf candidate/Regular.ttf --language uk --out review.html
```

`compare` exits one on changes to mapped drawings, advances, selected names, metrics, axis definitions, named instances or feature tags. It samples defaults, shared axis endpoints and named locations when axes match. `--allow-additions` accepts all new mappings, so review the inventory. Check hints, unencoded alternates, layout rules, intermediate values and external application behavior separately. Use `check --baseline` to apply the comparison to every output. Retain the previous artifacts and revert the build job if any change is unexplained.

For a missing Ukrainian letter, start with `beck inspect` on each affected style. Check the [repertoire definitions](REPERTOIRES.md) and distinguish missing source drawings from export failures. For lost glyphs from the same master, use a trusted, licensed reference and a fresh sibling directory. Repeat for every affected master, keeping the originals.

```sh
beck restore sources/Regular.ufo --reference prior/Regular.ufo --chars ҐґЇї
beck restore sources/Regular.ufo --reference prior/Regular.ufo --chars ҐґЇї --out sources/Recovered.ufo
```

Read the [repair limits](RESTORE.md). Build a separate project pointing at the recovered source, compare it with the reference and damaged builds, and inspect the offline proof. Check spacing, decomposition, mark attachment, localization and italic forms with native readers before signing off. For a genuinely new drawing, stop at the design brief. Never import unrelated outlines to fill a coverage count.
