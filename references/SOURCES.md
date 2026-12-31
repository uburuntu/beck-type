# Reference checkouts

Read [the field guide](README.md) first. These snapshots are optional reading material. Glyphry builds must work without them. Pins record inspected snapshots and carry no ongoing sync obligation. Each row links to the license or the upstream statement at the inspected revision. The label describes that reference, subject to per-file terms. Review [reuse and provenance](REUSE.md) before importing anything.

## Clone only what you need

Run this from the Glyphry root. Replace the two arguments with one or more names from the first column. The default destination is a sibling of the checkout. The command leaves existing directories alone, checks out a detached commit and verifies the revision. It does not run third-party build scripts, initialize submodules or install packages.

```sh
python3 - fontforge/designwithfontforge.com simoncozens/fonts-and-layout <<'PY'
from pathlib import Path
import re
import subprocess
import sys

index = Path("references/SOURCES.md").read_text(encoding="utf-8")
pins = dict(re.findall(r"^\| ([\w.-]+/[\w.-]+) \| `([0-9a-f]{40})` \|", index, re.M))
root = Path.cwd().parent / "glyphry-refs"
for repo in sys.argv[1:]:
    if repo not in pins or ".." in repo.split("/"):
        raise SystemExit(f"Unknown reference: {repo}")
    rev = pins[repo]
    dest = root / repo / rev[:12]
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout",
                        f"https://github.com/{repo}.git", str(dest)], check=True)
        subprocess.run(["git", "-C", str(dest), "checkout", "--detach", rev], check=True)
    head = subprocess.check_output(["git", "-C", str(dest), "rev-parse", "HEAD"], text=True).strip()
    if head != rev:
        raise SystemExit(f"Unexpected checkout at {dest}. Inspect it before continuing.")
    print(dest, head)
PY
```

For the Rust SDK try `googlefonts/fontations harfbuzz/ttf-parser harfbuzz/harfrust`. For pixel builders use `TakWolf/pixel-font-builder michidk/bitmap2ttf fonttools/fonttools`. For output checks use `harfbuzz/uharfbuzz fonttools/fontspector googlefonts/diffenator3`. Inspect local modifications before relying on an existing directory. If the host cannot serve the pin, report it and review a new revision explicitly.

## Reading pins

| GitHub repository | Revision | Terms to inspect | Start here |
|---|---|---|---|
| fontforge/designwithfontforge.com | `7f7c2fd3c9b1c1675a642e3bab8db050035aaa6c` | [CC BY-SA 3.0](https://github.com/fontforge/designwithfontforge.com/blob/7f7c2fd3c9b1c1675a642e3bab8db050035aaa6c/README.md) | **Design With FontForge**. `en-US/Trusting_Your_Eyes.md` and `en-US/Spacing_Metrics_and_Kerning.md`. Try the spacing exercise before pair fixes. |
| simoncozens/fonts-and-layout | `d3642ab46349f9d19105cbdffbaef0adb454438a` | [CC BY-SA 4.0](https://github.com/simoncozens/fonts-and-layout/blob/d3642ab46349f9d19105cbdffbaef0adb454438a/LICENSE) | **Fonts and Layout for Global Scripts**. Read `unicode.md`, `features-2.md` and `layout.md` before changing substitution, positioning or script support. |
| googlefonts/googlefonts.github.io | `0158da7ea9237be35735346b0727cf822c4c946b` | [Apache-2.0](https://github.com/googlefonts/googlefonts.github.io/blob/0158da7ea9237be35735346b0727cf822c4c946b/LICENSE) | **Google Fonts Guide**. `gf-guide/qa.md` explains checking tables and interpreting QA results. Keep Google Fonts onboarding policy separate from client delivery. |
| TakWolf/pixel-font-builder | `19a8402155b685a0db6eb77b966c235ff3d3894f` | [MIT](https://github.com/TakWolf/pixel-font-builder/blob/19a8402155b685a0db6eb77b966c235ff3d3894f/LICENSE) | **Pixel grid to font**. `examples/create.py` sets the grid, metrics, names, `.notdef` and raster. Try `save_ttf` with original cells. Replace all sample author, timestamp and rights values. |
| michidk/bitmap2ttf | `a61bdeec551b2fc8db7b3b62298c549367923fc4` | [MIT](https://github.com/michidk/bitmap2ttf/blob/a61bdeec551b2fc8db7b3b62298c549367923fc4/LICENSE) | **bitmap2ttf**. `bitmap2ttf/src/rects.rs` merges pixels into rectangles. `bitmap2ttf/src/builder/names.rs` sets Regular and Version 1.0. Check the exported names before considering this CLI or library. |
| fonttools/fonttools | `ff8c937ebb9184b7b6223dcc7ebd006de14927f3` | [MIT](https://github.com/fonttools/fonttools/blob/ff8c937ebb9184b7b6223dcc7ebd006de14927f3/LICENSE) | **FontTools**. `Lib/fontTools/fontBuilder.py`, `Lib/fontTools/pens/ttGlyphPen.py` and `Tests/fontBuilder/fontBuilder_test.py`. Use as a baseline for grid outlines and inspect the exported tables. Matches the installable CLI’s 4.69.1 pin. |
| harfbuzz/uharfbuzz | `9d3a16202b83c25cc6f815520794bae29e374f5c` | [Apache-2.0](https://github.com/harfbuzz/uharfbuzz/blob/9d3a16202b83c25cc6f815520794bae29e374f5c/LICENSE) | **uharfbuzz**. `README.md` shows `hb.shape`. Compare glyphs, clusters, advances and offsets in each delivered face. Matches the installable CLI’s 0.57.0 pin. |
| fonttools/fontspector | `7ba937ddeef04dcb459cb002e04121ef3b99cea2` | [Apache-2.0](https://github.com/fonttools/fontspector/blob/7ba937ddeef04dcb459cb002e04121ef3b99cea2/LICENSE) | **Fontspector**. Start at `fontspector-cli/src/main.rs`, `profile-universal/` and `profile-opentype/`. Choose applicable checks. Preserve skips, tool errors and warnings. A foundry-specific profile can give irrelevant failures. |
| googlefonts/diffenator3 | `066a3a6494a839f88228b835449fd3813867549f` | [Apache-2.0](https://github.com/googlefonts/diffenator3/blob/066a3a6494a839f88228b835449fd3813867549f/LICENSE.md) | **Diffenator3**. `README.md` covers `diff3proof` and `diffenator3`. Compare successive files, then test opt-in features and actual target strings explicitly. |
| rosettatype/hyperglot | `12d0c093c800a3966e0fd84f60b492cb670696d3` | [Apache-2.0](https://github.com/rosettatype/hyperglot/blob/12d0c093c800a3966e0fd84f60b492cb670696d3/LICENSE) | **Hyperglot**. `README.md` describes orthographies and `hyperglot-report`. Separate base letters, marks and shaping. Audit test fonts independently. |
| googlefonts/fontmake | `92f6ea76ef4dde359d578738a99bbab5bdec3ef7` | [Apache-2.0](https://github.com/googlefonts/fontmake/blob/92f6ea76ef4dde359d578738a99bbab5bdec3ef7/LICENSE) | **fontmake**. `USAGE.md` covers compiling existing Glyphs, UFO and Designspace sources. Use Beck’s existing build extra for this path. Matches the installable CLI’s 3.12.2 pin. |
| googlefonts/fontations | `d2ffc40a759c7afc6f7f774f423400ec2d43a002` | [MIT](https://github.com/googlefonts/fontations/blob/d2ffc40a759c7afc6f7f774f423400ec2d43a002/LICENSE-MIT) or [Apache-2.0](https://github.com/googlefonts/fontations/blob/d2ffc40a759c7afc6f7f774f423400ec2d43a002/LICENSE-APACHE) | **Fontations**. Inspect tables in `read-fonts/src/lib.rs` and Unicode mapping in `skrifa/src/charmap.rs`. |
| harfbuzz/ttf-parser | `0c7291223fe9e0bc2808f0255cb991066eedd796` | [MIT](https://github.com/harfbuzz/ttf-parser/blob/0c7291223fe9e0bc2808f0255cb991066eedd796/LICENSE-MIT) or [Apache-2.0](https://github.com/harfbuzz/ttf-parser/blob/0c7291223fe9e0bc2808f0255cb991066eedd796/LICENSE-APACHE) | **ttf-parser** (maintenance mode). Compare `examples/font-info.rs` and `Face::glyph_index` for a focused mapping or advance check. |
| harfbuzz/harfrust | `667558cc0ad8c089fb22ff14994b569c5ab3903b` | [MIT](https://github.com/harfbuzz/harfrust/blob/667558cc0ad8c089fb22ff14994b569c5ab3903b/LICENSE) and [Unicode data](https://github.com/harfbuzz/harfrust/blob/667558cc0ad8c089fb22ff14994b569c5ab3903b/LICENSE-UNICODE) | **HarfRust**. See `harfrust/src/lib.rs` and the CLI boundary in `hr-shape/src/lib.rs`. Compare clusters and positions with HarfBuzz on the same face. |
| googlefonts/fontc | `779a36798531ca63a1390c7920b65eb5867d9c3f` | [Root Apache-2.0](https://github.com/googlefonts/fontc/blob/779a36798531ca63a1390c7920b65eb5867d9c3f/LICENSE). [fontc](https://github.com/googlefonts/fontc/blob/779a36798531ca63a1390c7920b65eb5867d9c3f/fontc/Cargo.toml) and [fontir](https://github.com/googlefonts/fontc/blob/779a36798531ca63a1390c7920b65eb5867d9c3f/fontir/Cargo.toml) declare `MIT/Apache-2.0` | **fontc**. `fontc/src/lib.rs` coordinates the compiler. Study intermediate data in `fontir/src/lib.rs`. Check individual files before copying. |
| harfbuzz/harfbuzz | `fbbdd58601307c07e55bd4b1a544ae6477a543c9` | [Old MIT + exceptions](https://github.com/harfbuzz/harfbuzz/blob/fbbdd58601307c07e55bd4b1a544ae6477a543c9/COPYING) | **HarfBuzz**. `util/hb-shape.cc` is a CLI reference when shaping differs between environments. Check subdirectory and Unicode notices separately. |
| googlefonts/Pixelify-Sans | `39df74aba80df8157546034b878e8be1eb565ced` | [OFL-1.1](https://github.com/googlefonts/Pixelify-Sans/blob/39df74aba80df8157546034b878e8be1eb565ced/OFL.txt) | **Pixelify Sans**. `sources/config.yaml` points to `sources/PixelifySans.glyphs`. Compare display rhythm and actual language coverage. A candidate base needs a project-specific rights and rendering check. |
| be5invis/Iosevka | `4595c245ef9920be395831573e848cc36ec47b6a` | [OFL-1.1](https://github.com/be5invis/Iosevka/blob/4595c245ef9920be395831573e848cc36ec47b6a/LICENSE.md) | **Iosevka**. `private-build-plans.sample.toml` demonstrates choices by feature and style. Check the scope of the license on any file you want to reuse. |
| fontra/fontra | `53614b4cd8238f5ed82466daede09a5e2e21e09e` | [GPL v3](https://github.com/fontra/fontra/blob/53614b4cd8238f5ed82466daede09a5e2e21e09e/LICENSE.txt) | **Fontra**. Study the editable layers, sources and axes in `src/fontra/core/classes.py`. Use for comparison. Review compatibility separately before incorporating code. |
| JetBrains/JetBrainsMono | `cd5227bd1f61dff3bbd6c814ceaf7ffd95e947d9` | [OFL-1.1](https://github.com/JetBrains/JetBrainsMono/blob/cd5227bd1f61dff3bbd6c814ceaf7ffd95e947d9/OFL.txt) | **Meridian source**. Compare `fonts/variable/JetBrainsMono[wght].ttf` with the shipped WOFF2 coverage and alternate zero. |
| googlefonts/glyphsets | `0ac0e515473e39247683ed473fd74728671e2364` | [Apache-2.0](https://github.com/googlefonts/glyphsets/blob/0ac0e515473e39247683ed473fd74728671e2364/LICENSE) | **Design repertoires**. Read `Lib/glyphsets/definitions/GF_Cyrillic_Core.yaml` and adjacent profiles. Keep design targets separate from delivery subsets. |
| googlefonts/shaperglot | `887ac23dd1b4d58d876263b2fad5070fc9c66672` | [Apache-2.0](https://github.com/googlefonts/shaperglot/blob/887ac23dd1b4d58d876263b2fad5070fc9c66672/LICENSE.md) | **Shaping tests**. Start at `README.md` and `shaperglot-lib/src/lib.rs`. Run applicable checks for the language under review. |
| visioncortex/vtracer | `959f15608d97d00c088ff2492d50227800f97d12` | [MIT](https://github.com/visioncortex/vtracer/blob/959f15608d97d00c088ff2492d50227800f97d12/LICENSE) | **Optional tracing**. Read `README.md` and `crates/vtracer/src/lib.rs`. Check the trace against the approved sketch and repair counters and tangents. |

If a new revision is deliberately selected, verify its example paths and licensing files. The lock files and source manifests in a shipping project own its actual dependencies.
