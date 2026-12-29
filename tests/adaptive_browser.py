"""Exercise real adaptive charts and font exports after building Pairwise proof and site."""
import argparse
import base64
import io
import json
from pathlib import Path
import re

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from browser_check import DEMO, PAIRWISE, PAIRWISE_URL, PRIVATE, download, settle
from calibration_browser import check_width
from extended_browser import restore
from mixer_browser import rebuild
from wayline_browser import CAPTURE


STUDIES = {"reading": ("#adaptive", "inter", "R", 12), "coding": ("#coding", "inconsolata", "C", 5)}


def compare(page, mode, step, bits, rounds, visit):
    """Infer the switch and side from the loaded faces, without inspecting session state."""
    page.locator(f'#exam[data-ready="true"][data-step="{step}"]').wait_for()
    check_width(page)
    charts = page.locator("#exam .exam-chart").evaluate_all("""charts => charts.map(el => {
        const rows = [...el.querySelectorAll('.exam-line')];
        const fonts = rows.map(row => getComputedStyle(row).fontFamily.split(',')[0].replaceAll('"',''));
        const loaded = [...document.fonts].filter(face => face.status === 'loaded').map(face => face.family);
        return {text: rows.map(row => row.textContent), faces: [...new Set(fonts)],
                sizes: rows.map(row => getComputedStyle(row).fontSize),
                fits: rows.every(row => row.scrollWidth <= row.clientWidth + 1),
                ready: fonts.every(name => loaded.includes(name))};
    })""")
    assert len(charts) == 2 and charts[0]["text"] == charts[1]["text"], charts
    assert charts[0]["sizes"] == charts[1]["sizes"], charts
    options = []
    for chart in charts:
        assert chart["ready"] and chart["fits"] and len(chart["faces"]) == 1, chart
        match = re.fullmatch(f"pw{mode}([01]{{{len(bits)}}})", chart["faces"][0])
        assert match, chart
        options.append(match[1])
    assert bits in options, (step, bits, options)
    changes = [i for i, (a, b) in enumerate(zip(*options)) if a != b]
    assert len(changes) == 1, (step, options)
    index = changes[0]
    lines = [" ".join(line.split()) for line in charts[0]["text"]]
    assert lines == rounds[index]["visits"][visit], (step, index, visit, lines)
    return index, "a" if options[0][index] == "1" else "b"


def vote(page, on_side, value):
    side = "same" if value is None else on_side if value else {"a": "b", "b": "a"}[on_side]
    page.locator("#vote-" + side).press("Space")


def fit(page, mode, rounds, decide):
    count = len(rounds)
    bits = "0" * count
    sides = []
    statuses = ["chosen"] * count
    # Abstain on the last feature. It must be the first to get a second look.
    for i in range(count):
        index, side = compare(page, mode, i + 1, bits, rounds, 0)
        assert index == i
        sides.append(side)
        if i == count - 1:
            vote(page, side, None)
        else:
            vote(page, side, True)
            bits = bits[:i] + "1" + bits[i + 1:]
    tied, side = compare(page, mode, count + 1, bits, rounds, 1)
    assert tied == count - 1 and side != sides[tied]
    vote(page, side, None)
    statuses[tied] = "kept"

    # Disagree on the first randomly selected check and confirm the second.
    split, side = compare(page, mode, count + 2, bits, rounds, 1)
    assert split != tied and side != sides[split]
    vote(page, side, False)
    bits = bits[:split] + "0" + bits[split + 1:]
    statuses[split] = "mixed"
    confirmed, side = compare(page, mode, count + 3, bits, rounds, 1)
    assert confirmed not in (split, tied) and side != sides[confirmed]
    vote(page, side, True)
    statuses[confirmed] = "confirmed"

    # Going back and repeating a vote must not redraw the random assignments.
    decider = compare(page, mode, count + 4, bits, rounds, 2)
    assert decider[0] == split
    page.click("#exam-back")
    assert compare(page, mode, count + 3, bits, rounds, 1) == (confirmed, side)
    vote(page, side, True)
    assert compare(page, mode, count + 4, bits, rounds, 2) == decider
    vote(page, decider[1], decide)
    if decide:
        bits = bits[:split] + "1" + bits[split + 1:]

    page.locator("#result").wait_for()
    check_width(page)
    actual = page.locator("#result-answers .evidence").evaluate_all("rows => rows.map(r => r.dataset.status)")
    assert actual == statuses, (actual, statuses)
    return bits


def exported(page, mode, keys, bits, *, result=False):
    _, base, series, _ = STUDIES[mode]
    sample = "#result-sample" if result else "#sample"
    alias = page.locator(sample).evaluate("""e => getComputedStyle(e).fontFamily.split(',')[0].replaceAll('"','')""")
    assert alias == "pw" + mode + bits, alias
    saved = download(page, "#result-profile" if result else "#save-profile")
    profile = json.loads(saved)
    choices = {key: bit == "1" for key, bit in zip(keys, bits, strict=True)}
    assert profile == {"version": 4, "base": base, "choices": choices}, profile
    assert all(type(value) is bool for value in profile["choices"].values())
    raw = download(page, "#result-font" if result else "#save-ttf")
    assert raw == base64.b64decode(page.evaluate("alias => previewFonts[alias]", alias))
    assert PRIVATE.encode() not in raw and PRIVATE.encode("utf-16-be") not in raw
    with TTFont(io.BytesIO(raw), checkChecksums=2) as font:
        assert font["name"].getBestFamilyName() == "Beck Pairwise " + series + bits
        assert "fvar" not in font and "glyf" in font
        assert "SIL OPEN FONT LICENSE" in font["name"].getDebugName(13)
    return saved, raw


def exercise(page, url, width, mode, *, proof=DEMO):
    """Use a hosted Pairwise URL with a trailing slash, or None for the self-contained proof."""
    fragment, _, _, count = STUDIES[mode]
    page.set_viewport_size({"width": width, "height": 900})
    if url:
        page.add_init_script(CAPTURE)
        page.goto(url + fragment)
    else:
        page.evaluate(CAPTURE)
        page.set_content(proof.read_text(encoding="utf8"))
        page.select_option("#fitting-base", mode)
    assert page.input_value("#fitting-base") == mode
    keys, rounds = page.evaluate("""mode => {
        const {keys, fitting} = data.studies[mode];
        return [keys, fitting.rounds];
    }""", mode)
    assert len(set(keys)) == len(keys) == count and keys == [r["key"] for r in rounds]
    bits = fit(page, mode, rounds, True if url else None)
    saved, raw = exported(page, mode, keys, bits, result=True)
    rebuild(saved, raw)

    page.click("#result-edit")
    settle(page)
    assert page.input_value("#base") == mode
    page.fill("#sample", PRIVATE + " Gate 43, 06:19, modern")
    radio = f'#study-controls input[name="study-{keys[-1]}"]'
    assert page.locator(radio + '[value="0"]').is_checked()
    page.locator(radio + '[value="1"]').click()
    settle(page)
    edited = exported(page, mode, keys, bits[:-1] + "1")
    assert edited[1] != raw
    invalid = json.loads(saved)
    invalid["choices"][keys[-1]] = 1
    restore(page, json.dumps(invalid).encode())
    page.wait_for_function("document.getElementById('alert').textContent.trim()")
    assert exported(page, mode, keys, bits[:-1] + "1") == edited
    restore(page, saved)
    page.wait_for_function("!document.getElementById('alert').textContent.trim()")
    settle(page)
    assert page.input_value("#sample").startswith(PRIVATE)
    assert page.locator(radio + '[value="0"]').is_checked()
    assert exported(page, mode, keys, bits) == (saved, raw)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=PAIRWISE / "index.html")
    cli.add_argument("--proof", type=Path, default=DEMO)
    args = cli.parse_args()
    with sync_playwright() as playwright:
        chromium = Path("/usr/bin/chromium")
        browser = playwright.chromium.launch(executable_path=str(chromium) if chromium.exists() else None)
        for width, url, mode in [(320, None, "reading"), (1280, PAIRWISE_URL, "reading"),
                                  (375, PAIRWISE_URL, "coding")]:
            errors = []
            page = browser.new_page(accept_downloads=True, service_workers="block")
            page.set_default_timeout(15000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def serve(route):
                target = route.request.url
                if url and target == url:
                    return route.fulfill(path=args.site)
                if url and target.startswith(url):
                    path = target[len(url):]
                    if re.fullmatch(r"fonts/[\w-]+-[0-9a-f]{12}\.ttf", path):
                        return route.fulfill(path=args.site.parent / path, content_type="font/ttf")
                errors.append("Unexpected request to " + target)
                route.abort()

            page.route("**://**", serve)
            exercise(page, url, width, mode, proof=args.proof)
            page.close()
            assert not errors, errors
            print(f"{width}px {mode} passed for adaptive checks, Back, reload and CLI equivalence")
        browser.close()


if __name__ == "__main__":
    main()
