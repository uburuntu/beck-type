"""Exercise the built page using offline Chromium. Optionally write PNG proofs."""

import argparse
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


def check_type(page):
    """Check which font the browser used for SVG text and numeric output."""
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    query = "#line1, #line2, #note, header span, output, footer span"
    nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": query})["nodeIds"]
    assert len(nodes) == 10
    for node in nodes:
        used = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert used and all(f["isCustomFont"] and f["familyName"] == "Knotbit" for f in used), used
    session.detach()


def counter_box(page):
    # Turn a spare tile. A real move updates both the board and the counter.
    return page.evaluate("""() => {
        const spare = document.querySelectorAll('.tile')[3];
        const el = document.querySelector('output');
        const boxes = new Set();
        for (let i=0; i<100; i++) {
            if (i) spare.click();
            if (el.textContent !== String(i).padStart(2,'0')) throw Error('Turn failed');
            const range = document.createRange();
            range.selectNodeContents(el);
            const b = range.getBoundingClientRect();
            if (!b.width || !b.height) throw Error('Hidden counter');
            boxes.add([b.x,b.y,b.width,b.height].join(','));
        }
        document.querySelector('#reset').click();
        if (boxes.size !== 1) throw Error('Moving counter');
        return [...boxes][0];
    }""")


def check_layout(page, proofs):
    readings = {}
    for language in ["en", "ru"]:
        if page.locator("html").get_attribute("lang") != language:
            page.locator("#language").click()
        check_type(page)
        for width, height in [
            (1280, 800),
            (1366, 768),
            (768, 1024),
            (844, 390),
            (320, 568),
            (390, 844),
        ]:
            page.set_viewport_size({"width": width, "height": height})
            problems = page.evaluate("""() => {
                const fails = [];
                const doc = document.documentElement;
                if (doc.scrollWidth > innerWidth || doc.scrollHeight > innerHeight) fails.push('scroll');
                const nodes = document.querySelectorAll('main button, #note, #moves, .tray, .postie');
                for (const node of nodes) {
                    const r = node.getBoundingClientRect();
                    if (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1)
                        fails.push(node.id || node.className);
                    if (node.matches('button') && !node.ariaLabel && !node.textContent.trim())
                        fails.push('unnamed button');
                    if (node.matches('#moves, header button, footer button')
                        && (node.scrollWidth > node.clientWidth+1 || node.scrollHeight > node.clientHeight+1))
                        fails.push('overflow in ' + node.id);
                }
                // The speech bubble deliberately extends below the note box.
                const note = document.getElementById('note');
                const range = document.createRange();
                range.selectNodeContents(note);
                const text = range.getBoundingClientRect();
                if (text.width > note.clientWidth || text.height > note.clientHeight) fails.push('instruction text');
                return fails;
            }""")
            assert not problems, (language, width, height, problems)
            if proofs and width in [1280, 390]:
                suffix = "-phone" if width == 390 else ""
                page.screenshot(path=proofs / (language + suffix + ".png"))
            readings[language, width, height] = counter_box(page)
    return readings


def play(page, proofs):
    tiles = page.locator(".tile")
    counter = page.locator("output")
    assert tiles.count() == 16 and counter.inner_text() == "00"
    assert tiles.first.is_disabled() and tiles.last.is_disabled()
    # Deliberately make a mistake. Switching language must preserve the board.
    tiles.nth(3).tap()
    page.locator("#language").tap()
    assert counter.inner_text() == "01" and page.title() == "SNAIL MAIL"
    page.locator("#undo").tap()
    assert counter.inner_text() == "00" and page.locator("#undo").is_disabled()
    page.keyboard.press("ArrowDown")
    assert tiles.nth(7).evaluate("node => document.activeElement === node")
    page.keyboard.press("Space")
    assert counter.inner_text() == "01"
    page.locator("#reset").click()
    assert counter.inner_text() == "00"

    page.set_viewport_size({"width": 1280, "height": 800})
    page.locator("#selector").click()
    assert page.locator("#levels button").count() == 6
    page.keyboard.press("Escape")
    assert not page.locator("dialog").is_visible()

    # These are the independently calculated optimal lengths. Solve only through the UI.
    for number, length in enumerate([3, 5, 8, 10, 12, 14], 1):
        assert page.locator("#selector").inner_text().endswith(f"{number:02}")
        assert counter.inner_text() == "00"
        for _ in range(length):
            page.locator("#action").press("Enter")
            marked = page.locator(".tile.mark")
            assert marked.count() == 1 and marked.evaluate(
                "node => document.activeElement === node"
            )
            page.keyboard.press("Enter")
        assert counter.inner_text() == f"{length:02}"
        assert page.locator("#board button:enabled").count() == 0
        assert page.locator("#action").inner_text() == ("REPLAY" if number == 6 else "NEXT")
        if number == 1:
            if proofs:
                page.screenshot(path=proofs / "delivered.png")
            page.locator("#undo").click()
            assert counter.inner_text() == "02" and tiles.nth(14).is_enabled()
            tiles.nth(14).click()
            assert page.locator("#action").inner_text() == "NEXT"
        page.locator("#action").press("Enter")

    assert page.locator("#selector").inner_text() == "LEVEL 01"
    page.locator("#selector").click()
    page.locator("#levels button").nth(2).click()
    assert page.locator("#selector").inner_text() == "LEVEL 03"
    page.locator("#selector").click()
    page.locator("#levels button").first.click()
    page.locator("#language").click()
    page.emulate_media(reduced_motion="no-preference")
    for i in [6, 9, 14]:
        tiles.nth(i).click()
    assert page.locator("#note").inner_text() == "ДОСТАВЛЕНО!"
    assert page.locator("#flight").count() == 1
    assert page.locator("#action").inner_text() == "ДАЛЬШЕ"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--proofs", type=Path)
    parser.add_argument(
        "--candidate",
        type=Path,
        help="compare every counter and replay each route with another build",
    )
    parser.add_argument("--browser", default=which("chromium"))
    args = parser.parse_args()
    if args.proofs:
        args.proofs.mkdir(parents=True, exist_ok=True)
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.browser)

        def check(html, proofs=None):
            page = browser.new_page(offline=True, reduced_motion="reduce", has_touch=True)
            page.on("pageerror", lambda exc: failures.append(str(exc)))
            page.on(
                "request",
                lambda req: failures.append(req.url) if req.url.startswith("http") else None,
            )
            page.set_content(html.read_text(encoding="utf-8"))
            page.evaluate("document.fonts.ready")
            readings = check_layout(page, proofs)
            play(page, proofs)
            page.close()
            return readings

        original = check(args.html, args.proofs)
        if args.candidate:
            assert original == check(args.candidate)
            print("Matched 00–99 across both games, six viewport sizes and two languages.")
        browser.close()
    assert not failures, failures
    print(
        "Passed offline Chromium: English and Russian, 6 viewports, Knotbit glyphs, touch, keys, mouse, 6 routes."
    )


if __name__ == "__main__":
    main()
