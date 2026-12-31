"""Resume an unfinished family and a single grid in fresh offline Chromium pages."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OWL = "🦉"
SAMPLE = "🦉🦉 Rook37 </script> & Я"
DRAWING = [
    "#.........#",
    "##.......##",
    "###########",
    "#..##.##..#",
    "#.#.#.#.#.#",
    "#...###...#",
    ".####.####.",
    ".#..###..#.",
    ".#.#...#.#.",
    ".#..#.#..#.",
    "..#######..",
    "...#...#...",
    "..##...##..",
    "...........",
    "...........",
    "...........",
]


def replay(work, browser, binary):
    project = work / "lamp"
    errors = []

    def run(command, *args, reject=False):
        result = subprocess.run([binary, command, project, *args], check=False, capture_output=True)
        assert result.returncode == int(reject), result
        if reject:
            assert json.loads(result.stderr)["error"] and b"Rook37" not in result.stderr
        else:
            return json.loads(result.stdout)

    def studio(name, *proposal, width=1120):
        # No browser storage, previous JS state or network access needed to resume.
        html = work / f"{name}.html"
        run("studio", *proposal, html)
        page = browser.new_page(offline=True, viewport={"width": width, "height": 930})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.set_content(html.read_text(encoding="utf-8"))
        assert not errors, errors
        return page

    def download(button, suffix):
        assert page.is_enabled(button)
        with page.expect_download() as event:
            page.click(button)
        assert event.value.suggested_filename.endswith(suffix)
        path = work / event.value.suggested_filename
        event.value.save_as(path)
        return path

    def resume(file, reject=False):
        old = page.inner_text("#draftMessage")
        page.set_input_files("#resumeFile", file)
        page.wait_for_function(
            "old => document.querySelector('#draftMessage').innerText !== old", arg=old
        )
        assert bool(page.locator("#draftMessage[data-error]").count()) == reject
        assert not errors, errors

    def incomplete():
        page.click("#reviewButton")
        assert page.is_disabled("#group")
        message = page.inner_text("#problem")
        assert "Bold" in message and "U+1F989" in message, message
        page.click("#close")

    def original():
        return {p.name: p.read_bytes() for p in project.iterdir() if p.is_file()}

    run("init", "Sugar Lamp", "--styles", "Regular,Bold")
    before = original()
    page = studio("family")
    page.fill("#width", "11")
    page.fill("#new", OWL)
    page.click("#add")
    box = page.locator("#grid").bounding_box()
    cell = box["height"] / 16
    # Add the left ear last, after spacing. Each operation should undo separately.
    for y, row in enumerate(DRAWING):
        for x, value in enumerate(row):
            if value == "#" and (x, y) != (0, 0):
                page.mouse.click(box["x"] + (x + 0.5) * cell, box["y"] + (y + 0.5) * cell)
    page.fill("#advance", "14")
    page.fill("#shift", "1")
    page.locator("#grid").click(position={"x": cell / 2, "y": cell / 2})
    page.fill("#sample", SAMPLE)
    page.select_option("#zoom", "6")
    incomplete()
    page.fill("#width", "17")
    page.click('#cuts [data-style="Bold"]')
    page.fill("#width", "21")
    draft = download("#saveDraft", ".draft.json")
    page.close()

    # An editor checkpoint cannot be applied, previewed or opened as a proposal.
    run("apply", draft, reject=True)
    run("preview", draft, OWL, work / "bad.svg", reject=True)
    run("studio", draft, work / "bad.html", reject=True)
    assert not (work / "bad.svg").exists() and not (work / "bad.html").exists()
    assert original() == before and not (project / "dist").exists()

    def mismatch():
        page.fill("#sample", "Keep this")
        resume(draft, reject=True)
        assert page.input_value("#sample") == "Keep this" and page.inner_text("#code") == "U+0041"
        page.close()

    for name in ["family.json", "project.json"]:
        (project / name).write_bytes(before[name] + b" ")
        page = studio(name)
        mismatch()
        (project / name).write_bytes(before[name])
    proposal = work / "initial.patch"
    proposal.write_text(json.dumps(run("propose", project / "changes.json")))
    page = studio("proposal", proposal)
    mismatch()

    page = studio("phone", width=360)
    scripts = page.locator("script").count()
    resume(draft)
    assert page.input_value("#sample") == SAMPLE and page.locator("script").count() == scripts
    assert page.inner_text("#code") == "U+1F989" and page.is_disabled("#undo")
    assert page.input_value("#width") == "21" and "17 × 16" in page.inner_text("#tile")
    assert page.input_value("#zoom") == "6"
    assert page.eval_on_selector(
        "#large", "c => c.height === 96 && c.width === 6 * document.querySelector('#small').width"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= 360")
    incomplete()
    page.click('#cuts [data-style="Regular"]')
    assert page.input_value("#advance") == "14" and page.input_value("#shift") == "1"
    page.click("#undo")
    assert page.eval_on_selector("#small", "c => !c.getContext('2d').getImageData(1,0,1,1).data[3]")
    page.click("#undo")
    assert page.input_value("#shift") == "0"
    page.click("#undo")
    assert page.input_value("#advance") == "12"
    page.fill("#advance", "14")
    page.fill("#shift", "1")
    page.locator("#grid").press("Space")
    page.click('#cuts [data-style="Bold"]')
    assert page.eval_on_selector("#mini", "c=>c.height===16")
    assert "17 × 16" in page.inner_text("#tile")
    # The first stroke used to hide Copy from and move the canvas into
    # the pointer. A horizontal stroke must stay on exactly one row.
    grid = page.locator("#grid")
    grid.scroll_into_view_if_needed()
    box = grid.bounding_box()
    unit = box["height"] / 16
    page.mouse.move(box["x"] + unit * 1.5, box["y"] + unit * 1.5)
    page.mouse.down()
    page.mouse.move(box["x"] + unit * 10.5, box["y"] + unit * 1.5, steps=7)
    page.mouse.up()
    assert grid.bounding_box() == box
    assert page.evaluate("rows") == ["." * 17, ".##########......"] + ["." * 17] * 14
    assert page.is_disabled("#copyDrawing")
    page.click("#undo")
    assert page.is_enabled("#copyDrawing")
    page.check("#copySpacing")
    page.set_viewport_size({"width": 370, "height": 730})
    page.evaluate("new Promise(resolve => requestAnimationFrame(() => resolve()))")
    assert page.is_checked("#copySpacing")
    page.click("#copyDrawing")
    assert page.input_value("#advance") == "14" and page.input_value("#shift") == "1"
    page.click("#undo")
    assert "17 × 16" in page.inner_text("#tile") and not page.is_checked("#copySpacing")
    page.click("#copyDrawing")
    page.locator("#grid").press("ArrowRight")
    page.locator("#grid").press("Space")
    page.click("#reviewButton")
    patch = download("#group", "family.patch")
    page.close()
    assert b"Rook37" not in patch.read_bytes()
    preview = run("preview", patch, OWL, work / "owl.svg")
    assert original() == before and not (project / "dist").exists()
    result = run("apply", patch)
    source = json.loads((project / "family.json").read_bytes())
    assert source["Regular"]["spacing"][OWL] == [14, 1]
    assert not any(b"Rook37" in data for data in original().values())
    bold = ["##........#", *DRAWING[1:]]
    for style, rows, advance in [("Regular", DRAWING, 14), ("Bold", bold, 12)]:
        assert source[style]["art"][OWL] == rows
        face = result["styles"][style]
        assert face["sha256"] == preview["styles"][style]["sha256"]
        with TTFont(project / result["directory"] / face["file"]) as font:
            assert font["hmtx"][font.getBestCmap()[ord(OWL)]][0] == advance * 64

    # A plain grid still supports one-tile downloads. Keep local work on cancel,
    # then retry the same file, undo one pixel and apply only the other.
    project = work / "grid"
    run("init", "One Grid")
    page = studio("other")
    mismatch()
    page = studio("grid")
    for key in ("Space", "ArrowRight", "Space"):
        page.locator("#grid").press(key)
    grid_draft = download("#saveDraft", ".draft.json")
    page.close()
    page = studio("reopen")
    page.fill("#sample", "Keep this")
    page.locator("#grid").press("Space")
    page.once("dialog", lambda dialog: dialog.dismiss())
    resume(grid_draft)
    assert page.input_value("#sample") == "Keep this"
    page.once("dialog", lambda dialog: dialog.accept())
    resume(grid_draft)
    assert page.input_value("#sample") != "Keep this"
    page.click("#undo")
    patch = download("#save", "U+0041.patch")
    run("apply", patch)
    assert json.loads((project / "art.json").read_bytes())["A"] == ["#......."] + ["........"] * 15
    assert not errors, errors
    print(browser.version, "family and grid draft recovery, stale input, undo and export passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=ROOT / "target/debug/glyphry")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium)
        replay(Path(tmp), browser, args.binary)
        browser.close()
