#!/usr/bin/env python3
"""Offline smoke test for one or more rendered sheet proofs.

    python3 outlines/check_sheet.py [--screenshots DIR] proof.html [other.html ...]

Requires Python Playwright and a system or Playwright Chromium. No fixture fonts
or server are needed. Screenshots are optional and may contain private designs.
"""

import argparse
from collections import Counter
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright


def point(char):
    return f"U+{ord(char):04X}"


def check(browser, path, screenshots):
    page = browser.new_page(offline=True, has_touch=True)
    page.set_default_timeout(30000)
    errors = []
    page.on("request", lambda req: errors.append(req.url))
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.set_content(path.read_text(encoding="utf-8"))
    page.wait_for_selector("#proof:visible, #error:visible")
    assert not errors, errors
    assert page.is_visible("#proof"), page.inner_text("#error")
    data = page.eval_on_selector("#data", "node => JSON.parse(node.textContent)")
    groups = data["groups"]
    versions = bool(data["original"])
    assert page.text_content("#family") == data["family"]
    assert page.text_content("#notice") == data["notice"]
    assert page.locator(".tile").count() == len(groups)
    assert page.is_visible("#versions") == versions
    faces = page.evaluate("Array.from(document.fonts, f => [f.family, f.status])")
    assert ["Candidate", "loaded"] in faces
    assert (["Original", "loaded"] in faces) == versions
    assert not page.locator("img, iframe, script[src], link").count()

    if versions:
        changed = page.evaluate("""() => {
          const data = JSON.parse(document.getElementById('data').textContent);
          const canvas = document.createElement("canvas");
          canvas.width = canvas.height = 640;
          const ctx = canvas.getContext("2d");
          function raster(face, ch) {
            ctx.clearRect(0,0,640,640);
            ctx.font = "512px " + face;
            ctx.fillText(ch,48,505);
            return ctx.getImageData(0,0,640,640).data;
          }
          return data.groups.flatMap(g => [...g.group].map(c => {
            if (g.extra?.includes(c)) return [c, "added", null];
            const a = raster("Original", c);
            const b = raster("Candidate", c);
            let delta = 0;
            for (let i = 3; i < a.length; i += 4) delta += Math.abs(a[i] - b[i]);
            return [c, g.change, delta];
          }));
        }""")
        for ch, status, delta in changed:
            if status in {"added", "detached"}:
                continue
            assert (delta > 0) == (status == "redrawn"), (path.stem, ch, status, delta)
        print(
            path.stem,
            "raster redrawn:",
            "".join(c for c, s, d in changed if d and s == "redrawn"),
            "independent exact:",
            "".join(c for c, s, d in changed if s == "independent"),
        )

    def shot(suffix):
        if screenshots:
            page.screenshot(path=screenshots / f"{path.stem}-{suffix}.png", full_page=True)

    def layout(width):
        page.set_viewport_size({"width": width, "height": 850})
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("""() => Array.from(document.querySelectorAll(
            'button, input, select, .frame, #sample'
        )).filter(e => e.offsetWidth).every(e => {
            const b = e.getBoundingClientRect();
            return b.left >= -1 && b.right <= innerWidth + 1;
        })"""), width

    def detail(index):
        entry = groups[index]
        char = entry["group"][0]
        assert page.inner_text("#code") == point(char)
        assert page.locator("#append button").count() == len(entry["group"])
        assert page.locator('#stage text[font-family="Candidate"]').text_content() == char
        if versions:
            original = page.locator('#stage text[font-family="Original"]')
            if entry["change"] == "added":
                assert not original.count()
                assert page.locator("#stage .absent").is_visible()
                assert not page.is_visible("#overlay")
            else:
                assert original.text_content() == char

    for width in [1440, 1024, 820, 390, 320]:
        layout(width)
        if width in (1440, 320):
            shot(width)
    if groups:
        page.tap("#gallery")
        assert not page.is_visible("#inspector")
        assert page.locator(".tile").count() == min(12, len(groups))
        assert page.locator(".tile b").first.evaluate("n => getComputedStyle(n).fontSize") == "250px"
        layout(320)
        layout(1440)
        if len(groups) > 12:
            page.tap("#nextPage")
            assert page.inner_text("#galleryCount") == f"13–{min(24, len(groups))} of {len(groups)}"
            page.locator(".tile").first.tap()
            detail(12)
        else:
            page.locator(".tile").first.tap()
            detail(0)
        layout(320)
        # Touch, arrow keys and Home/End all track the same selected drawing.
        page.locator(".tile").first.tap()
        detail(0)
        if len(groups) > 1:
            page.tap("#next")
            detail(1)
            page.tap("#prev")
            detail(0)
        first = page.locator(".tile").first
        first.focus()
        for key, index in [("End", -1), ("Home", 0), ("ArrowLeft", -1), ("ArrowRight", 0)]:
            page.keyboard.press(key)
            detail(index)
        title = page.input_value("#title")
        page.locator("#append button").last.tap()
        assert page.input_value("#title") == title + groups[0]["group"][-1]
        page.fill("#title", title)
        initial = page.locator("#stage svg").first.bounding_box()["height"]
        page.tap("#enlarge")
        assert page.locator("#stage svg").first.bounding_box()["height"] > initial
        layout(320)
        page.keyboard.press("Escape")
        assert page.get_attribute("#enlarge", "aria-expanded") == "false"
        redraws = page.locator(".tile").filter(has=page.locator(".redrawn"))
        if redraws.count():
            redraws.first.tap()
        if page.is_visible("#overlay"):
            page.tap("#overlay")
            assert page.locator(".frame").count() == 1
            assert page.locator(".frame text").count() == 2
            shot("overlay")
            page.tap("#overlay")
        for status, expected in Counter(g["change"] for g in groups).items():
            button = page.locator(f'#statuses [value="{status}"]')
            assert button.locator("code").text_content() == str(expected)
            button.tap()
            assert page.locator(".tile").count() == expected
            if status in {"independent", "added", "detached"}:
                page.locator(".tile").first.tap()
                index = next(i for i, g in enumerate(groups) if g["change"] == status)
                detail(index)
                if status == "independent":
                    assert "kept" in page.inner_text("#state").lower()
                    letter = groups[index]["group"][0]
                    title = next((s for s in data["samples"] if letter in s), letter)
                    page.fill("#title", title)
                    layout(1280)
                    shot("hand")
                    layout(320)
            page.tap('#statuses [value="all"]')
        part = next((p for g in groups for p in g["parts"]), None)
        if part:
            page.select_option("#part", part)
            assert page.locator(".tile").count() == sum(part in g["parts"] for g in groups)
            page.select_option("#part", "")
            assert page.locator(".tile").count() == len(groups)

    if data["samples"]:
        page.select_option("#samples", "0")
        assert page.input_value("#title") == data["samples"][0]
    page.select_option("#size", "48")
    coverage = data["coverage"]
    known = set(coverage + (data.get("previousCoverage") or ""))
    missing = next(c for c in map(chr, range(0x1F6F9, 0x110000)) if c not in known)
    present = next((c for c in coverage if c.strip()), "")
    page.fill("#title", present + missing)
    assert page.eval_on_selector("#sample", "n => getComputedStyle(n).fontSize") == "48px"
    assert page.text_content("#sample") == present
    assert page.locator("#sample .missing").count() == 1
    assert point(missing) in page.text_content("#warning")
    if versions:
        # A new character must never be painted by the system fallback face.
        added = next((c for c in coverage if c not in data["previousCoverage"]), missing)
        page.fill("#title", added)
        page.tap("#before")
        assert page.eval_on_selector("#sample", "n => n.style.fontFamily") == "Original"
        assert page.text_content("#sample") == ""
        assert point(added) in page.text_content("#warning")
        page.tap("#after")
        assert page.eval_on_selector("#sample", "n => n.style.fontFamily") == "Candidate"
        if added != missing:
            assert page.text_content("#sample") == added
            assert not page.is_visible("#warning")
    page.fill("#title", present * 40 + "<i>test</i>")
    page.select_option("#size", "256")
    layout(320)
    assert not page.locator("#sample i").count()
    assert not errors, errors
    page.close()
    print(f"{path}: passed ({len(groups)} drawings)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proofs", type=Path, nargs="+")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)
    chromium = shutil.which("chromium")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium)
        for path in args.proofs:
            check(browser, path, args.screenshots)
        browser.close()


if __name__ == "__main__":
    main()
