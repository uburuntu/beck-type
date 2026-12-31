"""Extend the evening-star Naxos project, make a map and try a new Greek rho."""

import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "islands.json"
FONT = "AegeanFloat.ttf"
# The evening-star replay and the agent's independent first build of all four islands.
NAXOS = "5f676f2a99f60307cd4896e186a6c42bd818152abf36cb34762561f4dd00fa2e"
ISLANDS = "5e0530754dc8ad71c47ef9441c1bbfc878a8856e702555b2129bc5d197a651c0"
DRAWINGS = {
    "IΙ": "oar.svg",
    "L": "quay.svg",
    "MΜ": "peaks.svg",
    "PΡ": "billow.svg",
    "R": "kicker.svg",
    "Η": "bridge.svg",
    "Λ": "sail.svg",
    "Π": "gate.svg",
}


def lettering(run, font, text, index):
    report = run("paths", font, text)
    assert report["upem"] == 1000 and not report["shaped_missing"]
    assert not report["missing_direct"] and not report["unrendered"]
    assert len(report["glyphs"]) == len(text)
    paths = []
    for glyph in report["glyphs"]:
        assert glyph["id"] and glyph["x_offset"] == glyph["y_offset"] == 0
        d = report["paths"][str(glyph["id"])]
        paths.append(f'<path transform="translate({glyph["x"]} 0)" d="{d}"/>')
    return f'<g id="word{index}">' + "".join(paths) + "</g>"


def illustrate(run, out, accepted):
    font = accepted / FONT
    notice = escape((accepted / "RIGHTS.txt").read_text(encoding="utf-8").strip())
    names = [item["text"] for item in json.loads(SAMPLES.read_bytes())]
    words = [lettering(run, font, name, i) for i, name in enumerate(names)]
    art = (HERE / "art.svg.in").read_text(encoding="utf-8")
    poster = art.replace("{{LETTERING}}", "\n    ".join(words)).replace("{{NOTICE}}", notice)
    (out / "hop.svg").write_text(poster, encoding="utf-8")

    rows = []
    for i in (0, 6, 4, 2):  # Clockwise from the Portara
        rows.append(
            f'<div class="pair"><span class="live" lang="en">{names[i]}</span>'
            f'<span class="live" lang="el">{names[i + 1]}</span></div>'
        )
    links = []
    for group, filename in DRAWINGS.items():
        codes = " · ".join(f"U+{ord(c):04X}" for c in group)
        svg = b64encode((HERE / "drawings" / filename).read_bytes()).decode("ascii")
        title = Path(filename).stem.title()
        links.append(
            f'<a href="data:image/svg+xml;base64,{svg}" download="{filename}" '
            f'aria-label="Download {title} · {codes}" title="Download {codes}">'
            f'<b class="live">{group[0]}</b><span>{title}'
            f'<small>{codes}</small></span><svg width="18" height="18" '
            'viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2V13M5 8L10 13L15 8'
            'M3 14V17H17V14" fill="none" stroke="currentColor" stroke-width="2"/></svg></a>'
        )
    site = (HERE / "map.html.in").read_text(encoding="utf-8")
    site = site.replace("{{FONT}}", b64encode(font.read_bytes()).decode("ascii"))
    site = site.replace("{{POSTER}}", poster).replace("{{NOTICE}}", notice)
    site = site.replace("{{ROWS}}", "\n".join(rows)).replace("{{DRAWINGS}}", "\n".join(links))
    (out / "map.html").write_text(site, encoding="utf-8")


def snapshot(project):
    return {p.relative_to(project): p.read_bytes() for p in project.rglob("*") if p.is_file()}


def replay(binary, after, out):
    def run(*args, save=None):
        data = subprocess.check_output([binary, *args])
        if save:
            save.write_bytes(data)
        return json.loads(data)

    def review(project, patch, name, samples, changes, protected):
        trial = out / name
        preview = run("preview", project, patch, "--fonts", trial)
        assert preview["protected"] == protected
        assert (trial / "RIGHTS.txt").read_bytes() == (project / "RIGHTS.txt").read_bytes()
        fonts = project / FONT, trial / FONT
        diff = run("compare", *fonts, save=out / f"{name}-compare.json")
        assert diff["changes"] == changes and diff["unchanged"] == protected
        text = run("compare-text", *fonts, "--samples", samples, save=out / f"{name}-text.json")
        assert text["matches"] and text["checked"] == len(json.loads(samples.read_bytes()))
        assert text["line_metrics"][0] == text["line_metrics"][1]
        assert text["advances"][:2] == [[3244, 3244], [3244, 3244]]
        ink = run(
            "clearance", project, patch, "--samples", SAMPLES, "--proof", out / f"{name}.svg",
            save=out / f"{name}-clearance.json",
        )
        assert ink["candidate_sha256"] == preview["sha256"] == diff["after_sha256"]
        assert ink["concerns"] == 0 and len(ink["lines"]) == 8
        assert all(line["min_gap"] == 36 for line in ink["lines"])
        pairs = [p for line in ink["lines"] for p in line["pairs"]]
        assert len(pairs) == 28 and [p["pair"] for p in pairs if p["join"]] == ["NA", "ΝΑ"]
        for p in pairs:
            if p["join"]:
                assert p["candidate"]["relation"] == "overlap"
            else:
                assert p["candidate"]["gap"] >= 36
        return preview, ink, pairs

    original = snapshot(after)
    patch = out / "islands.patch"
    options = []
    for group, filename in DRAWINGS.items():
        options.extend(["--add", group, HERE / "drawings" / filename])
    run("propose", after, *options, "--kern", HERE / "fit.json", save=patch)
    added = sorted("".join(DRAWINGS))
    preview, ink, pairs = review(
        after, patch, "preview", HERE.parent / "labels.json",
        dict(added=added, removed=[], metrics=[], redrawn=[]), 11,
    )
    assert preview["sha256"] == ISLANDS and ink["baseline_additions"] == "".join(added)
    edits = json.loads((HERE / "fit.json").read_bytes())
    assert len(edits) == 13
    assert preview["pairs"] == {k: dict(before=None, after=v) for k, v in edits.items()}
    assert {p["pair"] for p in pairs if p["current"] != p["candidate"]} == set(edits)
    print("Pair   Drawing   Fitted")
    for p in pairs:
        if p["pair"] in ("PA", "ΡΟ", "ΙΟ"):
            print(f'{p["pair"]} {p["current"]["gap"]:10.2f} {p["candidate"]["gap"]:8.2f}')
    gaps = [p["candidate"]["gap"] for p in pairs if not p["join"]]
    print(f"26 separated pairs, {min(gaps):.2f} to {max(gaps):.2f} units. Both joins held.")
    run("spacing", after, patch, "--samples", SAMPLES, out / "spacing.html")

    accepted = shutil.copytree(after, out / "accepted")
    for command in [("apply", accepted, patch), ("build", accepted)]:
        built = run(*command)
        assert built["sha256"] == ISLANDS
        assert (accepted / FONT).read_bytes() == (out / "preview" / FONT).read_bytes()
    expected = json.loads((after / "outline.json").read_bytes())
    assert len(expected["kern"]) == 7 and edits.keys().isdisjoint(expected["kern"])
    expected["kern"].update(edits)
    for group, filename in DRAWINGS.items():
        page = f"u{ord(group[0]):04X}.svg"
        expected["drawings"][group] = page
        assert (accepted / "art" / page).read_bytes() == (HERE / "drawings" / filename).read_bytes()
    assert json.loads((accepted / "outline.json").read_bytes()) == expected
    project = json.loads((after / "project.json").read_bytes())
    project["required"] += "".join(DRAWINGS)
    assert json.loads((accepted / "project.json").read_bytes()) == project
    assert (accepted / "RIGHTS.txt").read_bytes() == (after / "RIGHTS.txt").read_bytes()
    assert snapshot(after / "art").items() <= snapshot(accepted / "art").items()

    # Leave the wider counter pending so the map still uses the shared drawing.
    unchanged = snapshot(accepted)
    rho = out / "rho.patch"
    change = run("propose", accepted, "--detach", "Ρ", HERE / "return-rho.svg", save=rho)
    assert change["from"] == "PΡ" and change["detach"] == "Ρ"
    review(
        accepted, rho, "rho", SAMPLES,
        dict(added=[], removed=[], metrics=[], redrawn=["Ρ"]), 21,
    )
    illustrate(run, out, accepted)
    assert snapshot(after) == original and snapshot(accepted) == unchanged


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("after", type=Path, help="The after/ project from the Naxos replay")
    parser.add_argument("destination", type=Path, help="New directory for both trials and the map")
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--browser", action="store_true", help="Check the map offline in Chromium")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    source = args.after / FONT
    if not source.is_file() or sha256(source.read_bytes()).hexdigest() != NAXOS:
        parser.error("Start with the after/ folder from the Naxos replay.")
    if args.destination.resolve().is_relative_to(args.after.resolve()):
        parser.error("Keep the output outside the accepted project.")
    try:
        args.destination.mkdir()
    except FileExistsError:
        parser.error("Choose a new destination.")
    replay(args.binary, args.after, args.destination)
    if args.browser:
        from check import check_browser

        check_browser(args.destination / "map.html")
    print("Open", args.destination / "map.html")
