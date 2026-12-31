"""Redraw a donor and hand-correct its slanted O in offline Chromium."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RALLY = ROOT / "arcade/rally"
SAMPLE = "OО"  # Latin O and Cyrillic О, eight cells apart in both styles.


def load(path):
    return json.loads(path.read_bytes())


def replay(work, browser, binary):
    project = shutil.copytree(RALLY / "fonts", work / "sign", ignore=shutil.ignore_patterns("dist"))
    source = project / "family.json"
    html = work / "studio.html"
    errors = []

    def run(command, directory, *args):
        result = subprocess.run([binary, command, directory, *args], capture_output=True)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    def studio(draft=None):
        page = browser.new_page(offline=True, viewport={"width": 1120, "height": 930})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.set_content(html.read_text(encoding="utf-8"))
        if draft:
            page.set_input_files("#resumeFile", draft)
            page.wait_for_selector("#draftMessage")
            assert not page.locator("#draftMessage[data-error]").count()
        assert not errors, errors
        return page

    def download(button, name):
        assert page.is_visible(button) and page.is_enabled(button), page.inner_text("#changes")
        with page.expect_download() as event:
            page.click(button)
        assert event.value.suggested_filename == name
        event.value.save_as(work / name)
        return work / name

    def resume():
        draft = download("#saveDraft", "Berry-Rally.draft.json")
        page.close()
        return studio(draft)

    def check_rows(regular, italic):
        for style, expected in [("Regular", regular), ("Italic", italic)]:
            ink = page.eval_on_selector(
                f'#compare canvas[data-style="{style}"]',
                """canvas => {
                    const pixels = canvas.getContext("2d").getImageData(0, 0, canvas.width, 1).data;
                    const ink = [], scale = canvas.height / 16;
                    for (let x = 0; x < canvas.width; x += scale)
                        if (pixels[4*x + 3]) ink.push(x / scale);
                    return ink;
                }""",
            )
            assert ink == expected, (style, ink, expected)

    def review(detached=False):
        page.click("#reviewButton")
        assert page.is_disabled("#group") and page.inner_text("#review").count("U+041E") == 2
        if detached:
            assert page.is_disabled("#changes #saveRules")
        else:
            assert page.is_hidden("#changes #saveRules")
        page.check("#accept")
        if detached:
            download("#changes #saveRules", "cuts.json")
        patch = download("#group", "reviewed.patch")
        assert load(patch)["derivation"] == rules
        if detached:
            assert load(work / "cuts.json") == rules
        return patch

    def apply(directory, patch):
        family = directory / "family.json"
        before = family.read_bytes()
        proof = run(
            "preview", directory, patch, SAMPLE, work / f"{directory.name}-{patch.stem}.svg"
        )
        assert family.read_bytes() == before and not (directory / proof["directory"]).exists()
        for face in proof["styles"].values():
            assert not face.pop("sample")["shaped_missing"]
        assert run("apply", directory, patch) == proof
        assert load(family) == expected
        return proof

    pending = work / "proposal.patch"
    proposal = run("derive", project, RALLY / "cuts.json", RALLY / "changes.json")
    pending.write_text(json.dumps(proposal))
    run("studio", project, pending, html)
    rules = proposal["derivation"]
    expected = load(source)
    for style, edits in proposal["styles"].items():
        expected[style]["art"].update({e["target"]: e["after"] for e in edits})

    page = studio()
    page.click('#cuts [data-style="Regular"]')
    page.click('#tiles [title="U+004F"]')
    page.fill("#sample", SAMPLE)
    page.locator("#grid").press("Space")
    check_rows([0, 8], [2, 10])
    page = resume()
    check_rows([0, 8], [2, 10])
    page.click("#undo")
    check_rows([], [])
    page.locator("#grid").press("Space")
    expected["Regular"]["art"]["O"][0] = "#......"
    expected["Italic"]["art"]["O"][0] = "..#......"
    linked = apply(shutil.copytree(project, work / "linked"), review())
    assert linked["derivation"]["Italic"]["derived"] == "O"

    # A hand correction survives a restart and another edit to its former donor.
    page.click('#cuts [data-style="Italic"]')
    grid = page.locator("#grid")
    center = grid.bounding_box()["height"] / 32
    grid.click(position={"x": center, "y": center})
    check_rows([0, 8], [0, 2, 8, 10])
    page = resume()
    page.click('#cuts [data-style="Regular"]')
    page.locator("#grid").press("ArrowRight")
    page.locator("#grid").press("Space")
    check_rows([0, 1, 8, 9], [0, 2, 8, 10])
    expected["Regular"]["art"]["O"][0] = "##....."
    expected["Italic"]["art"]["O"][0] = "#.#......"
    rules["Italic"]["track"] = rules["Italic"]["track"].replace("O", "")
    corrected = apply(project, review(detached=True))
    assert corrected["derivation"]["Italic"]["local"] == "7O"

    # Undoing the brush reattaches the current donor, including its latest edit.
    page.click('#cuts [data-style="Italic"]')
    page.click("#undo")
    check_rows([0, 1, 8, 9], [2, 3, 10, 11])
    page.close()
    assert not errors, errors

    # The saved recipe keeps the corrected tile on the next CLI pass too.
    restored = load(RALLY / "changes.json")["Regular"]["O"]
    edits = work / "next.json"
    edits.write_text(json.dumps({"Regular": {"O": restored}}))
    pending.write_text(json.dumps(run("derive", project, work / "cuts.json", edits)))
    expected["Regular"]["art"]["O"] = restored
    final = apply(project, pending)
    assert final["styles"]["Italic"]["sha256"] == corrected["styles"]["Italic"]["sha256"]
    print(browser.version, "live derivation, linked glyphs, draft undo and saved recipe passed")


def symbols(work, browser, binary):
    """Use an accepted family directly, including its private bee and custom W."""
    comb = ROOT / "arcade/comb"
    html = work / "comb.html"
    subprocess.run(
        [binary, "studio", comb / "fonts", "--cuts", comb / "cuts.json", html], check=True
    )
    page = browser.new_page(offline=True, viewport={"width": 360, "height": 840})
    page.set_content(html.read_text(encoding="utf8"))
    assert page.is_disabled("#reviewButton") and page.is_visible("#incoming")
    page.fill("#new", "U+E071")
    page.press("#new", "Enter")
    assert page.inner_text("#code") == "U+E071"
    art = load(comb / "fonts/family.json")
    bee = "\ue071"
    page.fill("#sample", "РОЙ ")
    page.click("#insert")
    assert page.input_value("#sample") == "РОЙ [U+E071]"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.eval_on_selector("#insert", "b => b.scrollWidth <= b.clientWidth")
    page.fill("#sample", bee)
    page.locator("#sample").blur()
    assert page.input_value("#sample") == "[U+E071]"
    thumb = '#tiles [title="U+E071"] canvas'
    for cut in art:
        page.click(f'#cuts [data-style="{cut}"]')
        rows = art[cut]["art"][bee]
        actual = page.eval_on_selector(
            thumb,
            """c => {
                const px=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
                return Array.from({length:16}, (_,y) =>
                    Array.from({length:c.width}, (_,x)=>px[4*(c.width*y+x)+3]?"#":".").join(""));
            }""",
        )
        assert actual == rows
        assert page.eval_on_selector("#small", "c=>c.width") == (20 if cut == "Bold" else 19)
    page.click('#cuts [data-style="Regular"]')
    page.press("#grid", "Space")
    page.click("#reviewButton")
    assert page.inner_text("#review").count("Derived from Regular") == 2
    page.check("#accept")
    with page.expect_download() as event:
        page.click("#group")
    patch = work / "family.patch"
    event.value.save_as(patch)
    assert event.value.suggested_filename == patch.name
    page.close()
    result = json.loads(
        subprocess.check_output(
            [binary, "preview", comb / "fonts", patch, "РОЙ / SWARM " + bee, work / "comb.svg"]
        )
    )
    for style in result["styles"].values():
        assert style["targets"] == [bee] and style["protected"] == 12
    # Changing one row of a tracked tile must invalidate an old rule, even
    # if the file still contains well-formed artwork with the same metrics.
    stale = work / "stale.json"
    rules = load(comb / "cuts.json")
    rules["Italic"]["offsets"][0] = 0
    stale.write_text(json.dumps(rules))
    out = work / "blocked.html"
    rejected = subprocess.run(
        [binary, "studio", comb / "fonts", "--cuts", stale, out], capture_output=True
    )
    assert rejected.returncode == 1 and not out.exists() and b"U+" in rejected.stderr


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=ROOT / "target/debug/glyphry")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium)
        replay(Path(tmp), browser, args.binary)
        symbols(Path(tmp), browser, args.binary)
        browser.close()
