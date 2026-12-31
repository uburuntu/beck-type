"""Reopen the illustrator's six masters and install only the four approved versions."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True)
PROJECT = OUT / "project"
FONT = PROJECT / "AlderBark.ttf"
# Independent builds from manually separated pages, including two rejected versions.
TRIAL = {
    "01": "dd1940aca912dba6bbd23efb6cfa9308bc5b5ec59c3771292edffaa4c595d678",
    "02": "b67215a357cb9eb971a01420c470fd7bbf38ffb693ff24934e3c54e8a49ae5ac",
    "03": "ddf669f0a6ec603a85e0e611cb0c05c6787f22c35404593cb32fbd4b028b31f1",
    "04": "dc6e002c67d82c1e38864f8ea0f4df19fef913b27ede06bb010e678ca6174032",
    "05": "cd656e4c2eca510ad822e6c71ef348745b1a64c9ba371fce9a816418f5a3a8cc",
    "06": "a9daf92eeb332eda8c550f29dbbcd8d940501c56486225763f34ad9a6ee726db",
}


def glyphry(*args, save=None):
    data = subprocess.check_output(["glyphry", *args])
    if save:
        (OUT / save).write_bytes(data)
    return json.loads(data)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    glyphry("init", PROJECT, "Alder Bark", "--outline", "--empty")
    current = None
    labels = ROOT / "labels.json"
    all_labels = ROOT / "all.json"
    for stage, expected in TRIAL.items():
        new = ROOT / "masters" / ("06-rejected.svg" if stage == "06" else f"{stage}.svg")
        opts = (
            ["--from", OUT / f"{current}.svg"]
            if current
            else ["--cutout", "white", "--kern", ROOT / "fit.json"]
        )
        if stage == "05":
            opts += ["--kern", ROOT / "fit-ext.json"]
        patch = OUT / f"{stage}.patch"
        glyphry("propose", PROJECT, "--sheet", new, *opts, save=patch)
        candidate = OUT / stage / FONT.name
        glyphry("preview", PROJECT, patch, "--fonts", candidate.parent)
        assert sha(candidate) == expected, f"Font differs at {stage}"
        if stage in ("02", "04", "05", "06"):
            report = glyphry(
                "sheet",
                PROJECT,
                patch,
                "--samples",
                all_labels if stage >= "05" else labels,
                "--proof",
                OUT / f"{stage}.html",
                save=f"{stage}-sheet.json",
            )
            assert report["sha256"] == expected and report["original_sha256"] == TRIAL[current]
            if stage == "02":
                assert [r["group"] for r in report["groups"] if r["change"] == "detached"] == ["О"]
            if stage == "06":
                assert [r["group"] for r in report["groups"] if r["change"] == "kept"] == ["О"]
        if current:
            check = {"04": [ROOT / "expected.json"], "05": [ROOT / "expected-ext.json"]}.get(
                stage, []
            )
            diff = glyphry("compare", FONT, candidate, *check, save=f"{stage}-changes.json")
            if stage == "03":
                assert diff["metric_details"] == {
                    "И": {"advance": [695, 695], "left_side_bearing": [34, 33]}
                }
            elif stage == "06":
                assert len(diff["changes"]["redrawn"]) == 17 and not diff["changes"]["metrics"]
            elif stage == "02":
                assert diff["changes"]["redrawn"] == ["О"]
            layout = glyphry(
                "compare-text",
                FONT,
                candidate,
                "--samples",
                all_labels if stage == "06" else labels,
                save=f"{stage}-positions.json",
            )
            assert layout["matches"]
        if stage in ("03", "06"):
            print("Declined", stage, "keeping", current)
            assert sha(FONT) == TRIAL[current]
            continue
        glyphry("apply", PROJECT, patch)
        assert sha(FONT) == expected
        copy = OUT / f"{stage}.svg"
        glyphry("redraw", PROJECT, "--sheet", copy)
        assert copy.read_bytes() == new.read_bytes()
        print("Accepted", stage, expected, flush=True)
        current = stage
    assert current == "05"
    assert glyphry("build", PROJECT)["sha256"] == TRIAL["05"]
    gaps = glyphry(
        "clearance", PROJECT, "--samples", all_labels, "--proof", OUT / "gaps.svg", save="gaps.json"
    )
    assert gaps["concerns"] == 0
    assert len(json.loads((PROJECT / "outline.json").read_text())["kern"]) == 18
    screens = OUT / "screens"
    subprocess.run([sys.executable, "-B", ROOT / "illustrate.py", FONT, screens], check=True)
    assert (
        sha(screens / "en.svg")
        == "c3e570342711da7a81e9af527e94753fa5770f9efd04aecff87b9c0c9aa10459"
    )
    assert (
        sha(screens / "ru.svg")
        == "efce3a42ae42986165fc9040e2579c8b8ce1fd16c24f2101807168a3d54d03bb"
    )
    print("All six fonts and both illustrated screens match the artist’s originals.")


if __name__ == "__main__":
    replay()
