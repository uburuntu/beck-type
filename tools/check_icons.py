"""Check a generated icon specimen in offline Chromium with Playwright and fontTools."""

import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import re
import shutil

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


def character(icon):
    return chr(int(icon["code"][2:], 16))


def check_font(data, source):
    raw = base64.b64decode(data["font"], validate=True)
    if source:
        assert raw == source.read_bytes(), "Specimen embeds a different TTF"
    with TTFont(BytesIO(raw)) as font:
        cmap = font.getBestCmap()
        for icon in data["icons"]:
            glyph = cmap[ord(character(icon))]
            assert font["hmtx"][glyph] == (icon["advance"], icon["left"]), glyph
        return font["name"].getDebugName(6)


def rendered(page, postscript):
    # The computed CSS family alone cannot catch browser fallback.
    cdp = page.context.new_cdp_session(page)
    try:
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        root = cdp.send("DOM.getDocument")["root"]["nodeId"]
        nodes = cdp.send("DOM.querySelectorAll", {"nodeId": root, "selector": ".glyph"})["nodeIds"]
        assert nodes
        for node in nodes:
            fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert len(fonts) == 1 and fonts[0]["isCustomFont"], fonts
            assert fonts[0]["glyphCount"] == 1 and fonts[0]["postScriptName"] == postscript, fonts
    finally:
        cdp.detach()


def selected(page, icon):
    assert page.locator("[role=radio][aria-checked=true]").count() == 1
    assert page.locator("[aria-checked=true] .glyph").text_content() == character(icon)
    assert page.locator("#preview .glyph").all_text_contents() == [character(icon)] * 11
    for key, selector in (("name", "#name"), ("label", "h2"), ("file", "#file")):
        assert page.locator(selector).text_content() == icon[key]
    for key in ("advance", "left"):
        assert page.locator("#" + key).text_content() == f"{icon[key]} units"
    assert page.locator("#code").inner_text() == "Copy " + icon["code"]
    assert page.locator("[aria-checked=true]").evaluate("""node => {
        const tile = node.getBoundingClientRect(), grid = node.parentElement.getBoundingClientRect()
        return tile.top >= grid.top-1 && tile.bottom <= grid.bottom+1
    }"""), "Selected icon is outside the grid"


def fits(page):
    assert page.evaluate("""() => {
        const fields = ['#grid', '#preview', 'h1', 'footer', '.tools', '.hero', 'dl']
        const centers = row => Array.from(row.children, node => {
            const rect = node.getBoundingClientRect()
            return rect.left + rect.width / 2
        })
        const ruler = centers(document.querySelector('.ruler'))
        const rows = [...document.querySelectorAll('.samples')]
        return rows.every(row => centers(row).every((x,i) => Math.abs(x - ruler[i]) < 1)) &&
            document.documentElement.scrollWidth <= innerWidth &&
            fields.every(selector => {
                const node = document.querySelector(selector)
                return node.scrollWidth <= node.clientWidth + 1
            })
    }"""), page.viewport_size


def controls(page, icons):
    slider = page.get_by_role("slider")
    slider.focus()
    for key, size in (("Home", 16), ("End", 96)):
        page.keyboard.press(key)
        assert (
            page.locator("#grid .glyph").first.evaluate("n => getComputedStyle(n).fontSize")
            == f"{size}px"
        )
        assert (
            page.locator(".samples .glyph").evaluate_all(
                "nodes => nodes.map(n => parseInt(getComputedStyle(n).fontSize))"
            )
            == [16, 24, 32, 48, 64] * 2
        )
        fits(page)
    page.keyboard.press("Tab")
    page.keyboard.press("Space")
    assert page.locator("#invert").get_attribute("aria-pressed") == "true"
    page.keyboard.press("Tab")
    assert page.locator("[role=radio]:focus").count() == 1
    for key, index in (("End", -1), ("ArrowRight", 0), ("ArrowLeft", -1), ("Home", 0)):
        page.keyboard.press(key)
        selected(page, icons[index])
    if len(icons) > 1:
        page.keyboard.press("ArrowDown")
        assert page.get_by_role("radio").first.get_attribute("aria-checked") == "false"
        page.keyboard.press("ArrowUp")
        selected(page, icons[0])
        page.locator("#prev").click()
        selected(page, icons[-1])
        page.locator("#next").click()
        selected(page, icons[0])
    search = page.get_by_role("searchbox")
    search.fill("no match " * 80)
    assert page.locator("#empty").is_visible() and page.locator("#preview").is_hidden()
    search.fill(icons[-1]["code"].lower())
    search.press("Enter")
    selected(page, icons[-1])
    search.press("Escape")
    assert page.get_by_role("radio").count() == len(icons)
    selected(page, icons[-1])


def copy(page, icon):
    # Paste back into this offline page, with no clipboard permission grants.
    search = page.get_by_role("searchbox")
    for selector, value in (("#code", icon["code"]), ("#character", character(icon))):
        page.locator(selector).click()
        search.focus()
        search.press("Control+v")
        assert search.input_value() == value
        search.press("Escape")
    page.evaluate("document.execCommand = () => false")
    page.locator("#character").click()
    assert page.locator("#manual").is_visible()
    assert page.evaluate("window.getSelection().toString()") == character(icon)


def edits(page, icons, shot):
    changed = [i for i in icons if i.get("change") == "redrawn"]
    selected(page, changed[0] if changed else icons[0])
    assert page.locator("[data-revised]").count() == len(changed)
    if not changed:
        assert page.locator("#compare").is_hidden()
        return
    for icon in changed:
        page.get_by_role("radio").nth(icons.index(icon)).click()
        samples = page.locator(".samples.dark")
        proposal = samples.screenshot()
        page.locator("#old").tap()
        assert page.locator("#old").get_attribute("aria-pressed") == "true"
        assert page.locator("#left").text_content() == str(icon["before"]["left"]) + " units"
        assert (
            samples.evaluate("node=>getComputedStyle(node.querySelector('.glyph')).fontFamily")
            == "AcceptedIcon"
        )
        shot("original")
        page.locator("#new").press("Space")
        assert page.locator("#new").get_attribute("aria-pressed") == "true"
        assert samples.screenshot() == proposal
        selected(page, icon)
        page.locator("#old").click()
        page.locator("#next").click()
        assert page.locator("#old").get_attribute("aria-pressed") == "false"
    page.get_by_role("radio").first.click()


def verify(proof, source=None, screens=None, original=None):
    html = proof.read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    assert match, "Expected an icon specimen with an embedded JSON catalog"
    data = json.loads(match.group(1))
    icons = data["icons"]
    postscript = check_font(data, source)
    if original:
        assert base64.b64decode(data["original"], validate=True) == original.read_bytes()
    issues = []
    if screens:
        screens.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, has_touch=True, reduced_motion="reduce")
        page.set_default_timeout(20000)
        page.on("pageerror", lambda error: issues.append(str(error)))
        page.on("request", lambda req: issues.append(req.url))

        def load(width, height, doc=html):
            page.set_viewport_size({"width": width, "height": height})
            page.set_content(doc)
            page.wait_for_selector(".tile")
            page.evaluate("document.fonts.ready")
            fits(page)

        def shot(name):
            if screens:
                page.screenshot(path=screens / f"{name}.png", full_page=True)

        load(1280, 820)
        assert page.locator("#family").text_content() == data["family"]
        assert page.locator("#notice").text_content() == data["notice"]
        assert page.locator("#grid .glyph").all_text_contents() == list(map(character, icons))
        assert page.locator("#grid b").all_text_contents() == [icon["label"] for icon in icons]
        rendered(page, postscript)
        shot("desktop")
        edits(page, icons, shot)
        controls(page, icons)
        for width in (1060, 821, 820, 600, 390, 320):
            load(width, 844 if width >= 390 else 640)
            if width == 390:
                shot("phone")
            page.get_by_role("radio").last.tap()
            selected(page, icons[-1])
            fits(page)
        rendered(page, postscript)
        shot("compact")

        def fixture(**updates):
            payload = json.dumps({**data, **updates}).replace("<", r"\u003c")
            return html[: match.start(1)] + payload + html[match.end(1) :]

        literal = '</script><b id="injected">test</b> & "ملف"'
        wide = {**icons[0], "label": literal, "name": "key_" * 40, "file": "draw" * 32 + ".svg"}
        load(
            320,
            640,
            fixture(family="文字" * 60 + literal, icons=[wide], notice="NOTICE" * 160 + literal),
        )
        assert not page.locator("#injected").count()
        assert page.locator("#family").text_content().endswith(literal)
        assert page.locator("#notice").text_content().endswith(literal)
        assert page.locator("#next").is_disabled()
        selected(page, wide)
        for count, width in ((12, 1280), (200, 320)):
            more = [
                {**icons[i % len(icons)], "name": f"item-{i}", "label": "Ёж • 蜂 • ذهب"}
                for i in range(count)
            ]
            load(width, 740, fixture(icons=more))
            page.get_by_role("radio").first.press("End")
            selected(page, more[-1])
            page.get_by_role("searchbox").fill("Е\u0308ж")
            assert page.get_by_role("radio").count() == count
            page.get_by_role("searchbox").fill("ITEM-11")
            page.get_by_role("searchbox").press("Enter")
            selected(page, more[11])
        load(390, 844)
        page.get_by_role("radio").first.click()
        copy(page, icons[0])
        page.set_content(fixture(font="AA=="))
        page.wait_for_function("document.getElementById('loading').textContent.includes('Rebuild')")
        assert page.locator("#preview").is_hidden()
        browser.close()
    assert not issues, issues
    print(
        f"{postscript} · {len(icons)} icons · offline Chromium · keyboard, touch, preview, copy and layout passed"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--font", type=Path, help="Compare the embedded bytes against this TTF")
    parser.add_argument("--screens", type=Path, help="Write desktop and phone screenshots here")
    parser.add_argument("--original", type=Path, help="Compare the original embedded TTF too")
    args = parser.parse_args()
    verify(args.proof, args.font, args.screens, args.original)
