"""Recreate the Naxos omicron revision and make a self-contained proof sheet."""

import argparse
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "project"
LABELS = HERE / "labels.json"
FONT = "AegeanFloat.ttf"
# References from the accepted sticker and the artist's separate drawing and kerning edits.
ORIGINAL = "48ce9701538e4c7872666e7901b92f04af33277e08a5f7dd8e7d2f475e95f43e"
REVISED = "5f676f2a99f60307cd4896e186a6c42bd818152abf36cb34762561f4dd00fa2e"


def data_uri(file, mime):
    return f"data:{mime};base64," + b64encode(file.read_bytes()).decode("ascii")


def lettering(run, font, text, group):
    report = run("paths", font, text)
    assert report["upem"] == 1000 and not report["shaped_missing"]
    assert not report["missing_direct"] and not report["unrendered"]
    assert len(report["glyphs"]) == len(text)
    paths = []
    for glyph in report["glyphs"]:
        assert glyph["id"] and glyph["x_offset"] == glyph["y_offset"] == 0
        d = report["paths"][str(glyph["id"])]
        paths.append(f'<path transform="translate({glyph["x"]} 0)" d="{d}"/>')
    return f'<g id="{group}">' + "".join(paths) + "</g>"


def illustrate(run, out):
    paper = (HERE / "proof.html.in").read_text(encoding="utf-8")
    art = (HERE / "art.svg.in").read_text(encoding="utf-8")
    latin = {}
    for name in ("before", "after"):
        font = out / name / FONT
        latin[name] = lettering(run, font, "NAXOS", "latin")
        greek = lettering(run, font, "ΝΑΞΟΣ", "greek")
        stamp = out / f"{name}.svg"
        svg = art.replace("{{LATIN}}", latin[name]).replace("{{GREEK}}", greek)
        stamp.write_text(svg, encoding="utf-8")
        paper = paper.replace("{{" + name.upper() + "_FONT}}", data_uri(font, "font/ttf"))
        paper = paper.replace("{{" + name.upper() + "_STAMP}}", data_uri(stamp, "image/svg+xml"))
    assert latin["before"] == latin["after"]
    assert (out / "after.svg").read_bytes() == (HERE / "after.svg").read_bytes()
    notice = (PROJECT / "RIGHTS.txt").read_text(encoding="utf-8").strip()
    (out / "proof-sheet.html").write_text(
        paper.replace("{{NOTICE}}", escape(notice)), encoding="utf-8"
    )


def check_browser(out):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width, ratio, name in [(1110, 1, "proof-sheet"), (360, 2, "mobile")]:
            page = browser.new_page(
                offline=True, viewport={"width": width, "height": 740}, device_scale_factor=ratio
            )
            page.set_content((out / "proof-sheet.html").read_text(encoding="utf-8"))
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.evaluate(
                "document.images.length === 4 && [...document.images].every("
                "i => i.src.startsWith('data:') && i.naturalWidth === 1040)"
            )
            sizes = [16, 24, 40 if width > 660 else 30]
            for section, advance in [("before", 3215), ("after", 3244)]:
                widths = page.locator(f".{section} .type p").evaluate_all(
                    "els => els.map(e => e.getBoundingClientRect().width)"
                )
                for size, measured in zip(sizes, widths, strict=True):
                    assert abs(measured - advance * size / 1000) < 0.1, (section, size, measured)
            page.screenshot(path=out / f"{name}.png", full_page=True)
            page.close()
        browser.close()


def replay(binary, out):
    def run(*args, status=0, save=None):
        result = subprocess.run([binary, *args], stdout=subprocess.PIPE)
        if result.returncode != status:
            raise RuntimeError(f"{args} exited {result.returncode}, expected {status}")
        if save:
            save.write_bytes(result.stdout)
        return json.loads(result.stdout)

    before = shutil.copytree(PROJECT, out / "before")
    initial = run("build", before)
    assert initial["sha256"] == ORIGINAL

    def review(name, patch, *options):
        run("propose", before, "--detach", "Ο", HERE / "star.svg", *options, save=patch)
        report = run(
            "clearance",
            before,
            patch,
            "--samples",
            LABELS,
            "--proof",
            out / f"{name}.svg",
            save=out / f"{name}-clearance.json",
        )
        assert report["font_sha256"] == ORIGINAL
        return report, {p["pair"]: p for line in report["lines"] for p in line["pairs"]}

    drawing, first = review("drawing", out / "drawing.json")
    assert drawing["concerns"] == 1 and first["ΟΣ"]["candidate"]["concern"] == "too_close"
    patch = out / "patch.json"
    fitted, pairs = review("fit", patch, "--kern", HERE / "fit.json")
    assert fitted["concerns"] == 0 and fitted["candidate_sha256"] == REVISED
    for pair, item in pairs.items():
        if pair not in ("ΞΟ", "ΟΣ"):
            assert item["current"] == item["candidate"] == first[pair]["candidate"]
        if pair in ("NA", "ΝΑ"):
            assert item["join"] and item["candidate"]["relation"] == "overlap"
        else:
            assert item["candidate"]["gap"] >= 36
    print("Pair   Original   Drawing   Fitted")
    for pair in ("ΞΟ", "ΟΣ"):
        stages = pairs[pair]["current"], first[pair]["candidate"], pairs[pair]["candidate"]
        print(pair, *(f"{stage['gap']:9.2f}" for stage in stages))

    preview = out / "preview"
    proposed = run("preview", before, patch, "--fonts", preview)
    assert proposed["sha256"] == REVISED
    diff = run("compare", before / FONT, preview / FONT, save=out / "compare.json")
    assert diff["before_sha256"] == ORIGINAL
    assert diff["changes"] == dict(redrawn=["Ο"], metrics=["Ο"], added=[], removed=[])
    assert diff["metric_details"]["Ο"]["advance"] == [703, 703]
    spacing = run(
        "compare-text",
        before / FONT,
        preview / FONT,
        "--samples",
        LABELS,
        status=1,
        save=out / "compare-text.json",
    )
    assert spacing["advances"] == [[3244, 3244], [3215, 3244]]
    assert [line["index"] for line in spacing["changes"]] == [1]
    assert spacing["line_metrics"][0] == spacing["line_metrics"][1]

    after = shutil.copytree(before, out / "after")
    applied = run("apply", after, patch)
    assert applied["sha256"] == REVISED
    assert (after / FONT).read_bytes() == (preview / FONT).read_bytes()
    rebuilt = run("build", after)
    assert rebuilt["sha256"] == REVISED
    assert (after / FONT).read_bytes() == (preview / FONT).read_bytes()
    for directory in (before, preview, after):
        assert (directory / "RIGHTS.txt").read_bytes() == (PROJECT / "RIGHTS.txt").read_bytes()
    for page in (PROJECT / "art").glob("*.svg"):
        assert (after / "art" / page.name).read_bytes() == page.read_bytes()
    expected = json.loads((PROJECT / "outline.json").read_bytes())
    expected["drawings"]["O"] = expected["drawings"].pop("OΟ")
    expected["drawings"]["Ο"] = "u039F.svg"
    expected["kern"].update({"ΞΟ": -16, "ΟΣ": -20})
    assert json.loads((after / "outline.json").read_bytes()) == expected
    assert (after / "art/u039F.svg").read_bytes() == (HERE / "star.svg").read_bytes()
    illustrate(run, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory for both projects and proofs")
    parser.add_argument("--binary", default="glyphry")
    parser.add_argument("--browser", action="store_true", help="Check and capture in Chromium")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    if args.destination.resolve().is_relative_to(PROJECT):
        parser.error("Keep the output outside project/")
    try:
        args.destination.mkdir()
    except FileExistsError:
        parser.error("Choose a new destination")
    replay(args.binary, args.destination)
    if args.browser:
        check_browser(args.destination)
    print("Open", args.destination / "proof-sheet.html")
