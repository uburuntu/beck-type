"""Reopen a soup recipe font twice. Keep the seed and add nonbreaking quantities."""

import json
import re
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "protected.json"
BASE = "0acb090c2325bc471860b8ac926c1ab7a5b45d8d8cea9af9d03f7c2f16dce9d4"
END = "73d2b6253d9de1f5962c1567a5d81c4bb0edf1e4b75e332e6ae3912791d1eb8d"
BLANKS = {"\u00a0": 254, "\u202f": 140, "\u2007": 560}


def run(*args):
    p = subprocess.run(["glyphry", *args], check=False, capture_output=True)
    assert not p.returncode, (args, p.stderr, p.stdout[:800])
    return json.loads(p.stdout)


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")
    return path


def verify(old, new, plan, report):
    result = run(
        "check",
        old / "Sorrel.ttf",
        new / "Sorrel.ttf",
        plan,
        "--samples",
        SAMPLES,
        "--proof",
        report,
    )
    assert result["matches"] and result["checked"] == 157
    assert (old / "art/u0030.svg").read_bytes() == (new / "art/u0030.svg").read_bytes()
    retained = json.loads((new / "outline.json").read_bytes())["kern"]
    assert len(retained) == 2055
    assert retained == json.loads((old / "outline.json").read_bytes())["kern"]
    print(report.name, result["actual"]["changes"], result["checked"], flush=True)


def revise(root, start):
    base = root / "Control.html"
    assert run("pack", start, base)["sha256"] == BASE
    new = root / "Revised"
    run("unpack", base, new)
    before = root / "before.svg"
    assert run("redraw", new, "--sheet", before)["independent"] == ["0"]
    arm = (HERE / "arm.svg").read_text().splitlines()[1]
    changed, n = re.subn(r'<g id="e">.*?</g>', lambda _: arm, before.read_text())
    assert n == 1
    after = root / "after.svg"
    after.write_text(changed)
    patch = root / "arm.json"
    sketch = run(
        "sketch",
        new,
        after,
        "--from",
        before,
        "--strict",
        "--samples",
        SAMPLES,
        "--sizes",
        "17,52",
        "--proof",
        root / "Arm.png",
        "--patch",
        patch,
    )
    assert sketch["samples"]["complete"]
    assert run("apply", new, patch)["sha256"] == END
    verify(start, new, HERE / "plan.json", root / "Revision.html")
    return new


def quantities(root, new):
    kit = root / "Handoff.html"
    assert run("pack", new, kit)["sha256"] == END
    reader = root / "Reader"
    run("unpack", kit, reader)
    manifest = reader / "outline.json"
    manifest.write_text(
        manifest.read_text().replace(
            "{", '{\n  "spaces": ' + json.dumps(BLANKS) + ",", 1
        )
    )
    output = run("build", reader)
    plan = write(
        root / "extra.json",
        {"version": 1, "added": list(BLANKS), "preserve_ink_bounds": True},
    )
    verify(new, reader, plan, root / "Added.html")
    with TTFont(reader / "Sorrel.ttf") as font:
        cmap = font.getBestCmap()
        for c, w in BLANKS.items():
            name = cmap[ord(c)]
            assert font["glyf"][name].numberOfContours == 0 and font["hmtx"][name] == (
                w,
                0,
            )
        assert {font["hmtx"][cmap[ord(c)]][0] for c in "0123456789"} == {560}
    clearance = run("clearance", reader, "--all-pairs", "--min-gap", "30")
    assert clearance["coverage"]["checked"] == 49600 and not clearance["concerns"]
    package = root / "Reader.html"
    assert run("pack", reader, package)["sha256"] == output["sha256"]
    assert run("unpack", package, root / "Returned")["sha256"] == output["sha256"]


def main(root):
    root.mkdir()
    start = root / "Control"
    run(
        "init",
        start,
        "Sorrel",
        "--outline",
        "--empty",
        "--page",
        "-220",
        "950",
        "--space",
        "254",
        "--cap-height",
        "690",
    )
    sheet = root / "sheet.json"
    run(
        "sketch",
        start,
        HERE / "refined.svg",
        "--strict",
        "--proof",
        root / "Sheet.png",
        "--patch",
        sheet,
        "--tabular",
        "0123456789",
    )
    run("apply", start, sheet)
    for kind, key, src in [("propose", ["0"], "seed.svg"), ("kern", [], "fit.json")]:
        patch = write(root / (kind + ".json"), run(kind, start, *key, HERE / src))
        run("apply", start, patch)
    new = revise(root, start)
    quantities(root, new)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
