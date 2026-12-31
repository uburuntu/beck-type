"""Play Wren Express in Chromium with an independent solver for the five clues."""

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

OFL = Path(__file__).resolve().parents[1] / "port/OFL.txt"


def matches(level, code):
    # Both O letters are hollow. Only zeros carry the ticket star.
    s = code.replace("О", "O")
    return (
        s.count("0") == 3,
        s.startswith("0") and s.endswith("0"),
        "000" in s,
        s[:3] == s[-3:],
        s == s[::-1],
    )[level]


def fits(page):
    assert page.evaluate("""() =>
      document.body.scrollHeight <= innerHeight && document.body.scrollWidth <= innerWidth
      && [...document.querySelectorAll('.face, .code, .order, #clue')].every(el =>
          el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().bottom <= innerHeight)
    """), (page.viewport_size, page.locator("body").bounding_box())


def trip(page, width, height, lang, misses, touch):
    page.set_viewport_size({"width": width, "height": height})
    if page.locator("html").get_attribute("lang") != lang:
        page.locator("#language").click()
    tickets = page.locator(".pick")
    assert page.locator(".pick:enabled").count() == 3
    page.locator("#help").click()
    page.keyboard.press("2")
    assert page.locator(".pick:enabled").count() == 3
    assert page.locator("dialog").is_visible()
    if not page.locator("pre").is_visible():
        page.locator("summary").click()
    assert page.locator("pre").inner_text().strip() == OFL.read_text().strip()
    page.keyboard.press("Escape")
    for level in range(5):
        assert page.locator("#route .arrived").count() == level + 1
        fits(page)
        codes = page.locator(".code").all_text_contents()
        if not level:
            assert "O0О-700" in codes
        answers = [matches(level, c) for c in codes]
        assert answers.count(True) == 1, codes
        if misses:
            for j, bad in enumerate(i for i, valid in enumerate(answers) if not valid):
                tickets.nth(bad).tap()
                assert page.locator(".miss").count() == j + 1
                assert page.locator("#advance").is_hidden()
                assert tickets.nth(bad).is_disabled()
                page.keyboard.press(str(bad + 1))
                assert page.locator(".miss").count() == j + 1
                fits(page)
                if not j and not level:
                    for _ in range(2):
                        page.locator("#language").tap()
                        assert page.locator(".code").all_text_contents() == codes
                        assert page.locator(".miss").count() == 1
        winner = answers.index(True)
        if touch:
            tickets.nth(winner).tap()
        else:
            page.keyboard.press(str(winner + 1))
        fits(page)
        assert page.locator(".hit .code").inner_text() == codes[winner]
        assert page.locator("#route .arrived").count() == level + 2
        assert page.locator(".pick:enabled").count() == 0
        assert page.locator("#advance").is_visible()
        if level == 4:
            score = page.locator("#punch").inner_text()
            assert score.endswith(("0" if misses else "5") + " / 5"), score
            assert page.locator("#advance").get_attribute("aria-describedby") == "punch"
        if touch:
            page.locator("#advance").tap()
        else:
            # Native button repeats must never punch the next ticket.
            for _ in range(5):
                page.keyboard.down("Enter")
            page.keyboard.up("Enter")
        assert page.locator(".pick:enabled").count() == 3
    assert page.locator("#route .arrived").count() == 1
    print(width, height, lang, "touch" if touch else "keyboard", score)


def used_face(page):
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    node = session.send("DOM.querySelector", dict(nodeId=root, selector=".code"))["nodeId"]
    fonts = session.send("CSS.getPlatformFontsForNode", dict(nodeId=node))["fonts"]
    assert len(fonts) == 1 and fonts[0]["isCustomFont"] and fonts[0]["glyphCount"] == 7, fonts
    assert fonts[0]["postScriptName"] == "WrenExpress-Regular", fonts
    session.detach()


def check(args):
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(offline=True, has_touch=True, reduced_motion="reduce")
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda req: errors.append(req.url[:60]))
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            # Freeze the shuffle for the proofs only.
            page.evaluate("() => { window.savedRandom = Math.random; Math.random = () => 0.6 }")
        page.set_content(args.html.read_text(encoding="utf-8"))
        page.evaluate("document.fonts.ready")
        used_face(page)
        if args.screenshots:
            page.evaluate("() => { Math.random = window.savedRandom }")
            for width, height, file in [
                (1366, 768, "desktop.png"),
                (740, 360, "landscape.png"),
                (390, 844, "phone.png"),
            ]:
                page.set_viewport_size(dict(width=width, height=height))
                if width == 390:
                    page.locator("#language").tap()
                fits(page)
                page.screenshot(path=args.screenshots / file)
        for options in [
            (1366, 768, "en", False, False),
            (320, 568, "ru", True, True),
            (390, 844, "en", True, True),
            (740, 360, "ru", False, False),
            (540, 320, "en", False, True),
            (1280, 720, "ru", False, False),
        ]:
            trip(page, *options)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--chromium")
    parser.add_argument("--screenshots", type=Path)
    check(parser.parse_args())
