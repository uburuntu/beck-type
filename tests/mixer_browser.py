"""Run python3 tests/mixer_browser.py after building Pairwise proof and site."""
import base64
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from browser_check import DEMO, SITE, PAIRWISE, PAIRWISE_URL, PRIVATE, download, settle
from calibration_browser import check_width
from wayline_browser import CAPTURE


ROOT = SITE.parents[1]
FEATURES = ["wayline.arrows", "signal.bars", "signal.sparks", "signal.status"]
CHECKS = "#mono-features input[type=checkbox]"
SAMPLE = f"{PRIVATE} -->\n[#####-----] (+)\n[0941873526]"


def ready(page, style, bits, original=False):
    face = f"pwmono{style}{'0000' if original else bits}"
    page.wait_for_function("""face =>
        !document.getElementById('mono-save').disabled &&
        [...document.fonts].some(f => f.family === face && f.status === 'loaded') &&
        ['mono-proof','mono-sample'].every(id =>
          getComputedStyle(document.getElementById(id)).fontFamily.split(',')[0].replaceAll('"','') === face)
    """, arg=face)
    assert page.input_value("#mono-style") == style
    assert page.locator(CHECKS).evaluate_all("els => els.map(el => +el.checked).join('')") == bits
    assert page.locator("#mono-original").get_attribute("aria-pressed") == str(original).lower()
    check_width(page)


def exported(page, style, bits):
    saved = download(page, "#mono-profile")
    assert PRIVATE.encode() not in saved
    assert json.loads(saved) == {
        "version": 2, "base": "plexmono", "style": style,
        "features": [key for key, bit in zip(FEATURES, bits) if bit == "1"],
    }
    with page.expect_download() as event:
        page.click("#mono-save")
    item = event.value
    assert not item.failure() and item.suggested_filename == f"BeckPairwiseM{bits}-{style}.ttf"
    raw = item.path().read_bytes()
    assert PRIVATE.encode() not in raw and PRIVATE.encode("utf-16-be") not in raw
    # Independently capture the exact bytes passed to FontFace by the preview.
    loaded = page.evaluate("name => previewFonts[name]", f"pwmono{style}{bits}")
    assert raw == base64.b64decode(loaded)
    asset = page.evaluate("([s,b]) => data.mixer.bank[s][b]", [style, bits])
    if page.evaluate("data.site"):
        assert asset == f"fonts/plexmono-{style}-{bits}-{sha256(raw).hexdigest()[:12]}.ttf"
        assert raw == (PAIRWISE / asset).read_bytes()
    else:
        assert raw == base64.b64decode(asset)
    with TTFont(io.BytesIO(raw), checkChecksums=2) as font:
        assert font["name"].getBestFamilyName() == f"Beck Pairwise M{bits}"
        assert font["name"].getBestSubFamilyName() == style
        tags = {f.FeatureTag for f in font["GSUB"].table.FeatureList.FeatureRecord}
        assert [f"ss0{i}" in tags for i in range(6, 10)] == [b == "1" for b in bits]
        assert ("calt" in tags) == ("1" in bits)
    return saved, raw


def rebuild(saved, expected):
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        profile = folder / "from-browser.json"
        profile.write_bytes(saved)
        result = json.loads(subprocess.check_output([
            ROOT / "beck", "build", "--family", "pairwise", "--profile", profile, "--out", folder,
        ], cwd=ROOT))
        assert result["ok"]
        ttf, = folder.glob("*.ttf")
        assert ttf.read_bytes() == expected
        assert ttf.with_suffix(".woff2").read_bytes().startswith(b"wOF2")


def replay(page, selected, original):
    toggle = page.locator("#replay .replay-toggle")
    toggle.press("Enter")
    samples = page.locator("#replay .replay-samples p")
    first, second = samples.all_text_contents()
    assert first == second and first != SAMPLE and PRIVATE not in first
    assert samples.evaluate_all("""els => els.every(el =>
        el.clientWidth >= el.scrollWidth &&
        Math.round(el.clientHeight / parseFloat(getComputedStyle(el).lineHeight)) === 3)""")
    # Inspect the loaded fonts to predict the reveal independently of random placement.
    a, b = samples.evaluate_all("els => els.map(el => getComputedStyle(el).fontFamily.split(',')[0])")
    assert {a, b} == {selected, original}, (a, b)
    assert samples.first.screenshot() != samples.last.screenshot()
    page.locator('#replay [data-vote="a"]').press("Space")
    answer = page.inner_text("#replay .replay-outcome")
    assert ("A was your font" if a == selected else "B was your font") in answer
    page.click("#replay .replay-retry")
    assert samples.first.inner_text() != first and not page.is_visible("#replay .replay-outcome")
    page.keyboard.press("Escape")
    assert toggle.get_attribute("aria-expanded") == "false"


def restore(page, payload):
    with page.expect_file_chooser() as chooser:
        page.click("#mono-restore")
    chooser.value.set_files({"name": "saved.json", "mimeType": "application/json", "buffer": payload})


def exercise(page, url, width):
    """Use the hosted Pairwise URL, or None for the self-contained proof."""
    page.set_viewport_size({"width": width, "height": 900})
    if url:
        page.add_init_script(CAPTURE)
        page.goto(url + "#mixer")
    else:
        page.evaluate(CAPTURE)
        page.set_content(DEMO.read_text(encoding="utf8"))
        page.click("#mixer-link")
    page.locator("#mono-editor").wait_for()
    ready(page, "Regular", "1111")
    assert page.locator(CHECKS).evaluate_all("els => els.map(el => el.value)") == FEATURES
    page.fill("#mono-sample", SAMPLE)
    exported(page, "Regular", "1111")

    # Choose a strict subset in the other weight using keyboard controls.
    page.select_option("#mono-style", "Bold")
    for i in (3, 1):
        page.locator(CHECKS).nth(i).press("Space")
    ready(page, "Bold", "1010")
    assert page.input_value("#mono-sample") == SAMPLE
    replay(page, "pwmonoBold1010", "pwmonoBold0000")
    ready(page, "Bold", "1010")
    proof = page.locator("#mono-proof")
    assert proof.text_content() == page.input_value("#mono-sample") == SAMPLE
    chosen = proof.screenshot()
    page.click("#mono-original")
    ready(page, "Bold", "1010", original=True)
    assert proof.text_content() == page.input_value("#mono-sample") == SAMPLE
    assert chosen != proof.screenshot(), "Original and mix look identical"
    saved, raw = exported(page, "Bold", "1010")  # Comparing against the source must not replace the export.
    if url:
        rebuild(saved, raw)
    page.click("#mono-original")
    ready(page, "Bold", "1010")

    for i in (0, 2):
        page.locator(CHECKS).nth(i).press("Space")
    ready(page, "Bold", "0000")
    assert page.locator("#replay .replay-toggle").is_disabled()
    exported(page, "Bold", "0000")
    invalid = {**json.loads(saved), "features": ["signal.bars", "signal.bars"]}
    restore(page, json.dumps(invalid).encode())
    page.wait_for_function("document.getElementById('mono-error').textContent.trim()")
    assert page.is_visible("#mono-error")
    ready(page, "Bold", "0000")
    restore(page, saved)
    ready(page, "Bold", "1010")
    assert not page.inner_text("#mono-error").strip()
    assert exported(page, "Bold", "1010") == (saved, raw)

    for extra in [320, 680, 681, 768, 1024, width]:
        page.set_viewport_size({"width": extra, "height": 900})
        check_width(page)
    page.click("#letters-link")
    page.locator("#sample").wait_for()
    settle(page)
    selected, normal = page.evaluate("""() => ['--face','--normal'].map(key =>
        getComputedStyle(document.documentElement).getPropertyValue(key).trim())""")
    assert selected.startswith("pwinter") and selected != normal
    replay(page, selected, normal)
    page.click("#diagrams-link")
    ready(page, "Bold", "1010")
    assert page.input_value("#mono-sample") == SAMPLE
    page.click("#fit-link")
    page.locator('#exam[data-ready="true"]').wait_for()
    check_width(page)


def main():
    with sync_playwright() as playwright:
        chromium = Path("/usr/bin/chromium")
        browser = playwright.chromium.launch(executable_path=str(chromium) if chromium.exists() else None)
        for width, url in [(375, None), (1280, PAIRWISE_URL)]:
            errors = []
            page = browser.new_page(accept_downloads=True, service_workers="block")
            page.set_default_timeout(12000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def serve(route):
                target = route.request.url
                if url and target == url:
                    return route.fulfill(path=PAIRWISE / "index.html")
                if url and target.startswith(url) and re.fullmatch(
                    r"fonts/(inter|ss3|plexmono-(Regular|Bold))-[01]{4}-[0-9a-f]{12}\.ttf", target[len(url):]
                ):
                    return route.fulfill(path=PAIRWISE / target[len(url):], content_type="font/ttf")
                errors.append("Unexpected request to " + target)
                route.abort()

            page.route("**://**", serve)
            exercise(page, url, width)
            page.close()
            assert not errors, errors
            print(f"{width}px passed for mixing, replay, source comparison, profiles and font bytes")
        browser.close()


if __name__ == "__main__":
    main()
