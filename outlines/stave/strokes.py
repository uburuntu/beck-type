"""Measure four Stave cuts independently and save a repeatable selection."""

import json
import subprocess
import sys
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

STYLES = ("Regular", "Medium", "Semibold", "Bold")
# Departure and opposing segment in the exported contours, counted from one.
SECTIONS = {"S": (12, 24), "D": (9, 4), "O": (12, 5), "H": (2, 12)}


def endpoints(font, letter):
    pen = RecordingPen()
    font.getGlyphSet()[font.getBestCmap()[ord(letter)]].draw(pen)
    lines = []
    for op, args in pen.value:
        if op == "moveTo":
            start = last = complex(*args[0])
        else:
            point = start if op == "closePath" else complex(*args[-1])
            if last != point:
                lines.append(None if op == "qCurveTo" else (last, point))
            last = point
    i, j = SECTIONS[letter]
    a, b = lines[i - 1]
    c, d = lines[j - 1]
    # The desired line has constant projection onto the departure edge.
    origin = (a + b) / 2
    axis = (b - a).conjugate()
    u = ((origin - c) * axis).real / ((d - c) * axis).real
    assert 0 < u < 1
    return origin, c + u * (d - c)


def click(page, row, point):
    cell = page.locator(".cell").nth(row * len(STYLES))
    cell.scroll_into_view_if_needed()
    pos = cell.locator("svg g").first.evaluate(
        """(group,[x,y])=>{
      const p=new DOMPoint(x,y).matrixTransform(group.getScreenCTM());
      return [p.x,p.y]
    }""",
        [point.real, point.imag],
    )
    page.mouse.click(*pos)


def study(cuts, output):
    paths = [cuts / (style + ".ttf") for style in STYLES]
    proof = output / "Sections.html"
    result = subprocess.run(
        [
            "glyphry",
            "strokes",
            *paths,
            "--letters",
            "".join(SECTIONS),
            "--proof",
            proof,
        ],
        capture_output=True,
        check=True,
    )
    key = json.loads(result.stdout)
    samples = []
    for path, source in zip(paths, key["fonts"], strict=True):
        with TTFont(path) as font:
            measures = []
            for letter, glyph in zip(SECTIONS, source["glyphs"], strict=True):
                start, stop = endpoints(font, letter)
                a, b = SECTIONS[letter]
                [section] = [
                    s
                    for s in glyph["sections"]
                    if s["segment"] == a and s["opposite"] == b and s["t"] == 0.5
                ]
                assert abs(complex(*section["from"]) - start) < 1e-6
                assert abs(complex(*section["to"]) - stop) < 1e-6
                assert abs(abs(start - stop) - section["units"]) < 1e-6
                measures.append((start, abs(start - stop)))
            samples.append(measures)
    assert samples[0][1][1] < samples[0][2][1] and samples[-1][1][1] > samples[-1][2][1]
    values = [f"{item[row][1]:.1f}" for row in range(len(SECTIONS)) for item in samples]
    pinned = output / "Strokes.html"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 1280, "height": 1050})
        errors = []
        page.on("pageerror", lambda e: errors.append(e))
        page.goto(proof.resolve().as_uri())
        # Midpoint hits the crossbar in the other cuts. Don't transfer it.
        click(page, 3, complex(48, 350))
        assert page.locator(".cell small").count() == 3
        for j, (point, _) in enumerate(samples[0]):
            click(page, j, point)
        assert page.locator(".value").all_inner_texts() == values
        page.select_option("#reference", "3")
        assert page.locator(".ratio").first.inner_text() == "1.71×"
        with page.expect_download() as pending:
            page.click("#save")
        pending.value.save_as(pinned)
        page.goto(pinned.resolve().as_uri())
        assert page.locator(".value").all_inner_texts() == values
        assert page.input_value("#reference") == "3"
        page.screenshot(path=output / "Strokes.png", full_page=True)
        page.set_viewport_size({"width": 360, "height": 780})
        assert page.evaluate("document.documentElement.scrollWidth") == 360
        page.uncheck("#marks")
        assert page.locator(".cell line").count() == 0
        page.check("#marks")
        assert page.locator(".cell line").count() == 32
        assert not errors, errors
        browser.close()
    print("Reopened 16 measured sections, matching the exported cuts in FontTools.")


if __name__ == "__main__":
    base = Path(sys.argv[1])
    study(base / "Cuts", base)
