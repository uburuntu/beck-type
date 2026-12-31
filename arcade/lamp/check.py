"""Compare both Sugar Lamp editions in offline Chromium on desktop and phone."""

import argparse
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LABELS = {
    "h1 span": ("BoldItalic", 2),
    "p, li span, footer span": ("Regular", 10),
    "strong": ("Bold", 4),
    "i": ("Italic", 4),
}


def render(browser, page, phone, save, edition):
    width, height = (390, 844) if phone else (1130, 800)
    tab = browser.new_page(
        viewport={"width": width, "height": height}, offline=True, is_mobile=phone
    )
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    tab.on("request", lambda request: errors.append(request.url[:100]))
    tab.set_content(page)
    tab.evaluate("document.fonts.ready")
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    assert tab.locator("meta[name=rights]").get_attribute("content") == (
        HERE / "fonts/RIGHTS.txt"
    ).read_text(encoding="utf8")

    # Ask Chromium which face painted each element. A loaded font can still lose to fallback.
    session = tab.context.new_cdp_session(tab)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    labels = []
    for selector, (style, count) in LABELS.items():
        nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": selector})
        assert len(nodes["nodeIds"]) == count, selector
        for i, node in enumerate(nodes["nodeIds"]):
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            label = tab.locator(selector).nth(i)
            text = label.text_content()
            actual = [(f["postScriptName"], f["isCustomFont"], f["glyphCount"]) for f in fonts]
            assert actual == [(f"SugarLamp-{style}", True, len(text))], (text, actual)
            box = label.bounding_box()
            labels.append((text, box, tab.screenshot(clip=box)))
    if save:
        tab.screenshot(path=save / (("phone-" if phone else "") + edition + ".png"))
    assert not errors, errors
    tab.close()
    return labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--screenshots", type=Path, help="new directory for the four views")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir()
    first = args.first.read_text(encoding="utf8")
    revised = args.revised.read_text(encoding="utf8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for phone in (False, True):
            before = render(browser, first, phone, args.screenshots, "first")
            after = render(browser, revised, phone, args.screenshots, "revised")
            for (label, box, pixels), (text, new_box, new_pixels) in zip(before, after, strict=True):
                assert (label, box) == (text, new_box), label
                assert (pixels != new_pixels) == any(c in label for c in "AА☕"), label
        print(f"Chromium {browser.version} checked all 20 labels in both editions at both sizes.")
        browser.close()
