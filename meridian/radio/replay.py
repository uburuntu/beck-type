"""Build the Night shift notebook twice and optionally exercise it in Chromium."""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def build(binary, output):
    source = output / "source"
    source.mkdir()
    for name in ("base.ttf", "OFL.txt"):
        shutil.copyfile(HERE.parent / name, source / name)
    recipe = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))
    for name in ["recipe.json", *recipe["preview_files"]]:
        shutil.copyfile(HERE / name, source / name)

    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    plan = run("web-plan", source / "recipe.json")
    (output / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    require(plan["ready"], "Review the coverage and budget in plan.json")
    kit = output / "kit"
    report = run("web", source / "recipe.json", kit)
    size = (kit / "font.woff2").stat().st_size
    expected = plan["profiles"][recipe["layout"]]["bytes"]
    require(size == report["bytes"] == expected <= 74_000, "WOFF2 budget mismatch")
    require(report["mappings"] == plan["source_mappings"], "Incomplete coverage")
    require({"calt", "zero"} <= set(report["features"]), "Missing layout features")
    for name in recipe["preview_files"]:
        require((HERE / name).read_bytes() == (kit / name).read_bytes(), f"Changed {name}")

    repeat = output / "repeat"
    run("web", kit / "recipe.json", repeat)
    original = {p.name: p.read_bytes() for p in kit.iterdir()}
    require(original == {p.name: p.read_bytes() for p in repeat.iterdir()}, "Rebuild differs")
    print(f"{size:,} bytes, {report['mappings']:,} mappings, identical rebuild")
    return kit


def exercise(page, kit, output):
    # Fulfill every request in memory from the generated kit, even when offline.
    origin = "http://radio.invalid/"
    files = {origin + p.name: p for p in kit.iterdir()}

    def serve(route):
        path = files.get(route.request.url)
        if path is None:
            route.abort()
        else:
            route.fulfill(path=path)

    page.route("**/*", serve)
    page.goto(origin + "index.html")
    page.evaluate("document.fonts.ready")
    for name, width in (("phone", 390), ("desktop", 1280)):
        page.set_viewport_size({"width": width, "height": 900})
        require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name)
        page.screenshot(path=output / f"{name}.png", full_page=True)

    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    for selector in (".call", "code", "[lang=el]", "[lang=ru]", "h1", "#observation"):
        node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": selector})
        fonts = cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]
        require(
            fonts and all(f["isCustomFont"] and f["familyName"] == "JetBrains Mono" for f in fonts),
            f"Unexpected font in {selector}: {fonts}",
        )

    page.keyboard.press("Tab")
    for key, frequency in (("Left", "7.175"), ("Right", "7.075"), ("Right", "7.125")):
        page.keyboard.press("Arrow" + key)
        selected = page.locator('.band button:focus[aria-pressed="true"]')
        require(
            selected.inner_text() == page.locator("#frequency").inner_text() == frequency,
            f"Dial did not reach {frequency}",
        )

    # Isolate the type so rasterizing the SVG behind it cannot affect the comparison.
    page.add_style_tag(content=".plate { background-image: none }")
    require(
        page.locator("h1").evaluate("e => getComputedStyle(e).fontWeight") == "600",
        "Headline should be set at 600",
    )
    for selector, change in (
        (".call", 'font-feature-settings:"zero" 0'),
        ("code", 'font-feature-settings:"calt" 0'),
        ("h1", "font-weight:400"),
    ):
        node = page.locator(selector).first
        on = node.screenshot()
        node.evaluate("(el, css) => el.style.cssText = css", change)
        off = node.screenshot()
        node.evaluate("el => el.removeAttribute('style')")
        require(on != off and on == node.screenshot(), f"Check rendering of {selector}")
    print("Chromium verified the custom face, feature toggles, weight and keyboard")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="glyphry", help="CLI executable")
    parser.add_argument("--keep", type=Path, help="new directory for kits and evidence")
    parser.add_argument("--browser", action="store_true", help="run Playwright checks")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        output = args.keep or Path(temp)
        if args.keep:
            if output.exists():
                parser.error("--keep must name a new directory")
            output.mkdir(parents=True)
        kit = build(args.binary, output)
        if args.browser:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=shutil.which("chromium"))
                exercise(browser.new_page(), kit, output)
                browser.close()


if __name__ == "__main__":
    main()
