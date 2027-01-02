"""Prove that an incomplete browser sketch paints only its valid drawings."""

from base64 import b64decode
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess

from playwright.sync_api import sync_playwright


def run(root, *args, status=0):
    p = subprocess.run(["glyphry", *args], cwd=root, text=True, capture_output=True)
    assert p.returncode == status, (args, p.stderr, p.stdout[:600])
    return json.loads(p.stdout or p.stderr)


def save(root, path, value):
    (root / path).write_text(json.dumps(value, ensure_ascii=False))
    return path


def verify_browser(root, data):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 360, "height": 850}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.goto((root / "broken.html").as_uri())
        page.wait_for_selector("#proof:visible")
        trial = page.eval_on_selector("#data", "n => JSON.parse(n.textContent)")
        assert sha256(b64decode(trial["font"])).hexdigest() == data["trial_sha256"]
        assert not trial["original"]
        assert page.get_by_text("Incomplete sketch").is_visible()
        assert trial["trial"]["omitted"] == ["B", "0"]
        assert "B U+0042, 0 U+0030" in page.inner_text("#trialStatus")
        assert "Samples to review · 2, 3, 4" in page.inner_text("#trialStatus")
        assert "accepted pair adjustments are unavailable" in page.inner_text("#trialStatus")
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
        def used_fonts():
            page.locator("#sample").bounding_box()
            nodes = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "#sample .font-run"})["nodeIds"]
            return [font for node in nodes for font in cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]]

        for size in ["24", "64"]:
            page.select_option("#size", size)
            page.select_option("#samples", "0")
            assert page.text_content("#sample") == "CAC"
            fonts = used_fonts()
            assert len(fonts) == 1 and fonts[0]["isCustomFont"] and fonts[0]["familyName"] == "Draft Check", fonts
            page.select_option("#samples", "1")
            assert page.text_content("#sample") == "AA"
            assert page.locator("#sample .missing").count() == 2
            assert sum(font["glyphCount"] for font in used_fonts() if font["isCustomFont"]) == 2
        page.fill("#title", "B0@")
        assert page.text_content("#sample") == "" and not used_fonts()
        page.click("#gallery")
        expected = [g["group"][0] for g in trial["groups"]]
        shown = []
        while True:
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            shown.extend(page.locator("#index .tile b").all_text_contents())
            if page.locator("#nextPage").is_disabled():
                break
            page.click("#nextPage")
        assert shown == expected and len(shown) == 17
        assert not errors, errors
        browser.close()


def trial(root):
    def snapshot():
        return {p.relative_to(root / "face"): p.read_bytes() for p in (root / "face").rglob("*") if p.is_file()}

    run(root, "init", "face", "Draft Check", "--outline", "--empty")
    blocks = [f'<g data-chars="{c}" data-width="500"><rect x="{i + 70}" y="180" width="300" height="500"/></g>'
              for i, c in enumerate(["AА", *"BCDEFGHIJKLMNOPQR"])]
    source = '<svg xmlns="http://www.w3.org/2000/svg">' + ''.join(blocks) + '</svg>'
    (root / "base.svg").write_text(source)
    kern = save(root, "pairs.json", {"AC": -10, "AB": -20})
    edit = save(root, "base.json", run(root, "propose", "face", "--sheet", "base.svg", "--kern", kern))
    run(root, "apply", "face", edit)
    (root / "zero.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="500" height="800" '
                                   'viewBox="0 -50 500 800"><path d="M90 180H380V680H90Z"/></svg>')
    zero = save(root, "zero.json", run(root, "propose", "face", "--add", "0", "zero.svg", "--tabular", "0"))
    run(root, "apply", "face", zero)
    before = snapshot()
    bad = source.replace('<rect x="71" y="180" width="300" height="500"/>',
                         '<path d="M50 100L360 550L50 550L360 100Z"/>')
    (root / "broken.svg").write_text(bad)
    labels = save(root, "labels.json", ["CAC", "ABBA", "A0A", "A\u0301C"])
    report = run(root, "sketch", "face", "broken.svg", "--from", "base.svg", "--try-font", "--samples", labels,
                 "--proof", "broken.html", "--patch", "broken.json", status=1)
    assert not report["complete"] and not (root / "broken.json").exists()
    assert report["samples"]["incomplete"] == [2, 3, 4]
    assert before == snapshot()
    verify_browser(root, report)
    (root / "fixed.svg").write_text(source.replace('x="72"', 'x="73"'))
    healthy = run(root, "sketch", "face", "fixed.svg", "--from", "base.svg", "--try-font", "--samples", labels,
                  "--proof", "complete.html", "--patch", "complete.json")
    assert healthy["complete"] and healthy["candidate_sha256"] == healthy["trial_sha256"]
    run(root, "apply", "face", "complete.json")
    assert healthy["trial_sha256"] == sha256((root / "face/DraftCheck.ttf").read_bytes()).hexdigest()
    print("Incomplete font verified in Chromium at 24 and 64 px. Complete preview matched the applied TTF.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    trial(root)
