"""Make an editable winter café kit in a new directory, starting at the shop sign."""

import argparse
import base64
import html
import json
from pathlib import Path
import shutil
import subprocess
from scenery import scenery

HERE = Path(__file__).resolve().parent
SIGN = HERE.parents[1] / "outlines" / "toovo"
DIGITS = "0123456789"
TIMER = DIGITS + ":"


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def proof_samples():
    return [
        {"text": "00:11", "guard": True, "min_gap": 32},
        {"text": "T:00", "guard": True},
        {"text": "17:59", "guard": True, "min_gap": 32},
        {"text": DIGITS, "guard": True, "min_gap": 32},
        *json.loads((SIGN / "labels.json").read_bytes()),
    ]


def embed(project, output):
    """Use the same TTF in the two offline pages. Carry its notice with it."""
    src = (HERE / "moon-cafe.in.html").read_text(encoding="utf-8")
    marker = "{{TOOVO_TTF_BASE64}}"
    notice = (project / "RIGHTS.txt").read_text(encoding="utf-8").strip()
    if not notice or html.escape(notice) not in src or src.count(marker) != 1:
        raise ValueError("Check the rights notice and font placeholder in the template")
    encoded = base64.b64encode((project / "Toovo.ttf").read_bytes()).decode("ascii")
    (output / "Moon-Cafe.html").write_text(src.replace(marker, encoded), encoding="utf-8")

    edge = ",".join(
        [f"{i}% {i % 2 * 4}px" for i in range(101)]
        + [f"{i}% calc(100% - {i % 2 * 4}px)" for i in reversed(range(101))]
    )
    keys = "".join(f'<button class="key t" data-key="{n}">{n}</button>' for n in "1234567890")
    ticket = (HERE / "register.in.html").read_text(encoding="utf-8")
    for key, value in {
        "SCENERY": scenery(),
        "EDGE": edge,
        "KEYS": keys,
        "FONT": encoded,
        "NOTICE": html.escape(notice),
    }.items():
        marker = f"@{key}@"
        assert ticket.count(marker) == 1
        ticket = ticket.replace(marker, value)
    (output / "Register.html").write_text(ticket, encoding="utf-8")


def make_kit(root, binary):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    root.mkdir()
    project = shutil.copytree(SIGN / "project", root / "Sign")

    # Start from the artist's approved Latin adjustment. Change only
    # Cyrillic Te for the winter sign, then open the pair it crowded.
    latin = save(root / "latin.json", {"TO": -89})
    original = save(root / "summer.patch", run("kern", project, latin))
    run("apply", project, original)
    new = ["--detach", "Т", HERE / "winter.svg"]
    sketch = save(root / "sketch.patch", run("propose", project, *new))
    narrow = run("clearance", project, sketch, "--samples", SIGN / "labels.json")
    assert narrow["concerns"] == 1
    gap = narrow["lines"][1]["pairs"][0]["candidate"]
    assert gap["concern"] == "too_close" and 15 < gap["gap"] < 16
    cyrillic = save(root / "cyrillic.json", {"ТО": -54})
    winter = save(root / "winter.patch", run("propose", project, *new, "--kern", cyrillic))
    fixed = run(
        "clearance",
        project,
        winter,
        "--samples",
        SIGN / "labels.json",
        "--proof",
        root / "winter.svg",
    )
    assert fixed["concerns"] == 0
    assert 46 < fixed["lines"][1]["pairs"][0]["candidate"]["gap"] < 47
    assert run("apply", project, winter)["sha256"] == fixed["candidate_sha256"]

    # The private preview, downloaded patch and final build all start
    # from this same sign. Leave a copy untouched for later comparisons.
    project = shutil.copytree(project, root / "Toovo")
    pages = []
    for c in TIMER:
        name = "colon" if c == ":" else c
        pages.extend(["--add", c, HERE / "digits" / f"{name}.svg"])
    proposal = run("propose", project, *pages, "--tabular", DIGITS)
    patch = save(root / "digits.patch", proposal)
    preview = root / "Preview"
    proof = run("preview", project, patch, "--fonts", preview)
    assert proof["targets"] == list(TIMER) and proof["protected"] == 7
    samples = save(root / "labels.json", proof_samples())
    run("spacing", project, patch, "--samples", samples, root / "Studio.html")

    matrix = [{"text": "".join(c + b for b in TIMER), "min_gap": 32} for c in TIMER]
    pairs = save(root / "matrix.json", proof_samples() + matrix)
    review = run("clearance", project, patch, "--samples", pairs, "--proof", root / "gaps.svg")
    assert review["baseline_additions"] == TIMER and review["candidate_sha256"] == proof["sha256"]
    assert not review["concerns"] and not review["protected_scores_moved"]
    gaps = {
        p["pair"]: p["candidate"]["gap"]
        for line in review["lines"]
        for p in line["pairs"]
        if all(c in TIMER for c in p["pair"])
    }
    assert len(gaps) == 121 and min(gaps.values()) >= 32
    save(root / "clearance.json", review)
    embed(preview, root)
    result = run("apply", project, patch)
    assert result["sha256"] == proof["sha256"]
    font = project / "Toovo.ttf"
    trial = (preview / "Toovo.ttf").read_bytes()
    assert font.read_bytes() == trial
    run("build", project)
    assert font.read_bytes() == trial
    assert (project / "RIGHTS.txt").read_bytes() == (preview / "RIGHTS.txt").read_bytes()
    comparison = run(
        "compare-text", root / "Sign" / "Toovo.ttf", font, "--samples", SIGN / "labels.json"
    )
    assert comparison["changes"] == [] and comparison["advances"] == [[3507, 3507], [3557, 3557]]
    save(root / "names.json", comparison)
    print(
        f"Both signs and {len(gaps)} timer pairs checked. Closest pair {min(gaps, key=gaps.get)} at {min(gaps.values()):.2f} units."
    )
    print(f"Open {root / 'Moon-Cafe.html'}, {root / 'Register.html'} or {root / 'Studio.html'}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    make_kit(args.directory, args.binary)
