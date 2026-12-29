"""Run after building Pairwise proof and site. Optional paths point to their HTML files."""
import argparse
import base64
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from browser_check import DEMO, PAIRWISE, PAIRWISE_URL, PRIVATE, download, settle
from calibration_browser import check_width
from mixer_browser import rebuild
from wayline_browser import CAPTURE


INITIAL = "1101000000"
ALIAS = "pwinter10"
TEMPLATE = r"fonts/inter-extended-[0-9a-f]{12}\.ttf"
CLASSIC = r"fonts/(inter|ss3)-[01]{4}-[0-9a-f]{12}\.ttf"


def compare(page, step, prior, catalog):
    """Read the actual fonts and lines without consulting the session's side assignments."""
    page.locator(f'#exam[data-ready="true"][data-step="{step}"]').wait_for()
    check_width(page)
    pair = page.locator("#exam .exam-chart").evaluate_all("""charts => charts.map(chart => {
        const lines = [...chart.querySelectorAll('.exam-line')];
        const names = lines.map(e => getComputedStyle(e).fontFamily.split(',')[0].replaceAll('"',''));
        const loaded = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family);
        return {text: lines.map(e => e.textContent), faces: [...new Set(names)],
                ready: names.every(name => loaded.includes(name))};
    })""")
    assert len(pair) == 2 and pair[0]["text"] == pair[1]["text"], pair
    options = {}
    for key, chart in zip("ab", pair):
        assert chart["ready"] and len(chart["faces"]) == 1, chart
        match = re.fullmatch(ALIAS + r"([01]{10})", chart["faces"][0])
        assert match, chart
        options[key] = match[1]
    assert prior in options.values(), (prior, options)
    changes = [i for i, (a, b) in enumerate(zip(options["a"], options["b"])) if a != b]
    assert len(changes) == 1, options
    trial = catalog["fitting"]["rounds"][step - 1]
    assert list(catalog["features"])[changes[0]] == trial["key"], (step, options)
    assert [" ".join(t.split()) for t in pair[0]["text"]] == trial["lines"]
    return options


def exported(page, bits, keys, *, result=False):
    sample = "#result-sample" if result else "#sample"
    alias = page.locator(sample).evaluate("e => getComputedStyle(e).fontFamily.split(',')[0]")
    assert alias == ALIAS + bits, alias
    saved = download(page, "#result-profile" if result else "#save-profile")
    choices = {key: bit == "1" for key, bit in zip(keys, bits)}
    profile = json.loads(saved)
    assert profile == {"version": 3, "base": "inter", "choices": choices}, profile
    assert list(profile["choices"]) == keys and all(type(v) is bool for v in profile["choices"].values())
    assert PRIVATE.encode() not in saved
    raw = download(page, "#result-font" if result else "#save-ttf")
    assert raw == base64.b64decode(page.evaluate("name => previewFonts[name]", alias))
    assert PRIVATE.encode() not in raw and PRIVATE.encode("utf-16-be") not in raw
    with TTFont(io.BytesIO(raw), checkChecksums=2) as font:
        assert font["name"].getBestFamilyName() == "Beck Pairwise X" + bits
        assert "fvar" not in font and "glyf" in font
        assert "SIL OPEN FONT LICENSE" in font["name"].getDebugName(13)
    return saved, raw


def verify_template(page, url, requests, responses):
    source, digest = page.evaluate("() => [data.extended.source, data.extended.program.sha256]")
    if url:
        assert source == "fonts/inter-extended-" + digest[:12] + ".ttf"
        assert requests == [url + source], requests
        raw = next(r.body() for r in responses if r.url == url + source)
    else:
        assert not requests, requests
        raw = base64.b64decode(source)
    assert sha256(raw).hexdigest() == digest


def restore(page, saved):
    page.locator("#profile-file").set_input_files(
        {"name": "extended.json", "mimeType": "application/json", "buffer": saved}
    )


def exercise(page, url, width, *, proof=DEMO):
    """Use a hosted Pairwise URL with a trailing slash, or None for the self-contained proof."""
    page.set_viewport_size({"width": width, "height": 900})
    requests, responses = [], []
    page.on("request", lambda r: requests.append(r.url)
            if r.resource_type != "document" and r.url.startswith(("http:", "https:")) else None)
    page.on("response", lambda r: responses.append(r))
    if url:
        page.add_init_script(CAPTURE)
        page.goto(url + "#extended")
    else:
        page.evaluate(CAPTURE)
        page.set_content(proof.read_text(encoding="utf8"))
        page.select_option("#fitting-base", "inter10")

    assert page.input_value("#fitting-base") == "inter10"
    catalog = page.evaluate("data.extended.catalog")
    keys = list(catalog["features"])
    assert len(set(keys)) == 10
    bits = INITIAL
    for step in range(1, 11):
        options = compare(page, step, bits, catalog)
        if step == 6:
            page.set_viewport_size({"width": 320, "height": 820})
            assert compare(page, step, bits, catalog) == options
            page.set_viewport_size({"width": width, "height": 900})
        side = next(side for side, value in options.items() if value != bits)
        if not url and step == 3:
            side = "same"
        bits = options.get(side, bits)
        page.locator("#vote-" + side).press("Space")
    page.locator("#result").wait_for()
    check_width(page)
    assert page.locator("#result-answers li").count() == 10
    saved, raw = exported(page, bits, keys, result=True)
    rebuild(saved, raw)

    page.click("#result-edit")
    settle(page)
    assert page.input_value("#base") == "inter10"
    groups = page.locator('#features [role="radiogroup"]')
    assert groups.count() == 10
    page.fill("#sample", PRIVATE + " Gate 43, 06:19, modern")
    assert exported(page, bits, keys) == (saved, raw)
    for extra in [320, 680, 781, 1024, width]:
        page.set_viewport_size({"width": extra, "height": 900})
        check_width(page)
        assert groups.evaluate_all("els => els.every(e => e.scrollWidth <= e.clientWidth + 1)"), extra

    groups.last.locator("input:not(:checked)").click()
    settle(page)
    changed = bits[:-1] + ("1" if bits[-1] == "0" else "0")
    edited = exported(page, changed, keys)
    assert edited[1] != raw
    invalid = json.loads(saved)
    invalid["choices"][keys[-1]] = 1
    restore(page, json.dumps(invalid).encode())
    page.wait_for_function("document.getElementById('alert').textContent.trim()")
    assert page.is_visible("#alert")
    assert exported(page, changed, keys) == edited
    restore(page, saved)
    page.wait_for_function("!document.getElementById('alert').textContent.trim()")
    settle(page)
    assert page.input_value("#sample").startswith(PRIVATE)
    assert exported(page, bits, keys) == (saved, raw)
    verify_template(page, url, requests, responses)

    # The classic designs fetch their own assets only after leaving the local compiler.
    for base in ("inter", "ss3"):
        page.select_option("#base", base)
        settle(page)
        assert page.locator('#features [role="radiogroup"]:visible').count() == 4
        assert not page.is_visible("#extra-strip")
        classic = json.loads(download(page, "#save-profile"))
        assert classic == {"version": 1, "base": base,
                           "choices": {k: b == "1" for k, b in zip(keys[:4], bits)}}
    page.select_option("#base", "inter10")
    settle(page)
    assert page.locator('#features [role="radiogroup"]:visible').count() == 10
    assert page.is_visible("#extra-strip")
    assert exported(page, bits, keys) == (saved, raw)
    if url:
        assert requests.count(url + page.evaluate("data.extended.source")) == 1


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=PAIRWISE / "index.html")
    cli.add_argument("--proof", type=Path, default=DEMO)
    args = cli.parse_args()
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
                    return route.fulfill(path=args.site)
                if url and target.startswith(url):
                    path = target[len(url):]
                    if re.fullmatch(TEMPLATE, path) or re.fullmatch(CLASSIC, path):
                        return route.fulfill(path=args.site.parent / path, content_type="font/ttf")
                errors.append("Unexpected request to " + target)
                route.abort()

            page.route("**://**", serve)
            exercise(page, url, width, proof=args.proof)
            page.close()
            assert not errors, errors
            print(f"{width}px passed for ten comparisons, local compilation, reload and CLI equivalence")
        browser.close()


if __name__ == "__main__":
    main()
