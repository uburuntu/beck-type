"""Check the live label and its standalone SVG in offline Chromium. Save four PNGs."""

import argparse
from base64 import b64encode
from html import escape
from io import BytesIO
from pathlib import Path
import shutil

from PIL import Image, ImageChops, ImageStat, PngImagePlugin
from playwright.sync_api import sync_playwright


def check_type(page, family):
    page.evaluate("document.fonts.ready")
    assert page.locator('button[aria-pressed="true"]').get_attribute("value") == family
    words = page.locator("text.word")
    runs = words.all_text_contents()
    assert runs == ["SPLASH!", "ПЛЮХ!"] + ["✦"] * 10, runs
    families = words.evaluate_all("words => words.map(word => getComputedStyle(word).fontFamily)")
    assert families == [family, family] + ["Splash"] * 10, families

    # Both drafts share an internal name. Check for fallback in each word and every star.
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": "text.word"})
    for node, run in zip(nodes["nodeIds"], runs, strict=True):
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["familyName"] == "Splish Splash", (run, fonts)
        assert fonts[0]["isCustomFont"] and fonts[0]["glyphCount"] == len(run), (run, fonts)
    session.detach()


def capture(subject):
    return Image.open(BytesIO(subject.screenshot())).convert("RGB")


def check_art(label, before, restored, standalone):
    assert label.size == before.size == restored.size == standalone.size == (1280, 1440)
    # Check the visible ink, since CSS can update without repainting the SVG copies.
    edit = ImageChops.difference(label, before)
    changed = {
        "first S": (150, 100, 250, 250),
        "A": (600, 100, 700, 220),
        "second S": (750, 90, 850, 220),
        "Ю": (640, 970, 765, 1115),
    }
    for name, box in changed.items():
        assert max(ImageStat.Stat(edit.crop(box)).mean) > 2, f"{name} did not change"
    for box in [(900, 100, 1010, 230), (350, 980, 525, 1100), (600, 1260, 650, 1320)]:
        assert not edit.crop(box).getbbox(), ("H, Л or ✦ changed", box)

    for box in [(90, 30, 1170, 333), (200, 900, 1080, 1220)]:
        expected = label.crop(box)
        assert not ImageChops.difference(expected, restored.crop(box)).getbbox(), box
        # Chromium antialiases the standalone image and inline text differently.
        delta = ImageChops.difference(expected, standalone.crop(box))
        assert max(ImageStat.Stat(delta).mean) < 4, ("Standalone rendering differs", box)


def check(root):
    html = (root / "label.html").read_text(encoding="utf-8")
    svg = (root / "label.svg").read_text(encoding="utf-8")
    notice = (root / "final" / "RIGHTS.txt").read_text(encoding="utf-8").strip()
    assert svg in html and notice and escape(notice) in svg
    for stage, source in [("first", html), ("final", svg)]:
        font = (root / stage / "SplishSplash.ttf").read_bytes()
        assert b64encode(font).decode("ascii") in source, f"Missing {stage} font"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, viewport={"width": 1280, "height": 1560})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request", lambda req: errors.append(req.url) if req.url.startswith("http") else None
        )
        page.set_content(html)
        card = page.locator("svg")
        check_type(page, "Splash")
        label = capture(card)
        page.get_by_role("button", name="First drawing").click()
        check_type(page, "First")
        before = capture(card)
        page.get_by_role("button", name="Water drops").click()
        check_type(page, "Splash")
        restored = capture(card)

        page.set_viewport_size({"width": 390, "height": 844})
        check_type(page, "Splash")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert card.bounding_box()["width"] == 390
        phone = capture(page)

        page.set_viewport_size({"width": 1280, "height": 1440})
        uri = "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode("ascii")
        page.set_content(f'<!doctype html><body style="margin:0"><img src="{uri}">')
        page.locator("img").evaluate("image => image.decode()")
        standalone = capture(page.locator("img"))
        browser.close()
    assert not errors, errors
    check_art(label, before, restored, standalone)
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Description", notice)
    images = {"label": label, "before": before, "phone": phone, "standalone": standalone}
    for name, image in images.items():
        image.save(root / f"{name}.png", pnginfo=metadata)
    print("Verified both live wordmarks, stars, phone layout and standalone SVG offline")


def silhouettes(root, steps):
    """Measure the changed fraction of the source ink, including antialiasing."""
    import json

    here = Path(__file__).resolve().parent
    measure = (here / "measure.js").read_text().strip().removesuffix(";")

    def uri(path, mime="image/svg+xml"):
        return f"data:{mime};base64," + b64encode(path.read_bytes()).decode("ascii")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True)
        results = []
        for stage, folder, letters in steps:
            font = uri(root / stage / "SplishSplash.ttf", "font/ttf")
            for letter in letters:
                name = f"u{ord(letter):04X}.svg"
                for size in [80, 200, 500]:
                    job = dict(
                        letter=letter,
                        source=uri(here / folder / name),
                        prepared=uri(root / folder / name),
                        font=font,
                        size=size,
                    )
                    result = page.evaluate(measure, job)
                    results.append(dict(stage=stage, letter=letter, size=size, **result))
                    if stage == "first" and letter == "A" and size == 500:
                        # A filled counter must fail even if the letter keeps its advance.
                        bad = (here / folder / name).read_bytes().replace(b"#ffffff", b"#071622", 1)
                        bad_uri = "data:image/svg+xml;base64," + b64encode(bad).decode("ascii")
                        damaged = page.evaluate(measure, {**job, "prepared": bad_uri})
                        assert damaged["svg"] > 0.02, damaged
        browser.close()
    (root / "ink.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for size, bound in [(80, 0.04), (200, 0.015), (500, 0.008)]:
        samples = [row for row in results if row["size"] == size]
        for medium in ["svg", "font"]:
            worst = max(samples, key=lambda row: row[medium])
            print(size, medium, worst["letter"], f"{worst[medium]:.3%}")
            assert worst[medium] < bound, worst


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing label.html and label.svg")
    if not __debug__:
        parser.error("Verification requires assertions. Run without -O.")
    check(parser.parse_args().root)
