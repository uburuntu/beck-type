"""Exercise the generated drawing page in Chromium and apply real patches."""

from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BIN = ROOT.parent / "target/debug/glyphry"


def run(*args, conflict=False):
    result = subprocess.run([BIN, *args], capture_output=True)
    if conflict:
        assert (
            result.returncode == 1 and "conflict" in json.loads(result.stderr)["error"]
        )
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    work = Path(tmp)
    project = work / "pip"
    shutil.copytree(ROOT / "pip", project)
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(has_touch=True, viewport={"width": 1120, "height": 930})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "request",
        lambda req: errors.append(req.url) if req.url.startswith("http") else None,
    )

    def open_studio(name, *proposal):
        file = work / name
        run("studio", project, *proposal, file)
        page.goto("about:blank")
        page.set_content(file.read_text())
        page.wait_for_selector("#tiles button")
        assert not errors, errors

    def save(selector="#save"):
        with page.expect_download() as event:
            page.click(selector)
        patch = work / event.value.suggested_filename
        event.value.save_as(patch)
        return patch

    open_studio("first.html")
    grid = page.locator("#grid")
    grid.focus()
    page.keyboard.press("Space")
    assert page.is_enabled("#save")
    page.click("#undo")
    assert page.is_disabled("#save")
    box = grid.bounding_box()
    cell = box["height"] / 16
    for y in [7.5, 8.5]:
        page.mouse.move(box["x"] + 3.5 * cell, box["y"] + y * cell)
        page.mouse.down()
        page.mouse.move(box["x"] + 4.5 * cell, box["y"] + y * cell)
        page.mouse.up()
    if len(sys.argv) > 1:
        page.screenshot(path=sys.argv[1], full_page=True)
    patch = save()
    source = project / "art.json"
    original = json.loads(source.read_text())
    assert json.loads(patch.read_text())["after"] == json.loads(
        (project / "alt.json").read_text()
    )
    original["!"][10:12] = [".##", ".##"]
    source.write_text(json.dumps(original))
    run("apply", project, patch)
    assert (project / "PipOrchard.ttf").read_bytes() == (
        project / "revised.ttf"
    ).read_bytes()
    run("apply", project, patch, conflict=True)
    open_studio("second.html")
    assert page.evaluate("rows[7]") == "##.##.##"
    page.fill("#new", "0")
    page.click('[title="U+004F"]')
    assert not page.input_value("#new")
    assert "Shared" in page.inner_text("#status") and "U+041E" in page.inner_text(
        "#status"
    )
    grid.press("Space")
    assert page.is_disabled("#save")
    page.click('[title="U+041E"]')
    assert page.evaluate("rows[0]") == "#......."
    page.click('[title="U+004F"]')
    page.click("#reset")
    page.click('[title="U+041E"]')
    grid.press("Space")
    run("apply", project, save())
    new = json.loads(source.read_text())
    assert new["O"] == original["O"] and new["О"][0].startswith("#")
    page.set_viewport_size({"width": 360, "height": 780})
    for width in (8, 12, 8):
        page.fill("#width", str(width))
        page.fill("#new", "◆")
        page.tap("#add")
        box = grid.bounding_box()
        assert 0 <= box["y"] < box["y"] + box["height"] <= 780
        assert page.evaluate("rows[0].length") == width
    page.tap('[title="U+004F"]')
    assert grid.bounding_box()["y"] > 0
    page.tap('[title="U+25C6"]')
    grid.press("Space")
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    run("apply", project, save())
    assert json.loads(source.read_text())["◆"][0] == "#......."
    # An erased glyph is an invalid change. An unpainted new one is only
    # a scratch pad and does not belong in the patch.
    open_studio("empty.html")
    page.click('[title="U+25C6"]')
    grid.press("Space")
    assert page.is_disabled("#save")
    page.click("#reviewButton")
    assert page.is_disabled("#group") and "U+25C6" in page.inner_text("#problem")
    page.click("#close")
    page.click("#undo")
    assert page.is_disabled("#reviewButton")

    # Draw from a clean snapshot. Opening Cyrillic О before Latin O changes
    # must not freeze that alias. Greek Ο follows it through a second link.
    original["Ο"] = "О"
    original["!"] = json.loads((ROOT / "pip/art.json").read_text())["!"]
    source.write_text(json.dumps(original))
    page.set_viewport_size({"width": 1120, "height": 930})
    open_studio("group.html")
    page.fill("#sample", "OОΟ 0 ✦")
    for c in ["О", "✴", "O"]:
        page.fill("#new", c)
        page.click("#add")

    def draw(pattern, y):
        for dy, line in enumerate(pattern):
            for x, pixel in enumerate(line):
                if pixel == "#":
                    cell = grid.bounding_box()["height"] / 16
                    grid.click(
                        position={"x": (x + 0.5) * cell, "y": (dy + y + 0.5) * cell}
                    )

    draw(["......##", ".....##.", "....##.."], 0)
    assert page.locator("#tiles [data-change]").count() == 3
    page.click('[title="U+0030"]')
    draw(["...##...", "...##..."], 7)
    page.fill("#new", "✦")
    page.click("#add")
    draw(
        [
            "...##...",
            "...##...",
            "..####..",
            "########",
            "########",
            "..####..",
            "...##...",
            "...##...",
        ],
        4,
    )
    assert page.input_value("#sample") == "OОΟ 0 ✦"
    # Row zero carries leaf tips on all three letters, even though the
    # current cursor is on the star. Check the preview's actual canvas.
    assert (
        page.evaluate("""()=>{
        const pen=document.getElementById("small").getContext("2d");
        return [...pen.getImageData(0,0,27,1).data].filter((v,i)=>i%4===3 && v).length;
    }""")
        == 6
    )
    page.click("#reviewButton")
    assert page.is_disabled("#group")
    assert page.locator("#review .pin").count() == 2
    assert "5" in page.inner_text("#reviewTitle")
    if len(sys.argv) > 2:
        page.screenshot(path=sys.argv[2])
    page.set_viewport_size({"width": 320, "height": 640})
    assert page.eval_on_selector("#changes", "e=>e.scrollWidth===e.clientWidth")
    assert page.eval_on_selector("#review", "e=>e.scrollWidth===e.clientWidth")
    # Keep Greek unchanged and detached, and consent to the Cyrillic change.
    page.locator("#review > div").filter(has_text="U+039F").locator(".pin").click()
    assert "Detach from" in page.inner_text("#review")
    assert page.is_disabled("#group")
    page.check("#accept")
    patch = save("#group")
    pending = {item["target"]: item for item in json.loads(patch.read_text())}
    assert set(pending) == set("OОΟ0✦")
    assert (
        pending["О"]["after"] == "O" and pending["О"]["result"] == pending["O"]["after"]
    )
    assert pending["Ο"]["after"] == original["O"]
    # Pass the exported file to another editor. No source writes occur
    # when opening a proposal. Keep the original for a later conflict check.
    saved = source.read_bytes()
    page.set_viewport_size({"width": 1120, "height": 930})
    open_studio("handoff.html", patch)
    assert source.read_bytes() == saved
    assert page.is_visible("#incoming") and not page.is_visible("#save")
    assert page.locator("#pending button").count() == 5
    page.get_by_role("button", name="Review ✦ (U+2726)").tap()
    assert "U+2726" in page.inner_text("#code")
    cell = grid.bounding_box()["height"] / 16
    grid.click(position={"x": cell * 2.5, "y": cell * 2.5})
    grid.press("ArrowDown")
    grid.press("Space")
    assert page.evaluate("rows.slice(2,4)") == ["..#.....", "..#....."]
    page.click("#reset")
    assert page.locator("#tiles [data-change]").count() == 5
    page.click('[title="U+004F"]')
    assert page.evaluate("rows[0]") == "......##"
    grid.press("Space")
    page.click("#reset")
    assert page.evaluate("rows[0]") == "......##"
    page.click("#reviewButton")
    page.check("#accept")
    copy = save("#group")
    assert copy.name == "reviewed.patch"
    assert {e["target"]: e for e in json.loads(copy.read_text())} == pending
    assert "glyphry apply . reviewed.patch" in page.inner_text("#status")
    # Refine the right edge, keeping the Cyrillic link and the earlier
    # decision to detach Greek. A second handoff must preserve all three.
    for _ in range(6):
        grid.press("ArrowRight")
    grid.press("Space")
    page.click("#reviewButton")
    assert page.is_disabled("#group")
    page.check("#accept")
    approved = save("#group")
    reviewed = {e["target"]: e for e in json.loads(approved.read_text())}
    assert reviewed["O"]["after"][0] == ".......#"
    assert reviewed["О"]["result"] == reviewed["O"]["after"]
    for c in "Ο0✦":
        assert reviewed[c] == pending[c]
    original["!"][10:12] = [".##", ".##"]
    source.write_text(json.dumps(original))
    proof = work / "pending.svg"
    report = run("preview", project, approved, "OОΟ 0 ✦!", proof)
    assert json.loads(source.read_text()) == original
    assert run("apply", project, approved)["sha256"] == report["sha256"]
    revised = json.loads(source.read_text())
    assert revised["Ο"] == original["O"] and revised["О"] == "O"
    assert revised["O"][0] == ".......#" and revised["!"] == original["!"]
    assert revised["0"] == json.loads((project / "alt.json").read_text())
    final = work / "final.svg"
    run("proof", project / "PipOrchard.ttf", "OОΟ 0 ✦!", final)
    assert final.read_bytes() == proof.read_bytes()
    run("studio", project, patch, work / "stale.html", conflict=True)
    assert not (work / "stale.html").exists()
    run("apply", project, patch, conflict=True)
    # An artist revises a composed acute before acceptance. The generating
    # recipe must still recognize that local drawing on the next pass.
    marks = run("accents", project, "Ééú")
    spec = work / "marks.json"
    spec.write_text(json.dumps(marks))
    proposal = work / "compose.patch"
    proposal.write_text(json.dumps(run("compose", project, spec)))
    open_studio("accents.html", proposal)
    page.click('[title="U+0065"]')
    grid.press("Space")
    page.click("#reviewButton")
    assert "U+0065" in page.inner_text("#problem") and page.is_disabled("#group")
    page.click("#close")
    page.click("#reset")
    page.click('[title="U+00C9"]')
    # Shift the 2-row acute one column right.
    draw(["...#.#.", "..#.#.."], 0)
    page.click("#reviewButton")
    assert page.is_enabled("#group")
    accepted = save("#group")
    assert set(json.loads(accepted.read_text())["composition"]["bases"]) == set("Eeu")
    run("apply", project, accepted)
    saved = json.loads(source.read_text())["É"]
    assert saved[:2] == ["....##.", "...##.."]
    marks["motifs"]["acute"] = ["..#", ".##"]
    spec.write_text(json.dumps(marks))
    change = run("compose", project, spec, accepted)
    assert change["composition"]["protected"] == ["É"]
    assert [e["target"] for e in change["edits"]] == list("éú")
    next_file = work / "next.patch"
    next_file.write_text(json.dumps(change))
    run("apply", project, next_file)
    assert json.loads(source.read_text())["É"] == saved
    assert not errors, errors
    print(
        browser.version,
        "offline Studio, redraw, linked group, detachment, addition, conflict passed",
    )
