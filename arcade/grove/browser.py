"""Exercise Pip Grove in offline Chromium at two widths and two weights."""

import argparse
from pathlib import Path
import shutil
import unicodedata

from playwright.sync_api import expect, sync_playwright

from render import HERE, page

EXTRA = "ĀāĒēĪīŪūČčŠšŽžĖėĢģĶķĻļŅņĄąĘęĮįŲų"
LABELS = "Āboli Ķirši Rīga Živilė Ūla Ērika Ļaudis Ģirts Rūta Ieva i ī į Ģ ģ"


def check_fonts(tab):
    """Check the actual CSS families, including the NFD label inside the stall."""
    session = tab.context.new_cdp_session(tab)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]

    def custom(selector):
        node = session.send(
            "DOM.querySelector", {"nodeId": root, "selector": selector}
        )["nodeId"]
        found = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(found) == 1 and found[0]["isCustomFont"], (selector, found)

    names = ".fruit:nth-child(2) small"
    assert tab.locator(names).text_content() == unicodedata.normalize(
        "NFD", "Ģirts + Živilė"
    )
    custom(names)
    # The strip is temporary. Keep it outside the saved gameplay screenshots.
    tab.evaluate("""() => {
      const strip = document.createElement("div")
      strip.id = "probe"
      strip.style.cssText = "width:1024px; background:white; color:black; white-space:pre"
      document.body.append(strip)
    }""")
    strip = tab.locator("#probe")
    for size in [16, 32]:
        for button in [1, 0]:
            tab.locator(".weights button").nth(button).click()
            strip.evaluate(
                "(el,size) => el.style.font = size+'px/'+size*1.25+'px var(--face)'",
                size,
            )
            for sample in [LABELS, EXTRA]:
                pair = []
                for form in ["NFC", "NFD"]:
                    text = unicodedata.normalize(form, sample)
                    strip.evaluate("(el, sample) => el.textContent = sample", text)
                    tab.evaluate("document.fonts.ready")
                    assert strip.text_content() == text
                    assert strip.evaluate("el => el.scrollWidth === el.offsetWidth")
                    custom("#probe")
                    pair.append(strip.screenshot())
                assert pair[0] == pair[1], (size, button, sample)
    strip.evaluate("el => el.remove()")
    # Use the exported font at native grid size. Thickening must add precisely
    # one row to each revised mark and keep both the base and the gap intact.
    delta = tab.evaluate(
        """chars => {
      const canvas = document.createElement("canvas")
      canvas.width = canvas.height = 16
      const ctx = canvas.getContext("2d", {willReadFrequently:true})
      function ink(char, family) {
        ctx.clearRect(0,0,16,16)
        ctx.font = "16px " + family
        ctx.fillText(char,0,12)
        return [...ctx.getImageData(0,0,16,16).data].filter((_,i) => i%4===3)
      }
      return Object.fromEntries([...chars].map(c => {
        const a = ink(c,"Fine"), b = ink(c,"Grove")
        return [c,a.flatMap((v,i) => v===b[i]?[]:[[i%16,i>>4,b[i]-v]])]
      }))
    }""",
        EXTRA + "AEIUaeiu",
    )
    bars = {
        "Ā": (2, 0, 5),
        "ā": (1, 2, 5),
        "Ē": (1, 0, 5),
        "ē": (1, 2, 5),
        "Ī": (1, 0, 4),
        "Ū": (2, 0, 5),
        "ū": (1, 2, 5),
    }
    expected = {c: [[x + i, y, 255] for i in range(w)] for c, (x, y, w) in bars.items()}
    assert {c: d for c, d in delta.items() if d} == expected, delta
    # A last-row Latvian comma can touch the first row of the next line.
    # Keep the actual line spacing used by the small labels in the safe case.
    leading = tab.locator(".fruit small").first.evaluate(
        "el => parseInt(getComputedStyle(el).lineHeight)"
    )
    assert tab.evaluate(
        """leading => {
      const canvas = document.createElement("canvas")
      canvas.width = 16
      canvas.height = 40
      const ctx = canvas.getContext("2d")
      ctx.font = "16px Grove"
      return [16,leading].map(step => {
        ctx.clearRect(0,0,16,40)
        ctx.fillText("Ģ",0,12)
        ctx.fillText("Ā",0,12+step)
        const pixels = ctx.getImageData(0,15,16,2).data
        return [...pixels.slice(0,64)].some((a,i) => i%4===3 && a && pixels[i+64])
      })
    }""",
        leading,
    ) == [True, False]
    session.detach()


def exercise(browser, source, touch=False, save=False):
    width, height = (390, 844) if touch else (960, 720)
    tab = browser.new_page(
        viewport={"width": width, "height": height},
        offline=True,
        has_touch=touch,
        is_mobile=touch,
    )
    errors = []
    tab.on("pageerror", lambda e: errors.append(str(e)))
    tab.on("request", lambda req: errors.append(req.url[:80]))
    tab.set_content(source)
    tab.evaluate("document.fonts.ready")
    fruit = tab.locator(".fruit")
    weights = tab.locator(".weights button")
    score = tab.locator("output")
    status = tab.locator("#message")
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    expect(score).to_have_text("0 / 5")
    expect(status).to_have_text("Ķirši / Vyšnios")
    if touch:
        for button in tab.locator("button").all():
            dimensions = button.bounding_box()
            assert min(dimensions["height"], dimensions["width"]) >= 44
        fruit.nth(2).tap()
        expect(status).to_have_text("Vēlreiz! / Dar kartą!")
        expect(score).to_have_text("0 / 5")
        fruit.nth(1).tap()
        fruit.nth(0).tap()
        weights.first.tap()
        expect(weights.first).to_have_attribute("aria-pressed", "true")
        expect(score).to_have_text("2 / 5")
        expect(status).to_have_text("Bumbieri / Kriaušės")
        if save:
            tab.screenshot(path=HERE / "phone.png")
        for index in [2, 1, 0]:
            fruit.nth(index).tap()
    else:
        if save:
            tab.screenshot(path=HERE / "stall.png")
        for key in [
            "Enter",
            "ArrowLeft",
            "Enter",
            "ArrowLeft",
            "Enter",
            "ArrowLeft",
            "Enter",
            "ArrowLeft",
            "Enter",
        ]:
            tab.keyboard.press(key)
    expect(score).to_have_text("5 / 5")
    expect(status).to_have_text("Paldies! / Ačiū!")
    expect(tab.locator(".done")).to_have_count(5)
    if touch:
        tab.locator("#again").tap()
    else:
        tab.keyboard.press("Enter")
    expect(score).to_have_text("0 / 5")
    expect(status).to_have_text("Bumbieri / Kriaušės")
    if not touch:
        tab.keyboard.press("ArrowRight")
        tab.keyboard.press("Enter")
        expect(score).to_have_text("1 / 5")
        tab.keyboard.press("r")
        expect(score).to_have_text("0 / 5")
        check_fonts(tab)
    tab.locator("summary").click()
    expect(tab.locator("pre")).to_be_visible()
    assert tab.locator("pre").text_content() == (HERE.parent / "pip/OFL.txt").read_text(
        encoding="utf-8"
    )
    assert not errors, errors
    tab.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fine", type=Path)
    parser.add_argument("bold", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument(
        "--save", action="store_true", help="refresh stall.png and phone.png"
    )
    args = parser.parse_args()
    source = page(args.fine, args.bold)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for touch in [False, True]:
            exercise(browser, source, touch, args.save)
        print(
            f"Chromium {browser.version} passed the Pip Grove game and lettering checks."
        )
        browser.close()
