"""Approve a scoped advance, then revise a class recipe through a private kit."""

from base64 import b64encode
import argparse
import json
from pathlib import Path
import subprocess

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


def run(root, *args, status=0):
    p = subprocess.run(["glyphry", *args], cwd=root, text=True, capture_output=True)
    assert p.returncode == status, (args, p.stderr, p.stdout[:600])
    return json.loads(p.stdout or p.stderr)


def save(root, path, value):
    (root / path).write_text(json.dumps(value, ensure_ascii=False))
    return path


def wraps(fonts):
    words = ["AV AV", "АВ АВ", "00 00"]
    rules = []
    for i, path in enumerate(fonts):
        data = b64encode(path.read_bytes()).decode("ascii")
        rules.append(f'@font-face {{font-family:Variant{i};src:url(data:font/ttf;base64,{data})}}')
    rows = "".join(f'<p style="font-family:Variant{i}">{w}</p>' for i in range(len(fonts)) for w in words)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        page.set_content(f'<style>{"".join(rules)} p {{width:108px;font-size:50px;font-kerning:normal}}</style>{rows}')
        page.evaluate("document.fonts.ready")
        lines = page.locator("p").evaluate_all("""nodes => nodes.map(p => {
            const text = document.createRange();
            text.selectNodeContents(p);
            return new Set([...text.getClientRects()].map(r => r.y)).size;
        })""")
        browser.close()
    assert lines == [1, 1, 1, 2, 2, 1], lines
    return lines


def trial(root):
    def outline(width, x=70):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="800" viewBox="0 -50 {width} 800"><path d="M{x} 200h300v480h-300Z"/></svg>'

    def patch(name, args):
        return save(root, name, run(root, *args))

    def snapshot(project):
        return {p.relative_to(root / project): p.read_bytes() for p in (root / project).rglob("*") if p.is_file()}

    groups = ["AА", "VВ", "C", "O", "Q", "0"]
    name = "face"
    run(root, "init", name, "Draft Edit", "--outline", "--empty")
    blocks = [f'<g data-chars="{chars}" data-width="480"><rect x="{70 + i}" y="200" width="300" height="480"/></g>'
              for i, chars in enumerate(groups)]
    (root / "base.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg">' + "".join(blocks) + '</svg>')
    recipe = {"version": 1, "classes": {"round": "COQ"},
              "rules": [["V", {"class": "round"}, -30]], "pairs": {"VO": -30, "AV": -12, "АВ": -12}}
    pairs = save(root, "initial.json", recipe)
    edit = patch("base.json", ("propose", name, "--sheet", "base.svg", "--tabular", "0", "--kern", pairs))
    run(root, "apply", name, edit)
    before = snapshot(name)
    (root / "before.ttf").write_bytes(before[Path("DraftEdit.ttf")])
    assert run(root, "redraw", name, "A", "accepted.svg")["group"] == "AА"
    original_page = (root / "accepted.svg").read_text()
    (root / "wide.svg").write_text(original_page.replace('width="480"', 'width="520"').replace('0 -50 480 800', '0 -50 520 800'))
    (root / "redrawn.svg").write_text(outline(520, 74))
    (root / "digit.svg").write_text(outline(520, 75))
    normal = run(root, "propose", name, "AА", "wide.svg", status=1)
    assert "change the advance" in normal["error"]
    for group, file, message in [("A", "wide.svg", "whole group"),
                                  ("AА", "redrawn.svg", "keep the outline"),
                                  ("0", "digit.svg", "fixed-width figures")]:
        result = run(root, "propose", name, "--advance", group, file, status=1)
        assert message in result["error"], result
    width = run(root, "propose", name, "--advance", "AА", "wide.svg")
    assert (width[0]["before_advance"], width[0]["after_advance"]) == (480, 520)
    width_patch = save(root, "wide.json", width)
    width[0]["after_advance"] = 530
    tampered = save(root, "mismatch.json", width)
    assert "page widths" in run(root, "apply", name, tampered, status=1)["error"]
    candidates = save(root, "labels.json", ["AV AV", "АВ АВ", "00 00", "VC VO VQ"])
    review = run(root, "sheet", name, width_patch, "--samples", candidates, "--proof", "width.html")
    shared = next(g for g in review["groups"] if g["group"] == "AА")
    assert (shared["before"]["advance"], shared["advance"]) == (480, 520)
    preview = run(root, "preview", name, width_patch, "--fonts", "candidate")
    assert before == snapshot(name)
    made = run(root, "apply", name, width_patch)
    assert made["sha256"] == preview["sha256"] and made["targets"] == ["A", "А"]
    after = snapshot(name)
    assert (root / "candidate/DraftEdit.ttf").read_bytes() == after[Path("DraftEdit.ttf")]
    assert json.loads(after[Path("outline.json")])["kern"] == json.loads(before[Path("outline.json")])["kern"]
    with TTFont(root / "before.ttf") as initial, TTFont(root / "face/DraftEdit.ttf") as revised:
        for c in "AАVВCOQ0":
            glyph = initial.getBestCmap()[ord(c)]
            assert initial["glyf"][glyph] == revised["glyf"][glyph]
            old, left = initial["hmtx"][glyph]
            assert revised["hmtx"][glyph] == (old + (40 if c in "AА" else 0), left)
    assert "conflict" in run(root, "apply", name, width_patch, status=1)["error"]
    assert after == snapshot(name)
    lines = wraps([root / "before.ttf", root / "face/DraftEdit.ttf"])

    run(root, "pack", name, "width-kit.html")
    run(root, "unpack", "width-kit.html", "recipient")
    name = "recipient"
    reopened = snapshot(name)
    assert reopened[Path("DraftEdit.ttf")] == after[Path("DraftEdit.ttf")]
    updated = {"version": 1, "classes": {"round": "CO"}, "rules": [["V", {"class": "round"}, -24]]}
    draft = save(root, "ambiguous.json", updated)
    reject = run(root, "kern", name, draft, status=1)
    assert "VC" in reject["error"], reject
    updated["keep"] = ["VC"]
    draft = save(root, "ambiguous.json", updated)
    reject = run(root, "kern", name, draft, status=1)
    assert "VO" in reject["error"], reject
    assert reopened == snapshot(name)
    updated["keep"] = ["VO"]
    updated["pairs"] = {"VC": -24, "VQ": None}
    draft = save(root, "reviewed.json", updated)
    approved = patch("class-change.json", ("kern", name, draft))
    applied = run(root, "apply", name, approved)
    assert applied["pairs"] == {"VC": {"before": -30, "after": -24}, "VQ": {"before": -30, "after": None}}
    adjusted = json.loads(snapshot(name)[Path("outline.json")])["kern"]
    assert adjusted == {"AV": -12, "АВ": -12, "VC": -24, "VO": -30}
    run(root, "pack", name, "class-kit.html")
    run(root, "unpack", "class-kit.html", "last")
    assert snapshot(name)[Path("DraftEdit.ttf")] == snapshot("last")[Path("DraftEdit.ttf")]
    final = {"version": 1, "classes": {"round": "CQ"}, "rules": [["V", {"class": "round"}, -24]]}
    draft = save(root, "again.json", final)
    edit = patch("converged.json", ("kern", "last", draft))
    change = run(root, "apply", "last", edit)
    assert change["pairs"] == {"VQ": {"before": None, "after": -24}}
    print(json.dumps({"browser_lines": lines, "advance": [480, 520], "first_recipe": applied["pairs"],
                      "second_recipe": change["pairs"], "held_exception": {"VO": -30}}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    trial(root)
