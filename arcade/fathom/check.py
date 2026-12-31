"""Offline Chromium exercise. Pass a game directory or a single-file export and a results directory."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

SIZES = [(1220, 768), (390, 844), (320, 568)]
FIRST_DIVE = ["107-701", "OO7-501", "О01-700", "00101001", "О01-079"]
# Measure every default name and both code readouts, and inspect the sprout at
# the topmost point of its motion. Reduced motion keeps captures deterministic.
MEASURE = """() => {
  const rect = selector => document.querySelector(selector).getBoundingClientRect();
  const name = document.querySelector('#person');
  const code = document.querySelector('#code');
  const sub = rect('#sub');
  const sprout = sub.top + 6/124 * sub.height - 3;
  const range = document.createRange();
  const positions = [...code.textContent].map((c,i) => {
    range.setStart(code.firstChild,i);
    range.setEnd(code.firstChild,i+1);
    return range.getBoundingClientRect().x;
  });
  const boxes = ['h1','.score','#language','.rescue','#feedback','#target',
    '#school img','.pilot','#back','#person','#next','#hull','#code','#signal','.position'];
  return {
    name: name.value, lang: name.lang, code: code.textContent, positions,
    fits: name.scrollWidth <= name.clientWidth + 1,
    size: ['#code','#target'].map(k => getComputedStyle(document.querySelector(k)).fontSize),
    visible: boxes.every(k => { const r = rect(k);
      return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight; }),
    spacing: [rect('.score').left - rect('h1').right, rect('#signal').left - rect('#code').right,
      sprout - rect('.rescue').bottom, rect('section').top - (sub.top + 115/124 * sub.height + 5)],
    paint: document.querySelector('#sub').style.backgroundPosition
  };
}"""


def play(browser, kit, output, width, height):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        offline=True,
        has_touch=width < 825,
        reduced_motion="reduce",
        locale="en-US",
    )
    errors, received = [], set()
    assets = {
        "font.css",
        "reef.css",
        "dive.js",
        "font.woff2",
        "garden.svg",
        "pilots.svg",
        "beacon.svg",
    }

    def local(route):
        url = urlsplit(route.request.url)
        name = url.path.removeprefix("/")
        if url.netloc != "reef.test" or (
            name != "index.html" and (name not in assets or kit.is_file())
        ):
            errors.append(route.request.url)
            route.abort()
            return
        path = kit if kit.is_file() else kit / name
        if not path.is_file():
            errors.append(str(path))
            route.abort()
            return
        received.add(name)
        route.fulfill(path=path)

    context.route("**/*", local)
    page = context.new_page()
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto("https://reef.test/index.html")
    page.evaluate("document.fonts.ready")
    # Exclude Chromium's transient tap overlay from reduced-motion captures.
    page.add_style_tag(content="button { -webkit-tap-highlight-color: transparent }")
    assert not errors, errors
    assert received == ({"index.html"} if kit.is_file() else assets | {"index.html"}), received
    press = page.keyboard.press
    locate = page.locator

    def content(selector):
        return locate(selector).inner_text()

    def snap(name):
        page.wait_for_function("!document.querySelector('button:active')")
        page.mouse.move(1, 1)
        page.screenshot(path=output / f"{width}-{name}.png")

    cdp = context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]

    def faces(selector):
        node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"], (selector, fonts)
        assert fonts[0]["postScriptName"] == "FathomFlora-Regular"
        return fonts[0]

    fonts = {key: faces(key) for key in ["#code", "#target", "#feedback"]}
    assert content("#code") == "O01-700" and content("#target") == FIRST_DIVE[0]
    assert page.get_by_role("button", name="Signal", exact=True).count() == 1
    assert page.get_by_role("textbox", name="Pilot name").count() == 1
    assert page.get_by_role("button", name="Previous pilot").count() == 1
    assert page.get_by_role("button", name="Next pilot").count() == 1
    snap("open")
    if width < 825:
        locate("#info").tap()
    else:
        locate("#info").click()
    assert locate("#guide").is_visible()
    press("ArrowRight")
    assert content("#code") == "O01-700"
    locate("#license").click()
    for file in ("CREDITS.txt", "OFL.txt"):
        if kit.is_file():
            assert (Path(__file__).parent / file).read_text().strip() in locate(
                "pre"
            ).text_content()
        else:
            assert locate(f'pre a[href="{file}"]').count() == 1
    press("Escape")
    assert not locate("#guide").is_visible()
    tree = locate("main").aria_snapshot()
    (output / f"{width}-open.aria").write_text(tree + "\n")
    assert "Latin letter O zero one" in tree and "one zero seven dash seven zero one" in tree
    states = []
    for lang in ["en", "ru"]:
        assert locate("html").get_attribute("lang") == lang
        samples = page.evaluate(
            "() => { const measure = "
            + MEASURE
            + """;
            return Array.from({length: 12}, () => {
                const data = measure();
                document.querySelector('#next').click();
                return data;
            });
        }"""
        )
        for sample in samples:
            assert sample["visible"] and sample["fits"] and min(sample["spacing"]) > 0, (
                width,
                sample,
            )
            assert sample["size"] == ["44px", "44px"]
        assert len({r["code"] for r in samples}) == len({r["paint"] for r in samples}) == 12
        assert samples[2]["lang"] == "lt" and samples[2]["name"] == "Mėnulis"
        assert abs(samples[0]["positions"][2] - samples[0]["positions"][0] - 50.6875) < 0.05
        states.append(samples)
        locate("#language").click()
    assert states[0] == states[1], width
    press("ArrowLeft")
    assert content("#count") == "12 / 12"
    press("ArrowRight")
    press("Enter")
    assert content("#feedback") == "No reply. Try again."
    press("ArrowRight")
    if width < 825:
        locate("#next").tap()
        locate("#signal").tap()
    else:
        locate("#next").click()
        locate("#signal").focus()
        for _ in range(4):
            page.keyboard.down("Enter")
        page.keyboard.up("Enter")
    assert content("#feedback") == "Fish rescued!" and content("#progress") == "1 / 5"
    if width != 390:
        snap("saved")
    locate("#language").click()
    assert content("#feedback") == "Рыбка спасена!"
    if width == 390:
        snap("saved-ru")
    for number, target in enumerate(FIRST_DIVE[1:], start=2):
        locate("#signal").click()
        assert content("#target") == target
        # Include one deliberate Latin O vs Cyrillic О near miss.
        if number == 3:
            for _ in range(4):
                press("ArrowLeft")
            assert content("#code") == "O01-700" and "кир." in content("#feedback")
            snap("compare-ru")
            locate("#signal").click()
            assert content("#feedback") == "Нет ответа. Ещё раз!"
        for _ in range(12):
            if content("#code") == target:
                break
            press("ArrowRight")
        if number == 3:
            tree = locate("main").aria_snapshot()
            (output / f"{width}-match-ru.aria").write_text(tree + "\n")
            assert "кириллическая буква о ноль один" in tree
        press("Enter")
        assert content("#progress") == f"{number} / 5"
    assert content("#feedback") == "Все пять спасены!" and content("#target") == "Ошибки 2"
    assert locate("#school img:visible").count() == 5
    snap("complete-ru")

    # Play a complete randomized replay. The first target must require navigation.
    replay = []
    for n in range(5):
        locate("#signal").click()
        goal = content("#target")
        assert goal not in replay and goal != content("#code")
        replay.append(goal)
        for _ in range(12):
            if content("#code") == goal:
                break
            press("ArrowLeft")
        locate("#signal").click()
        assert content("#progress") == f"{n + 1} / 5"
    assert content("#target") == "Ошибки 0"
    index = content("#count")
    person = locate("#person")
    person.fill("Oskar")
    press("ArrowRight")
    assert content("#count") == index
    press("Enter")
    press("ArrowLeft")
    press("ArrowRight")
    assert person.input_value() == "Oskar"
    page.reload()
    assert locate("html").get_attribute("lang") == "ru"
    for _ in range(12):
        if content("#count") == index:
            break
        press("ArrowRight")
    assert person.input_value() == "Oskar"
    assert not errors, errors
    context.close()
    return {
        "sizes": [width, height],
        "received": sorted(received),
        "errors": errors,
        "fonts": fonts,
        "pilots": states[0],
        "replay": replay,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chromium")
    parser.add_argument("--compare", type=Path, help="Earlier browser.json with pilot measurements")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=args.chromium, headless=True, args=["--disable-background-networking"]
        )
        report = {"chromium": browser.version, "runs": []}
        for w, h in SIZES:
            report["runs"].append(play(browser, args.kit, args.output, w, h))
            (args.output / "browser.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            )
            print(f"{w} x {h} passed", flush=True)
        browser.close()
    if args.compare:
        earlier = json.loads(args.compare.read_bytes())
        for a, b in zip(earlier["runs"], report["runs"], strict=True):
            for key in ("sizes", "pilots", "fonts"):
                assert a[key] == b[key], (key, b["sizes"])
        print("The same fonts, 12 pilot layouts and hull positions survived at all three sizes.")
