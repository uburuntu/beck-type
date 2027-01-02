"""Compare a quieter inner corner on Stave D in exports and a publication."""

import argparse
from base64 import b64encode
import json
from math import sqrt
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from check import DIGITS, compare, ink, opened, shape
from draw import HERE, run
from strokes import endpoints


STYLES = ("Regular", "Medium", "Semibold", "Bold")
WEIGHTS = (400, 475, 500, 550, 600, 625, 700)
WORDS = ("DOCK ROAD", "OLD DOME", "MODERN DESIGN", "ODD ORDER", "STUDIO 2027", "Q́ H́")
# The two endpoints of the inner 56-unit corner, in the source SVG.
CORNERS = {"Regular": ((412, 588), (356, 644)), "Bold": ((398, 536), (342, 592))}


def section(font, c):
    a, b = endpoints(font, c)
    return abs(a - b)


def locations(font):
    return {c: section(font, c) for c in "DO"}


def prepare(base, folder, adjustments):
    folder.mkdir()
    for style, delta in zip(("Regular", "Bold"), adjustments, strict=True):
        project = folder / style
        shutil.copytree(base / style, project)
        source = folder / f"{style}-original.svg"
        run("redraw", project, "D", source)
        (x, y), (a, b) = CORNERS[style]
        previous = f"L{x} {y}L{a} {b}"
        replacement = f"L{x} {y - delta}L{a - delta} {b}"
        text = source.read_text()
        assert text.count(previous) == 1
        revised = folder / f"{style}-corner.svg"
        revised.write_text(text.replace(previous, replacement))
        proposal = run("propose", project, "D", revised)
        patch = folder / f"{style}-corner.json"
        patch.write_text(json.dumps(proposal))
        report = run("apply", project, patch)
        assert report["targets"] == ["D"]
    run("weights", folder / "Regular", folder / "Bold", folder / "Cuts", "--samples", HERE / "poster.json", "--tnum")


def conventional(base, folder, python, adjustments):
    sources = folder / "Independent"
    shutil.copytree(base / "Cuts/Sources", sources)
    for label in ("reopened", "edited"):
        if label == "edited":
            for style, delta in zip(("Regular", "Bold"), adjustments, strict=True):
                path = sources / f"{style}.ufo/glyphs/u00044.glif"
                glyph = ET.parse(path)
                points = {tuple(int(p.get(key)) for key in ("x", "y")): p for p in glyph.findall("./outline/contour/point")}
                (x, y), (a, b) = CORNERS[style]
                points[x, 700 - y].set("y", str(700 - y + delta))
                points[a, 700 - b].set("x", str(a - delta))
                glyph.write(path, encoding="UTF-8", xml_declaration=True)
        rebuild_ufo(python, sources, folder / f"{label}.ttf")


def rebuild_ufo(python, sources, output):
    with output.with_suffix(".log").open("wb") as log:
        subprocess.run([python, "-m", "fontmake", "-m", sources / "Family.designspace", "-o", "variable",
                        "--output-path", output], stdout=log, stderr=log, check=True)


def verify(base, folder, *, letter="D", before=None, after=None):
    left = before or base / "Cuts/Variable.ttf"
    right = after or folder / "Cuts/Variable.ttf"
    with TTFont(left) as source, TTFont(right) as target:
        assert source.getBestCmap().keys() == target.getBestCmap().keys()
        chars = sorted(map(chr, source.getBestCmap()))
    pairs = json.loads((base / "Regular/outline.json").read_text())["kern"]
    seen_change = set()
    for weight in WEIGHTS:
        old, new = (opened(font, weight) for font in (left, right))
        for c in chars:
            before_id, after_id = (font.get_nominal_glyph(ord(c)) for font in (old, new))
            assert old.get_glyph_h_advance(before_id) == new.get_glyph_h_advance(after_id)
            a, b = ink(old, before_id), ink(new, after_id)
            if c == letter:
                if a != b:
                    seen_change.add(weight)
                assert old.get_glyph_extents(before_id) == new.get_glyph_extents(after_id)
            else:
                compare(a, b)
        for text in (*WORDS, *pairs, DIGITS):
            for features in ({}, {"tnum": 1}) if text == DIGITS else ({},):
                assert [g[1:] for g in shape(old, text, **features)] == [g[1:] for g in shape(new, text, **features)]
    assert seen_change, letter
    if after is None:
        named = zip((400, 500, 600, 700), STYLES, strict=True)
        for weight, style in named:
            variable = opened(right, weight)
            cut = opened(folder / "Cuts" / (style + ".ttf"), weight)
            for text in (*WORDS, *pairs, DIGITS):
                for features in ({}, {"tnum": 1}) if text == DIGITS else ({},):
                    layout = zip(shape(variable, text, **features), shape(cut, text, **features), strict=True)
                    assert all(all(abs(a - b) <= 1 for a, b in zip(v[1:], s[1:])) for v, s in layout)
    return len(chars)


def proof(folder, versions, *, title="D and O", headline="D O", line="DOME ROAD", small="ODD ORDER"):
    faces, rows = [], []
    for i, style in enumerate(STYLES):
        cells = []
        for j, (label, cuts) in enumerate(versions):
            key = f"face{i}{j}"
            encoded = b64encode((cuts / f"{style}.ttf").read_bytes()).decode("ascii")
            faces.append(f'@font-face{{font-family:{key};src:url(data:font/ttf;base64,{encoded})}}')
            cells.append(f'<section><h3>{label}</h3><p class="large" style="font-family:{key}">{headline}</p>'
                         f'<p class="mid" style="font-family:{key}">{line}</p><p class="small" style="font-family:{key}">{small}</p></section>')
        rows.append(f'<h2>{style}</h2><div class="variants">{"".join(cells)}</div>')
    (folder / "Corner-study.html").write_text(f'<!doctype html><meta charset="utf-8"><title>Stave · {title}</title>' + """<style>
        body{background:#f2eee4;color:#1c221e;width:min(94vw,1180px);margin:32px auto;font:16px/1.25 Arial,sans-serif}
        h1,h2,h3,p{margin:0} h1{font-size:36px;margin-bottom:24px} h2{font-size:18px;margin:28px 0 8px}
        h3{font-size:14px;font-weight:normal;color:#46554a} section{padding:14px;background:#fffdf6}
        .variants{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px}
        section p{text-rendering:geometricPrecision;font-synthesis:none;line-height:1.24;white-space:nowrap}
        .large{font-size:150px} .mid{font-size:48px} .small{font-size:26px}</style>""" +
        f'<style>{"".join(faces)}</style><h1>Stave · {title}</h1>{"".join(rows)}')
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 1200, "height": 1050})
        page.goto((folder / "Corner-study.html").as_uri())
        page.evaluate("document.fonts.ready")
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
        runs = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "section p"})["nodeIds"]
        assert len(runs) == len(STYLES) * len(versions) * 3
        for index, node in enumerate(runs):
            style = STYLES[index // (len(versions) * 3)]
            faces = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert len(faces) == 1 and faces[0]["postScriptName"] == "Stave-" + style and faces[0]["isCustomFont"], faces
        page.screenshot(path=folder / "Corner-study.png", full_page=True)
        page.set_viewport_size({"width": 390, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()


def trial(base, folder, python):
    endpoints_delta = []
    original = base / "Cuts"
    for style in ("Regular", "Bold"):
        with TTFont(original / (style + ".ttf")) as font:
            thickness = locations(font)
        endpoints_delta.append(round((thickness["O"] - thickness["D"]) * sqrt(2)))
    assert endpoints_delta == [15, -13], endpoints_delta
    tryouts = [("A", original)]
    measurements = {"A": []}
    for label, deltas in (("B", [8, -6]), ("C", endpoints_delta)):
        target = folder / label
        prepare(base, target, deltas)
        assert verify(base, target) == 42
        tryouts.append((label, target / "Cuts"))
        measurements[label] = []
    conventional(base, folder, python, endpoints_delta)
    assert verify(base, folder, before=folder / "reopened.ttf", after=folder / "edited.ttf") == 42
    for weight in WEIGHTS:
        native = opened(folder / "C/Cuts/Variable.ttf", weight)
        other = opened(folder / "edited.ttf", weight)
        compare(ink(native, native.get_nominal_glyph(ord("D"))), ink(other, other.get_nominal_glyph(ord("D"))), 1)
    for label, cuts in tryouts:
        for style in STYLES:
            with TTFont(cuts / (style + ".ttf")) as font:
                measurements[label].append({c: round(d, 2) for c, d in locations(font).items()})
    (folder / "measurements.json").write_text(json.dumps(measurements, indent=2) + "\n")
    proof(folder, tryouts)
    for version in (base, folder / "C"):
        subprocess.run([sys.executable, HERE / "print_test.py", version], check=True)
    assert publication_layout(base / "Stave.pdf") == publication_layout(folder / "C/Stave.pdf")
    print(json.dumps(measurements))


def publication_layout(pdf):
    report = subprocess.check_output(["pdftotext", "-bbox-layout", pdf, "-"])
    words = ET.fromstring(report).findall(".//{*}word")
    assert words
    return [(word.text, word.attrib) for word in words]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="fresh Stave project produced by draw.py")
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    parser.add_argument("fontmake_python", type=Path, help="Python with the pinned fontmake dependencies")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    trial(args.base.resolve(), root, args.fontmake_python.absolute())
