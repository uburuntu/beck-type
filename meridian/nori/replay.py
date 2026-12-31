"""Build, inspect and replay the Nori Aquarium kit. Run from the repository root."""

import argparse
from base64 import b64encode
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
INTER = Path("vendor/inter")
LABELS = {
    "en": ("Flapjack octopus", "Moon jelly", "Golden puffer"),
    "ru": ("Морской блинчик", "Лунная медуза", "Золотой аротрон"),
}
WEIGHTS = (
    "Thin",
    "ExtraLight",
    "Light",
    "Regular",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
    "Black",
)
CLOCK = "11:00 – 20:00"
NUMBERS = {"zero": 1, "tnum": 1, "calt": 1}


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def inspect(run, font, output):
    """Compare the exported WOFF2 against the original TTF at the exhibit's settings."""
    evidence = {}

    def shape(path, lang, text, weight, optical, features):
        switches = [arg for k, v in features.items() for arg in ("--feature", f"{k}={v}")]
        proof = run(
            "inspect",
            path,
            text,
            "--language",
            lang,
            "--axis",
            f"wght={weight}",
            "--axis",
            f"opsz={optical}",
            *switches,
        )
        check(not proof["missing_direct"] and not proof["shaped_missing"], text)
        check(proof["language"] == lang and proof["features"] == features, text)
        check(
            proof["axes"]["wght"]["value"] == weight and proof["axes"]["opsz"]["value"] == optical,
            text,
        )
        return proof["glyphs"]

    for lang, labels in LABELS.items():
        for text in (*labels, CLOCK, "700 ₽"):
            settings = (900, 32, {"cv11": 1}) if text in labels else (500, 14, NUMBERS)
            original = shape(INTER / "roman.ttf", lang, text, *settings)
            delivered = shape(font, lang, text, *settings)
            # Subsetting renumbers glyphs. Compare advances, clusters, ink and offsets.
            for glyphs in (original, delivered):
                for glyph in glyphs:
                    del glyph["id"]
            check(original == delivered, f"Shaping changed for {lang} {text}")
            evidence[f"{lang} {text}"] = delivered

    # Inside the same face, check the actual contextual colon, slashed zero and tabular one.
    active = shape(font, "en", CLOCK, 500, 14, NUMBERS)
    for tag, index in (("calt", 2), ("zero", 3), ("tnum", 0)):
        off = shape(font, "en", CLOCK, 500, 14, {**NUMBERS, tag: 0})
        check(active[index]["id"] != off[index]["id"], f"No visible {tag} selection")
    (output / "positions.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print("Six headings, hours and prices match the source in English and Russian")


def build(binary, output):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    source = output / "source"
    source.mkdir()
    recipe = json.loads((HERE / "recipe.json").read_bytes())
    shutil.copyfile(INTER / "roman.ttf", source / "base.ttf")
    shutil.copyfile(INTER / "OFL.txt", source / "OFL.txt")
    for name in ["recipe.json", *recipe["preview_files"]]:
        shutil.copyfile(HERE / name, source / name)

    plan = run("web-plan", source / "recipe.json")
    (output / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    check(plan["ready"], "Check the Nori coverage and budget in plan.json")
    kit = output / "kit"
    report = run("web", source / "recipe.json", kit)
    face = kit / "font.woff2"
    size = face.stat().st_size
    expected = plan["profiles"][recipe["layout"]]
    check(
        report == expected and size == report["bytes"] <= recipe["max_bytes"], "WOFF2 plan mismatch"
    )
    check(
        report["variations"] == "preserve" and report["keep_features"] == recipe["keep_features"],
        "Missing requested delivery settings",
    )
    check(not plan["profiles"]["all"]["within_budget"], "Reconsider the budget for full layout")
    check(
        "calt" in plan["profiles"]["text"]["omitted_features"], "Review the compact layout choices"
    )
    check({"calt", "zero", "tnum", "cv11"} <= set(report["features"]), "Missing layout features")
    check(
        "font-weight: 100 900;" in (kit / "font.css").read_text(), "CSS weight range was narrowed"
    )
    expected_codes = {cp for lo, hi in recipe["ranges"] for cp in range(lo, hi + 1)} | set(
        map(ord, recipe["include"])
    )
    with TTFont(face) as font:
        check(set(font.getBestCmap()) == expected_codes, "Changed character coverage")
        axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes}
        check(axes == {"opsz": (14, 14, 32), "wght": (100, 400, 900)}, "Variable axes changed")
        names = {
            font["name"].getDebugName(i.subfamilyNameID): i.coordinates["wght"]
            for i in font["fvar"].instances
        }
        check(names == dict(zip(WEIGHTS, range(100, 901, 100))), f"Named weights changed: {names}")

    for original in source.iterdir():
        check(
            original.read_bytes() == (kit / original.name).read_bytes(), f"Changed {original.name}"
        )
    repeat = output / "repeat"
    run("web", kit / "recipe.json", repeat)
    files = {p.name: p.read_bytes() for p in kit.iterdir()}
    check(files == {p.name: p.read_bytes() for p in repeat.iterdir()}, "Rebuild differs")
    print(
        f"{size:,} bytes, {report['mappings']} mappings, two axes, nine weights, identical rebuild"
    )
    inspect(run, face, output)
    return kit


def standalone(kit, dest):
    """Embed this exhibit's seven public resources, including Inter's OFL."""
    html = (kit / "index.html").read_text(encoding="utf8")

    def data(name, mime):
        return f"data:{mime};base64," + b64encode((kit / name).read_bytes()).decode("ascii")

    css = (
        (kit / "font.css")
        .read_text(encoding="utf8")
        .replace("url('font.woff2')", "url('" + data("font.woff2", "font/woff2") + "')")
    )
    html = html.replace('<link rel="stylesheet" href="font.css">', f"<style>{css}</style>")
    for name, mime in [
        ("theme.css", "text/css"),
        ("guide.js", "text/javascript"),
        ("wildlife.js", "text/javascript"),
        ("OFL.txt", "text/plain"),
    ]:
        attr = "src" if name.endswith(".js") else "href"
        ref = f'{attr}="{name}"'
        check(html.count(ref) == 1, f"Review the reference to {name} before packing")
        html = html.replace(ref, f'{attr}="{data(name, mime + ";charset=utf-8")}"')
    check(html.count("data:") == 5 and "font.woff2" not in html, "Check embedded files")
    with dest.open("x", encoding="utf8") as out:
        out.write(html)
    print(f"Open {dest} offline")


def exercise(page, kit, output, offline=None):
    """Use only the kit's HTML, scripts, stylesheets and WOFF2. Block external requests."""
    origin = "https://nori.invalid/"
    files = {origin + p.name: p for p in kit.iterdir()}
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    if offline:
        files = {origin + "index.html": offline}
    page.route(
        "**/*",
        lambda r: r.fulfill(path=files[r.request.url]) if r.request.url in files else r.abort(),
    )
    page.context.set_offline(True)
    page.goto(origin + "index.html")
    page.evaluate("document.fonts.ready")
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    document = cdp.send("DOM.getDocument")["root"]["nodeId"]

    def verify_font(*selectors):
        for selector in selectors:
            node = cdp.send("DOM.querySelector", {"nodeId": document, "selector": selector})
            fonts = cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]
            check(
                fonts and all(f["isCustomFont"] and f["familyName"] == "Inter" for f in fonts),
                f"Unexpected font in {selector}: {fonts}",
            )

    def compare(selector, change, restore):
        node = page.locator(selector)
        before = node.screenshot()
        change()
        after = node.screenshot()
        restore()
        check(before != after and before == node.screenshot(), f"Check rendering of {selector}")

    def plate(lang, index):
        active = page.locator('#choices button[aria-pressed="true"]')
        name = " ".join(page.locator("h1").inner_text().split())
        check(name == active.get_attribute("aria-label") == LABELS[lang][index], "Wrong plate")
        check(
            page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
            f"Overflow on {name}",
        )
        verify_font("h1 span:first-child", "h1 span:last-child", "#story", "#latin")

    click = page.click
    plate("en", 0)
    license_link = page.locator("#fontname")
    check(license_link.get_attribute("download") == "OFL.txt", "License filename changed")
    if offline:
        with page.expect_download() as result:
            click("#fontname")
        notice = result.value
        check(notice.suggested_filename == "OFL.txt", "Check the downloaded filename")
        payload = notice.path().read_bytes()
    else:
        # Chromium handles navigation downloads outside the intercepted HTTP context.
        payload = bytes(
            license_link.evaluate(
                "async link => Array.from(new Uint8Array(await (await fetch(link.href)).arrayBuffer()))"
            )
        )
    check(payload == (kit / "OFL.txt").read_bytes(), "License changed")
    page.mouse.move(0, 0)
    verify_font("#clock", "#price")
    page.screenshot(path=output / "desktop.png", full_page=True)
    options = [f"{w} {i}00" for i, w in enumerate(WEIGHTS, 1)]
    check(
        page.locator("#weight option").all_text_contents() == options,
        "Named weight controls changed",
    )
    samples = set()
    for value in range(100, 901, 100):
        page.select_option("#weight", str(value))
        samples.add(page.locator("h1").screenshot())
    check(len(samples) == 9, "Two weight choices produced the same heading")
    compare("h1", lambda: click("#text"), lambda: click("#display"))
    compare(
        "h1", lambda: page.select_option("#size", ".73"), lambda: page.select_option("#size", "1")
    )
    compare("h1", lambda: click("#cv11"), lambda: click("#cv11"))
    for tag in ("#zero", "#tnum"):
        compare("#clock", lambda: click(tag), lambda: click(tag))

    # The code profile centers punctuation on the clock. Hold the digit styles fixed.
    clock = page.locator("#clock")
    compare(
        "#clock",
        lambda: clock.evaluate(
            """e => e.style.fontFeatureSettings = '"tnum" 1, "zero" 1, "calt" 0'"""
        ),
        lambda: clock.evaluate("e => e.removeAttribute('style')"),
    )

    # Reduced motion holds the greeting until the visitor activates the portrait again.
    greet = page.locator("#greet")
    canvas = page.locator("#animal")
    resting = canvas.evaluate("c => c.toDataURL()")
    greet.press("Enter")
    check(canvas.evaluate("c => c.toDataURL()") != resting, "No response to a greeting")
    greet.press("Space")
    check(canvas.evaluate("c => c.toDataURL()") == resting, "Greeting did not reset")
    page.locator("#choices button").first.focus()
    for key, index in (("Left", 2), ("Left", 1), ("Right", 2)):
        page.keyboard.press("Arrow" + key)
        plate("en", index)
        check(
            page.locator('#choices button:focus[aria-pressed="true"]').count(),
            "Lost keyboard focus",
        )

    page.set_viewport_size({"width": 390, "height": 844})
    click("#ru")
    plate("ru", 2)
    verify_font("#mobile-clock")
    page.mouse.move(0, 0)
    page.screenshot(path=output / "phone.png", full_page=True)
    click("#prev")
    plate("ru", 1)
    compare("h1", lambda: click("#cv11"), lambda: click("#cv11"))
    click("#prev")
    page.set_viewport_size({"width": 320, "height": 760})
    plate("ru", 0)
    paused = canvas.evaluate("c => c.toDataURL()")
    click("#pause")
    page.wait_for_function(
        "state => document.querySelector('#animal').toDataURL() !== state", arg=paused
    )
    click("#pause")
    held = canvas.evaluate("c => c.toDataURL()")
    page.wait_for_timeout(250)
    check(held == canvas.evaluate("c => c.toDataURL()"), "Pause did not freeze the portrait")
    check(not errors, errors)
    print("Chromium verified Inter, rendered settings, navigation, motion and mobile layout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory for the kits and evidence")
    parser.add_argument("--standalone", type=Path, help="new single HTML file for offline use")
    parser.add_argument(
        "--browser", action="store_true", help="exercise the exported page with Playwright"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        output = args.keep or Path(temp)
        if args.keep:
            output.mkdir(parents=True)
        kit = build(args.binary, output)
        if args.standalone:
            standalone(kit, args.standalone)
        if args.browser:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page(
                    viewport={"width": 1440, "height": 900}, reduced_motion="reduce"
                )
                exercise(page, kit, output, args.standalone)
                browser.close()


if __name__ == "__main__":
    main()
