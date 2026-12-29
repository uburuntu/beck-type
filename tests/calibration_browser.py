"""Run python3 tests/calibration_browser.py after generating both proof and site."""

import io
import json
import re

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from browser_check import DEMO, PAIRWISE, PAIRWISE_URL, download, settle


DEFAULT = "1101"
FEATURES = ["barred_I", "tailed_l", "single_storey_a", "slashed_zero"]
GLYPHS = {
    "inter": [("I", "I.1"), ("l", "l.ss02"), ("a", "a.1"), ("zero", "zero.slash")],
    "ss3": [("I", "uniA7AE"), ("l.a", "l"), ("a", "a.a"), ("zero", "zero.0s")],
}


def check_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal overflow"


def comparison(page, step, base, prior):
    """Derive the choice from the actual rendered pair, independent of A/B ordering."""
    page.locator(f'#exam[data-ready="true"][data-step="{step}"]').wait_for()
    check_width(page)
    assert page.get_by_role("heading", level=1).inner_text() == "Which looks clearer?"
    assert page.locator(".votes button").evaluate_all("""buttons => {
        const boxes = buttons.map(b => b.getBoundingClientRect());
        return boxes.every((a, i) => boxes.slice(i+1).every(b =>
            a.right <= b.left || a.left >= b.right || a.top >= b.bottom || a.bottom <= b.top));
    }"""), "Overlapping vote buttons"
    charts = page.locator("#exam .exam-chart").evaluate_all("""charts => {
        const loaded = new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family));
        return Object.fromEntries(charts.map(chart => {
            const lines = [...chart.querySelectorAll('.exam-line')];
            const fonts = lines.map(line => getComputedStyle(line).fontFamily.split(',')[0].replaceAll('"',''));
            return [chart.id, {text: lines.map(line => line.textContent), fonts: [...new Set(fonts)],
                               ready: fonts.every(name => loaded.has(name))}];
        }));
    }""")
    a, b = charts["chart-a"], charts["chart-b"]
    assert a["text"] == b["text"] and len(a["text"]) == 4 and all(t.strip() for t in a["text"]), charts
    pair = {}
    for side, chart in (("a", a), ("b", b)):
        assert chart["ready"] and len(chart["fonts"]) == 1, chart
        match = re.fullmatch(rf"pw{base}([01]{{4}})", chart["fonts"][0])
        assert match, (base, chart)
        pair[side] = match[1]
    differences = [i for i in range(4) if pair["a"][i] != pair["b"][i]]
    assert len(differences) == 1 and prior in pair.values(), (step, prior, pair)
    return pair, differences[0]


def check_flip(page):
    positions = []
    for side in ("a", "b"):
        page.click("#view-" + side)
        chart = page.locator("#chart-" + side)
        chart.wait_for()
        positions.append(chart.evaluate("""e => {
            const r = e.getBoundingClientRect();
            return [r.x + scrollX, r.y + scrollY, r.width];
        }"""))
    assert all(abs(a - b) < 1 for a, b in zip(*positions)), positions
    page.click("#view-both")
    boxes = []
    for side in ("a", "b"):
        line = page.locator(f"#chart-{side} .exam-line").first
        line.wait_for()
        boxes.append(line.bounding_box())
    assert any(abs(boxes[0][axis] - boxes[1][axis]) > 1 for axis in ("x", "y")), boxes


def check_result(page, base, bits):
    page.locator("#result").wait_for()
    check_width(page)
    profile = json.loads(download(page, "#result-profile"))
    choices = dict(zip(FEATURES, (digit == "1" for digit in bits)))
    assert profile == {"version": 1, "base": base, "choices": choices}, (profile, bits)
    assert list(profile["choices"]) == FEATURES
    assert all(type(value) is bool for value in profile["choices"].values())
    payload = download(page, "#result-font")
    series = {"inter": "A", "ss3": "B"}[base]
    with TTFont(io.BytesIO(payload), checkChecksums=2) as font:
        assert font["name"].getBestFamilyName() == f"Beck Pairwise {series}{bits}"
        cmap = font.getBestCmap()
        for char, options, digit in zip("Ila0", GLYPHS[base], bits):
            assert cmap[ord(char)] == options[int(digit)], (base, bits, char, cmap[ord(char)])
    assert any(path.read_bytes() == payload for path in (PAIRWISE / "fonts").glob(f"{base}-{bits}-*.ttf"))


def exercise(page, hosted):
    if hosted:
        page.goto(PAIRWISE_URL)
    else:
        page.set_content(DEMO.read_text(encoding="utf8"))
    first = comparison(page, 1, "inter", DEFAULT)
    check_flip(page)
    assert comparison(page, 1, "inter", DEFAULT) == first, "Viewing a chart cast a vote"
    if hosted:
        page.set_viewport_size({"width": 681, "height": 768})
        assert comparison(page, 1, "inter", DEFAULT) == first
        page.set_viewport_size({"width": 1280, "height": 768})
    # Leave after a non-default answer. Manual settings must pick it up.
    pair, _ = first
    changed = next(side for side, bits in pair.items() if bits != DEFAULT)
    page.click("#vote-" + changed)
    comparison(page, 2, "inter", pair[changed])
    page.click("#manual-link")
    page.locator("#sample").wait_for()
    settle(page)
    assert page.locator("[data-choice]").evaluate_all(
        "inputs => inputs.map(el => Number(el.checked)).join('')"
    ) == pair[changed]
    page.click("#fit-link")
    comparison(page, 1, "inter", pair[changed])
    if hosted:
        page.goto(PAIRWISE_URL)
    else:
        # Start a fresh document before reinjecting the offline specimen.
        page.goto("about:blank")
        page.set_content(DEMO.read_text(encoding="utf8"))

    # Exercise both buttons on the same decision, then discard the partial fitting.
    for side in ("a", "b"):
        pair, index = comparison(page, 1, "inter", DEFAULT)
        page.click("#vote-" + side)
        _, second = comparison(page, 2, "inter", pair[side])
        assert second != index
        page.click("#exam-back" if side == "a" else "#exam-restart")

    base = "ss3" if hosted else "inter"
    if hosted:
        page.select_option("#fitting-base", base)
    seen = set()
    bits = DEFAULT
    for step in range(1, 5):
        before = bits
        pair, index = comparison(page, step, base, before)
        assert index not in seen, (step, seen, index)
        seen.add(index)
        # Change every default on desktop. Mobile retains all four via no preference.
        side = next(s for s in pair if pair[s] != before) if hosted else "same"
        bits = pair.get(side, before)
        page.click("#vote-" + side)
    check_result(page, base, bits)

    page.click("#result-review")
    pair, reviewed = comparison(page, 4, base, before)
    assert reviewed == index
    other = next(s for s in pair if pair[s] != bits)
    page.click("#vote-" + other)
    bits = pair[other]
    check_result(page, base, bits)
    page.click("#result-edit")
    page.locator("#sample").wait_for()
    settle(page)
    assert page.input_value("#base") == base
    assert page.locator("[data-choice]").evaluate_all(
        "inputs => inputs.map(el => Number(el.checked)).join('')"
    ) == bits


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
        for width, hosted in [(1280, True), (375, False)]:
            errors = []
            page = browser.new_page(viewport={"width": width, "height": 890},
                                    accept_downloads=True, service_workers="block")
            page.set_default_timeout(12000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def serve(route):
                url = route.request.url
                if hosted and url == PAIRWISE_URL:
                    return route.fulfill(path=PAIRWISE / "index.html")
                path = url.removeprefix(PAIRWISE_URL)
                if hosted and url.startswith(PAIRWISE_URL) and re.fullmatch(
                    r"fonts/(inter|ss3)-[01]{4}-[0-9a-f]{12}\.ttf", path
                ):
                    return route.fulfill(path=PAIRWISE / path, content_type="font/ttf")
                errors.append("Unexpected request to " + url)
                route.abort()

            page.route("**://**", serve)
            exercise(page, hosted)
            page.close()
            assert not errors, errors
            print(f"{width}px passed for calibration, review, exports and manual editing")
        browser.close()


if __name__ == "__main__":
    main()
