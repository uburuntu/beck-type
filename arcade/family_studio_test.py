"""Edit a four-style family in offline Chromium and check the downloaded patches."""

import argparse
import json
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(work, browser, binary):
    project = work / "fir"
    source = project / "family.json"
    config = project / "project.json"

    def run(command, *args, conflict=False):
        result = subprocess.run([binary, command, project, *args], check=False, capture_output=True)
        if conflict:
            assert result.returncode == 1, result
            assert "conflict" in json.loads(result.stderr)["error"], result.stderr
            return
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    page = browser.new_page(offline=True, has_touch=True, viewport={"width": 1120, "height": 930})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
    grid = page.locator("#grid")

    def studio(name, *proposal):
        before = digest(source), digest(config)
        path = work / f"{name}.html"
        run("studio", *proposal, path)
        assert (digest(source), digest(config)) == before
        page.goto("about:blank")
        page.set_content(path.read_text(encoding="utf-8"))
        assert not errors, errors
        assert page.locator("#cuts button[data-style]").count() == 4
        assert page.is_hidden("#save")

    def switch(style):
        page.click(f'#cuts button[data-style="{style}"]')

    def top_row(selector):
        # Read painted columns in cells, independent of the canvas scale.
        return page.eval_on_selector(
            selector,
            """canvas => {
            const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, 1).data;
            const scale = canvas.height / 16;
            const ink = [];
            for (let x = 0; x < canvas.width; x += scale)
                if (data[4*x + 3]) ink.push(x / scale);
            return ink;
        }""",
        )

    def download(name):
        assert page.is_enabled("#group"), page.inner_text("#changes")
        with page.expect_download() as event:
            page.click("#group")
        assert event.value.suggested_filename == name
        patch = work / name
        event.value.save_as(patch)
        proposal = load(patch)
        assert proposal["before_sha256"] == digest(source)
        assert proposal["project_sha256"] == digest(config)
        return patch

    def fonts(report):
        files = {}
        for style in STYLES:
            face = report["styles"][style]
            files[style] = project / report["directory"] / face["file"]
            assert digest(files[style]) == face["sha256"]
        return files

    def apply(patch, sample):
        before = digest(source)
        preview = run("preview", patch, sample, work / f"{before}.svg")
        assert digest(source) == before and not (project / preview["directory"]).exists()
        for face in preview["styles"].values():
            assert not face.pop("sample")["shaped_missing"]
        assert run("apply", patch) == preview
        assert digest(source) == preview["source_sha256"] != before
        rebuilt = run("build")
        assert rebuilt["directory"] == preview["directory"]
        assert fonts(rebuilt) == fonts(preview)
        return preview

    # A proposal stays pending across cut switches. Reset restores the
    # proposed A, even in a brand new project whose only drawing is space.
    run("init", "Tall Fir", "--styles", ",".join(STYLES))
    first = work / "first.patch"
    first.write_text(json.dumps(run("propose", project / "changes.json")))
    studio("starter", first)
    switch("BoldItalic")
    grid.press("Space")
    switch("Regular")
    assert page.is_disabled("#undo")
    switch("BoldItalic")
    page.click("#reset")
    page.click("#reviewButton")
    reviewed = download("reviewed.patch")
    assert load(reviewed) == load(first)
    assert not (project / "dist").exists()
    apply(reviewed, "A AA")

    # Cyrillic А follows Latin A within each cut. Italic uses Regular
    # advances. The second edit should affect only the Bold Italic TTF.
    family = load(source)
    for cut in family.values():
        cut["art"]["А"] = "A"
    family["Italic"]["match_advances"] = "Regular"
    source.write_text(json.dumps(family, indent=2))
    original = run("build")
    studio("second")
    page.fill("#sample", "AА")
    switch("BoldItalic")
    grid.press("ArrowRight")
    grid.press("Space")
    for style in STYLES:
        row = top_row(f'#compare canvas[data-style="{style}"]')
        assert row == ([1, 12] if style == "BoldItalic" else [])
    page.click("#reviewButton")
    assert page.is_disabled("#group") and "U+0410" in page.inner_text("#review")
    page.check("#accept")
    one = download("family.patch")
    assert set(load(one)["styles"]) == {"BoldItalic"}
    expected = family["BoldItalic"]["art"]["A"]
    expected[0] = ".#........"
    edits = {e["target"]: e for e in load(one)["styles"]["BoldItalic"]}
    assert edits["A"]["after"] == edits["А"]["result"] == expected
    assert edits["А"]["after"] == "A"

    # Even a change outside the reviewed cut invalidates the whole file.
    stale = work / "stale.html"
    exports = set((project / "dist").iterdir())
    other = load(source)
    other["Regular"]["art"]["A"][0] = "#......"
    for path, change in [
        (source, json.dumps(other).encode()),
        (config, config.read_bytes() + b" "),
    ]:
        old = path.read_bytes()
        path.write_bytes(change)
        changed = digest(source), digest(config)
        run("studio", one, stale, conflict=True)
        run("apply", one, conflict=True)
        assert (digest(source), digest(config)) == changed
        assert not stale.exists() and set((project / "dist").iterdir()) == exports
        path.write_bytes(old)
    second = apply(one, "AА")
    assert load(source) == family
    before, after = fonts(original), fonts(second)
    assert {s for s in STYLES if digest(before[s]) != digest(after[s])} == {"BoldItalic"}

    # Add two pixels, adjust spacing and test the live 1x canvas. One
    # drawing is insufficient until the other three styles have a copy.
    studio("add")
    page.fill("#width", "4")
    page.fill("#new", "◆")
    page.click("#add")
    for key in ["ArrowRight", "Space", "ArrowRight", "Space"]:
        grid.press(key)
    page.fill("#advance", "6")
    page.fill("#shift", "1")
    page.fill("#sample", "◆◆")
    page.click("#reviewButton")
    assert page.is_disabled("#group") and "U+25C6" in page.inner_text("#problem")
    page.click("#close")
    page.fill("#width", "12")
    for style in STYLES[1:]:
        switch(style)
        if style == "Bold":
            # Copying a narrower drawing and undoing must restore the blank grid.
            assert page.input_value("#advance") == "13"
            page.click("#copyDrawing")
            assert page.input_value("#advance") == "5"
            page.click("#undo")
            assert page.input_value("#advance") == "13"
            assert page.eval_on_selector("#grid", "c => c.width*16 === c.height*12")
            assert "12 × 16" in page.inner_text("#tile")
            page.fill("#width", "4")
        page.select_option("#copyFrom", "Regular")
        page.click("#copyDrawing")
        if style == "Italic":
            assert page.is_disabled("#advance") and page.input_value("#advance") == "6"
    switch("Regular")
    assert page.input_value("#sample") == "◆◆"
    assert top_row("#small") == [2, 3, 8, 9]
    assert top_row('#compare canvas[data-style="Italic"]') == [1, 2, 7, 8]
    assert top_row('#compare canvas[data-style="Bold"]') == [1, 2, 6, 7]
    page.fill("#shift", "-2")
    assert top_row("#small") == [0, 1, 6, 7]
    assert page.eval_on_selector("#small", "canvas=>canvas.width") == 13
    page.fill("#shift", "1")
    page.fill("#advance", "1")
    page.click("#reviewButton")
    assert page.is_disabled("#group") and "U+25C6" in page.inner_text("#problem")
    page.click("#close")
    page.fill("#advance", "6")
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    page.tap("#reviewButton")
    assert page.eval_on_selector("#review", "e=>e.scrollWidth === e.clientWidth")
    added = download("family.patch")
    assert load(added)["spacing"] == {"Regular": {"◆": [6, 1]}}
    studio("handoff", added)
    assert page.input_value("#advance") == "6" and page.input_value("#shift") == "1"
    page.click("#reviewButton")
    reviewed = download("reviewed.patch")
    assert load(reviewed) == load(added)
    final = apply(reviewed, "A◆◆")
    assert load(source)["Regular"]["spacing"]["◆"] == [6, 1]
    for style, file in fonts(final).items():
        with TTFont(file) as font:
            glyph = font.getBestCmap()[ord("◆")]
            width = 6 if style in ("Regular", "Italic") else 5
            left = 2 if style == "Regular" else 1
            assert font["hmtx"][glyph] == (width * 64, left * 64)

    # A tabular pair must retain equal advances in every style.
    settings = load(config)
    settings["tabular"] = "AА"
    config.write_text(json.dumps(settings))
    studio("spacing")
    page.tap('#tiles [title="U+0041"]')
    page.fill("#advance", "9")
    page.tap("#reviewButton")
    assert page.is_disabled("#group") and "AА" in page.inner_text("#problem")
    page.tap("#close")
    page.tap("#reset")
    assert page.is_disabled("#reviewButton")

    # Resetting only the spacing affects the matched cut as well. Make
    # that dependency visible before accepting the metrics-only patch.
    page.tap('#tiles [title="U+25C6"]')
    page.tap("#natural")
    page.tap("#reviewButton")
    assert page.is_disabled("#group") and "Italic" in page.inner_text("#review")
    page.check("#accept")
    reset = download("family.patch")
    assert load(reset)["styles"] == {} and load(reset)["spacing"] == {"Regular": {"◆": None}}
    reverted = apply(reset, "A◆◆")
    for style, face in reverted["styles"].items():
        affected = style in ("Regular", "Italic")
        assert face["targets"] == (["◆"] if affected else [])
        assert (face["sha256"] != final["styles"][style]["sha256"]) == affected
    assert not errors, errors
    print(browser.version, "four-cut Studio, linked redraw, conflict, coverage and spacing passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=ROOT / "target/debug/glyphry")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium)
        replay(Path(tmp), browser, args.binary)
        browser.close()
