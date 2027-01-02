"""Replay a shared drawing edit without dropping a local advance or zero."""

import argparse
import base64
from contextlib import ExitStack
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


MASTER = Path(__file__).with_name("combined-handoff.svg")
NAMES = ["AV AV", "АВ АВ", "00 00", "ÉVA", "E\u0301VA", "B"]
CORNER = "M245 80L295 80L313 155H227Z"
SOFT = "M241 88Q245 80 255 80H285Q295 80 299 88L313 155H227Z"
ROUND = "M237 100Q244 80 257 80H283Q296 80 303 100L313 155H227Z"
BROKEN = "M80 100L400 600L80 600L400 100Z"


def run(root, *args, status=0):
    result = subprocess.run(["glyphry", *args], cwd=root, text=True, capture_output=True)
    assert result.returncode == status, (args, result.stderr, result.stdout[:750])
    return json.loads(result.stdout or result.stderr)


def save(root, name, value):
    (root / name).write_text(json.dumps(value, ensure_ascii=False))
    return name


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def drawing(font, c):
    name = font.getBestCmap()[ord(c)]
    pen = RecordingPen()
    font.getGlyphSet()[name].draw(pen)
    return font["hmtx"][name], pen.value


def embedded(path):
    html = path.read_text()
    payload = re.search(r"<script type='application/json' id='data'>(.*?)</script>", html)
    return json.loads(payload[1])


def seed(root):
    source = MASTER.read_text()
    (root / "before.svg").write_text(source)
    run(root, "init", "face", "Kestrel Cut", "--outline", "--empty")
    recipe = {"version": 2, "classes": {"round": "CO"}, "rules": [["V", {"class": "round"}, -30]],
              "pairs": {"AV": -12, "АВ": -12}}
    pairs = save(root, "seed-recipe.json", recipe)
    edit = run(root, "propose", "face", "--sheet", "before.svg", "--tabular", "0", "--kern", pairs)
    run(root, "apply", "face", save(root, "seed.json", edit))
    assert run(root, "redraw", "face", "A", "a.svg")["group"] == "AА"
    wide = (root / "a.svg").read_text().replace('width="480"', 'width="520"').replace('0 -50 480 800', '0 -50 520 800')
    (root / "wide.svg").write_text(wide)
    edit = run(root, "propose", "face", "--advance", "AА", "wide.svg")
    run(root, "apply", "face", save(root, "width.json", edit))
    (root / "zero.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="800"
viewBox="0 -50 480 800"><path fill-rule="evenodd" d="M238 135Q417 135 417 390Q417 650 238 650Q60 650 60 390Q60 135 238 135ZM238 207Q138 207 138 390Q138 578 238 578Q339 578 339 390Q339 207 238 207Z M168 519L296 240L312 263L187 544Z"/></svg>''')
    edit = run(root, "propose", "face", "0", "zero.svg")
    run(root, "apply", "face", save(root, "zero.json", edit))
    recipe["rules"][0][2] = -24
    file = save(root, "stale-recipe.json", recipe)
    stale = save(root, "stale.json", run(root, "kern", "face", file))
    initial = snapshot(root / "face")
    pin = save(root, "pin.json", {"VO": -30})
    edit = run(root, "kern", "face", pin)
    assert not edit["edits"] and edit["recipe"]["pairs"]["VO"] == -30
    run(root, "apply", "face", save(root, "pin.patch", edit))
    accepted = snapshot(root / "face")
    assert accepted[Path("KestrelCut.ttf")] == initial[Path("KestrelCut.ttf")]
    assert "conflict" in run(root, "apply", "face", stale, status=1)["error"]
    assert snapshot(root / "face") == accepted
    run(root, "pack", "face", "KestrelCut.html")
    return source


def browser(path):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 390, "height": 850})
        page.goto(path.as_uri())
        page.wait_for_selector("#proof:visible")
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
        # Fix the actual local proof to the same measure for every spelling.
        page.add_style_tag(content="#sample {width:108px;text-align:left;line-height:1.5;font-size:50px !important}")
        lines = []
        for index in range(5):
            page.select_option("#samples", str(index))
            lines.append(page.eval_on_selector("#sample .font-run", "n => {const r=document.createRange(); r.selectNodeContents(n); return new Set([...r.getClientRects()].map(b => b.y)).size}"))
            assert page.locator("#sample .missing").count() == 0
            node = cdp.send("DOM.querySelector", {"nodeId": doc, "selector": "#sample .font-run"})["nodeId"]
            faces = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert len(faces) == 1 and faces[0]["isCustomFont"] and faces[0]["familyName"] == "Kestrel Cut", faces
        assert lines == [2, 2, 1, 1, 1], lines
        page.select_option("#samples", "5")
        assert page.locator("#sample .missing").count() == 1
        browser.close()


def trial(root):
    source = seed(root)
    run(root, "unpack", "KestrelCut.html", "recipient")
    accepted = snapshot(root / "recipient")
    changed = source.replace(CORNER, SOFT)
    (root / "next.svg").write_text(changed)
    bad = re.sub(r'(<g data-chars="B".*? d=")[^"]+', rf'\g<1>{BROKEN}', changed)
    (root / "broken.svg").write_text(bad)
    save(root, "names.json", NAMES)
    flags = ("--from", "before.svg", "--samples", "names.json", "--try-font")
    recipe = run(root, "kern", "recipient", "--recipe")
    assert recipe["pairs"]["VO"] == -30
    recipe["rules"][0][2] = -24
    save(root, "first-fit.json", recipe)
    broken = run(root, "sketch", "recipient", "broken.svg", *flags, "--proof", "broken.html", "--patch", "blocked.json", "--kern", "first-fit.json", status=1)
    assert broken["omitted"] == ["B"] and not (root / "blocked.json").exists()
    assert [s["advance"] for s in broken["samples"]["lines"][:3]] == [2196, 2196, 2140]
    raw = embedded(root / "broken.html")
    browser(root / "broken.html")
    # This zero paints successfully but conflicts with the hand-edited
    # page. The repertoire grid must omit it as well as the broken B.
    assert bad.count("Q417 135 417 390") == 1
    (root / "conflicting.svg").write_text(bad.replace("Q417 135 417 390", "Q415 135 417 390"))
    conflict = run(root, "sketch", "recipient", "conflicting.svg", *flags,
                   "--proof", "conflicting.html", "--patch", "conflicting.json", status=1)
    assert conflict["omitted"] == ["B", "0"] and not (root / "conflicting.json").exists()
    assert any(issue["stage"] == "local" and issue["group"] == "0" for issue in conflict["issues"])
    assert "0" not in embedded(root / "conflicting.html")["coverage"]
    report = run(root, "sketch", "recipient", "next.svg", *flags, "--proof", "trial.html", "--patch", "edit.json", "--kern", "first-fit.json")
    assert snapshot(root / "recipient") == accepted
    built = run(root, "apply", "recipient", "edit.json")
    assert built["targets"] == ["A", "M", "А"]
    assert built["pairs"] == {"VC": {"before": -30, "after": -24}}
    run(root, "pack", "recipient", "Revised.html")
    opened = run(root, "unpack", "Revised.html", "returned")
    assert opened["sha256"] == built["sha256"] == report["trial_sha256"]
    recipe = run(root, "kern", "returned", "--recipe")
    assert recipe["pairs"]["VO"] == -30 and recipe["rules"][0][2] == -24
    recipe["rules"][0][2] = -18
    save(root, "second-fit.json", recipe)
    (root / "second.svg").write_text(changed.replace(SOFT, ROUND))
    revised = run(root, "propose", "returned", "--sheet", "second.svg", "--from", "next.svg", "--kern", "second-fit.json")
    with ExitStack() as stack:
        before, incomplete, after = [stack.enter_context(TTFont(f)) for f in (
            BytesIO(accepted[Path("KestrelCut.ttf")]), BytesIO(base64.b64decode(raw["font"])), root / "returned/KestrelCut.ttf")]
        assert ord("B") not in incomplete.getBestCmap()
        for c in "AАM0":
            assert drawing(incomplete, c) == drawing(after, c)
        assert drawing(before, "0") == drawing(after, "0")
        for c in "AАM":
            assert drawing(before, c)[0] == drawing(after, c)[0]
            assert drawing(before, c)[1] != drawing(after, c)[1]
    second = run(root, "apply", "returned", save(root, "second.json", revised))
    assert second["pairs"] == {"VC": {"before": -24, "after": -18}}
    run(root, "pack", "returned", "Second.html")
    assert run(root, "unpack", "Second.html", "final")["sha256"] == second["sha256"]
    assert json.loads((root / "final/outline.json").read_text())["kern"]["VO"] == -30
    with TTFont(BytesIO(accepted[Path("KestrelCut.ttf")])) as before, TTFont(root / "final/KestrelCut.ttf") as after:
        assert drawing(before, "0") == drawing(after, "0")
        assert drawing(after, "A")[0][0] == drawing(after, "А")[0][0] == 520
    print("Shared corner reaches A, А and M twice. Both advances and the custom zero survive. VC follows −30, −24, −18; VO keeps −30.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    parser.add_argument("--seed", action="store_true", help="build just the first handoff")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    if args.seed:
        seed(root)
    else:
        trial(root)
