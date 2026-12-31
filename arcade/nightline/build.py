"""Build both private Nightline editions and the offline route demo."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from fontTools.ttLib import TTFont


ROOT = Path(__file__).resolve().parent
TTF = "Nightline.ttf"


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def glyphry(*args):
    return json.loads(subprocess.check_output(["glyphry", *args]))


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def validate(font, report, sample):
    expected = set(map(ord, sample)) | {32}
    with TTFont(font) as face:
        ensure(face["head"].unitsPerEm == 1000, "Unexpected design grid")
        ensure(set(face.getBestCmap()) == expected, "Check character coverage")
        for table in face["cmap"].tables:
            ensure(set(table.cmap) <= expected, "Unexpected character mapping")
    run = glyphry("inspect", font, sample)
    ensure(not run["missing_direct"] and not run["shaped_missing"], "Glyph missing")
    ensure(len(sample) == len({g["id"] for g in run["glyphs"]}), "Check glyph count")
    for i, (icon, g) in enumerate(zip(report["icons"], run["glyphs"], strict=True)):
        x0, y0, x1, y1 = g["ink"]
        ensure(g["id"] and g["advance"] == icon["advance"] == 880, "Unexpected advance")
        ensure(
            880 * i < x0 < x1 < 880 * (i + 1) and -50 <= y0 < y1 <= 750,
            f"Check ink bounds for {icon['name']}",
        )
    return run


def edition(out, project, stage):
    """Inspect and proof the actual proposal before accepting it."""
    source = ROOT / "art" / stage
    dest = out / stage
    dest.mkdir()
    patch = dest / "changes.patch"
    save(patch, glyphry("propose", project, "--icons", source / "icons.json"))
    report = glyphry("icons", project, patch, "--proof", dest / "proof.html")
    save(dest / "icons.json", report)
    sample = "".join(report["map"][item["name"]] for item in report["icons"])
    with tempfile.TemporaryDirectory(dir=out) as temp:
        candidate = Path(temp) / "preview"
        preview = glyphry("preview", project, patch, "--fonts", candidate)
        run = validate(candidate / TTF, report, sample)
        ensure(report["sha256"] == preview["sha256"] == run["sha256"], "Proposal mismatch")
    save(dest / "shaping.json", run)
    if stage == "current":
        strip = dest / "tickets.json"
        save(strip, [{"text": sample, "guard": True}])
        spacing = glyphry("clearance", project, patch, "--samples", strip)
        ensure(spacing["candidate_sha256"] == report["sha256"], "Checked a different font")
        ensure(not spacing["protected_scores_moved"], "The ticket moved")
        glyphry("spacing", project, patch, "--samples", strip, dest / "spacing.html")
    applied = glyphry("apply", project, patch)
    rebuilt = glyphry("build", project)
    digest = hashlib.sha256((project / TTF).read_bytes()).hexdigest()
    ensure(
        digest == applied["sha256"] == rebuilt["sha256"] == report["sha256"],
        "Font changed between proof, apply and rebuild",
    )
    for asset in (TTF, "RIGHTS.txt"):
        shutil.copyfile(project / asset, dest / asset)
    glyphry("proof", dest / TTF, sample, dest / "proof.svg")
    return report


def tools(out, report):
    ru = json.loads((ROOT / "ru.json").read_text())
    ensure(
        ru.keys() == report["map"].keys() and all(s.strip() for s in ru.values()),
        "Supply a Russian translation for each icon in ru.json",
    )
    labels = {i["name"]: [i["label"], ru[i["name"]]] for i in report["icons"]}
    codes = {name: f"{ord(report['map'][name]):04X}" for name in labels}
    selectors = "\n".join(
        f'[data-nightline="{key}"]::before {{content:"\\{code}"}}' for key, code in codes.items()
    )
    css = (
        """/* Private design draft. Keep RIGHTS.txt with the font. */
@font-face {font-family:Nightline;src:url("Nightline.ttf") format("truetype");font-display:block}
[data-nightline]::before,.nightline {display:inline-block;font:normal 400 1em/1 Nightline;
  font-synthesis:none;vertical-align:-.1em;text-transform:none;letter-spacing:0}
"""
        + selectors
        + "\n"
    )
    js = (
        """// Private design draft. Load once as a classic script.
const Nightline = (() => {
  const hex = Object.freeze("""
        + json.dumps(codes, indent=2)
        + """);
  function symbol(name) {
    if (!Object.prototype.hasOwnProperty.call(hex, name)) {
      throw new RangeError("Unknown Nightline symbol: " + name);
    }
    return String.fromCodePoint(parseInt(hex[name], 16));
  }
  return Object.freeze({hex, symbol});
})();
"""
    )
    (out / "nightline.css").write_text(css)
    (out / "nightline.js").write_text(js)

    def data(path):
        return "data:font/ttf;base64," + base64.b64encode(path.read_bytes()).decode("ascii")

    app = (ROOT / "app.html").read_text()
    for token, value in {
        "CSS": css.replace("Nightline.ttf", data(out / TTF)),
        "FIRST": data(out / "first" / TTF),
        "JS": js,
        "SKY": (ROOT / "sky.svg").read_text(),
        "LABELS": json.dumps(labels, ensure_ascii=False).replace("<", "\\u003c"),
    }.items():
        app = app.replace("@@" + token + "@@", value)
    ensure("@@" not in app, "Unexpanded app template token")
    (out / "index.html").write_text(app)


def build(out):
    out.mkdir(parents=True)
    project = out / "project"
    glyphry("init", project, "Nightline", "--outline", "--empty")
    first = edition(out, project, "first")["map"]
    cabin = out / "first" / "accepted-cable-car.svg"
    glyphry("redraw", project, "@cable-car", cabin)
    ensure(
        cabin.read_bytes() == (ROOT / "art/first/cable-car.svg").read_bytes(),
        "Redraw lost the editable artwork",
    )
    report = edition(out, project, "current")
    current = report["map"]
    ensure(first.items() <= current.items(), "Existing icon name or code changed")
    old, new = out / "first" / TTF, out / "current" / TTF
    changes = {
        "redrawn": [first["cable-car"]],
        "added": [current[n] for n in current if n not in first],
    }
    tickets = [
        "".join(sorted(first.values())),
        "".join(first[n] for n in ("ticket", "departure", "cable-car", "observatory")),
    ]
    with tempfile.TemporaryDirectory(dir=out) as temp:
        expected, samples = Path(temp) / "expected.json", Path(temp) / "samples.json"
        save(expected, changes)
        save(samples, tickets)
        save(out / "changes.json", glyphry("compare", old, new, expected))
        save(out / "positioning.json", glyphry("compare-text", old, new, "--samples", samples))
    for asset in (TTF, "RIGHTS.txt"):
        shutil.copyfile(out / "current" / asset, out / asset)
    tools(out, report)
    print(f"{len(current)} symbols. SHA-256 {report['sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new output directory")
    build(parser.parse_args().destination)
