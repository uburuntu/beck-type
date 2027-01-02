"""Independently shape exported cuts and revisit one conventionally edited detail."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from draw import draw, run
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

WORDS = [
    "AXIAL TOWERS",
    "QUILT WORKS",
    "ZINC PLAZA",
    "WAVE / STATION",
    "HIGH HALL",
    "DRAFT 17",
    "KITE WALK",
    "BRICK VAULT",
    "NORTH FOX",
    "JUNIPER EXIT",
    "Q́ H́",
]
DIGITS = "0123456789"


def opened(path, w):
    font = hb.Font(hb.Face(path.read_bytes()))
    font.set_variations({"wght": w})
    return font


def shape(font, text, **settings):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, settings)
    rows = [
        (i.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]
    assert all(g for g, *_ in rows)
    return rows


def ink(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def compare(a, b, tolerance=0):
    assert len(a) == len(b)
    for (kind, p), (other, q) in zip(a, b, strict=True):
        assert kind == other
        for left, right in zip(p, q, strict=True):
            assert all(
                abs(x - y) <= tolerance for x, y in zip(left, right, strict=True)
            ), (left, right)


def verify(root):
    out = root / "Cuts"
    report = json.loads((out / "report.json").read_bytes())
    pairs = json.loads((root / "Regular/outline.json").read_bytes())["kern"]
    with TTFont(out / "Variable.ttf") as face:
        chars = sorted(map(chr, face.getBestCmap()))
        assert len(chars) == report["mapping_count"] == 42
        assert [i.coordinates for i in face["fvar"].instances] == [
            {"wght": n} for n, _ in report["static"]
        ]
        assert len(face["STAT"].table.AxisValueArray.AxisValue) == 4
    for w in report["checked_weights"]:
        original = opened(out / "Variable.ttf", w)
        versions = []
        if (root / "reopened.ttf").exists():
            versions.extend(
                [
                    (name, opened(root / f"{name}.ttf", w))
                    for name in ("reopened", "edited")
                ]
            )
        if w in dict(report["static"]):
            static = out / (dict(report["static"])[w] + ".ttf")
            with TTFont(static) as cut:
                assert "fvar" not in cut and cut["OS/2"].usWeightClass == w
            versions.append(("static", opened(static, w)))
        for tag, font in [("original", original), *versions]:
            nominal = shape(font, DIGITS)
            figures = shape(font, DIGITS, tnum=True)
            assert (
                len({v[1] for v in nominal}) > 1 and len({v[1] for v in figures}) == 1
            )
            assert shape(font, "Q́") != shape(font, "Q́", mark=False)
            for word in [*WORDS, *pairs, DIGITS]:
                for tabular in [True, False] if word == DIGITS else [False]:
                    got = shape(font, word, tnum=tabular)
                    want = shape(original, word, tnum=tabular)
                    for g, ref in zip(got, want, strict=True):
                        assert all(
                            abs(x - y) <= int(tag == "static")
                            for x, y in zip(g[1:], ref[1:])
                        ), (w, tag, word, g, ref)
            for char in chars:
                g = font.get_nominal_glyph(ord(char))
                ref = original.get_nominal_glyph(ord(char))
                if tag == "edited" and char == "Q" and w > 400:
                    assert (
                        abs(
                            font.get_glyph_extents(g).height
                            - original.get_glyph_extents(ref).height
                            + 28 * (w - 400) / 300
                        )
                        <= 1
                    )
                else:
                    compare(ink(font, g), ink(original, ref), int(tag == "static"))
                assert abs(
                    font.get_glyph_h_advance(g) - original.get_glyph_h_advance(ref)
                ) <= int(tag == "static")
            for g, ref in zip(figures, shape(original, DIGITS, tnum=True), strict=True):
                compare(ink(font, g[0]), ink(original, ref[0]), int(tag == "static"))
        print(w, [tag for tag, _ in versions], "passed")


def correspondence(root, chrome):
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "commands.html"
        report = run("masters", root / "Regular", root / "Bold", "--proof", dest)
        assert report["checked"] == 41 and report["matches"]
        page = chrome.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.goto(dest.as_uri())
        for width in (320, 1024):
            page.set_viewport_size({"width": width, "height": 850})
            changed = page.evaluate("""() => {
              const letters = document.getElementById('letter');
              const slider = document.getElementById('percent');
              const between = document.querySelector('figure:nth-child(2) svg');
              const paths = new Set();
              for (const option of letters.options) {
                letters.value=option.value;
                letters.dispatchEvent(new Event('change'));
                if(slider.disabled || document.documentElement.scrollWidth>innerWidth) throw Error('layout');
                for (const value of [0,25,50,75,100]) {
                  slider.value=value;
                  slider.dispatchEvent(new Event('input'));
                  const d=between.querySelector('path:last-of-type').getAttribute('d');
                  if(!d || d.includes('NaN'))throw Error('missing outline');
                  paths.add(d);
                }
              }
              return paths.size;
            }""")
            assert changed > 41
            page.select_option("#unit", "wght")
            page.fill("#location", "622")
            page.press("#location", "Enter")
            page.select_option("#letter", index=0)
            assert page.input_value("#location") == "622"
            assert not page.locator("#closeup").is_visible()
        page.locator('figure:first-child .node[data-step="1"]').first.dispatch_event(
            "click"
        )
        assert page.locator("#command").input_value() == "1"
        assert not errors, errors
        page.close()


def contact(root, chrome):
    """A moving dot crosses the diamond between two standard positions."""
    with TemporaryDirectory() as folder:
        dest = Path(folder) / "contact.html"
        sheets = []
        for y in (30, 510):
            file = dest.with_name(f"{y}.svg")
            file.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg">
              <g data-chars="i" data-width="600">
                <rect x="255" y="300" width="90" height="400"/>
                <path d="M125 66L148 90L125 116L102 90Z"/>
                <circle cx="130" cy="{y}" r="21"/>
              </g></svg>""")
            sheets.append(file)
        proc = subprocess.run(
            [
                "glyphry",
                "masters",
                root / "Regular",
                "--sheets",
                *sheets,
                "--proof",
                dest,
            ],
            capture_output=True,
            check=False,
        )
        assert proc.returncode == 1, proc.stderr
        (issue,) = json.loads(proc.stdout)["issues"]
        assert issue["percent"] == 12.5
        for width in (320, 1120):
            page = chrome.new_page(
                offline=True, viewport={"width": width, "height": 900}
            )
            page.goto(dest.as_uri())
            detail = page.locator("#detail")
            assert detail.is_visible() and detail.locator("path").count() == 3
            marker = detail.locator("circle")
            assert [float(marker.get_attribute(k)) for k in ("cx", "cy")] == issue[
                "svg"
            ]
            initial = detail.inner_html()
            jump = page.locator("#location")
            for unit, value in [("wght", "437.5"), ("opsz", "19.5")]:
                page.select_option("#unit", unit)
                assert jump.input_value() == value
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.locator("#percent").press("End")
                assert detail.inner_html() != initial
                jump.fill(value)
                jump.press("Enter")
                assert detail.inner_html() == initial
            page.select_option("#unit", "wght")
            jump.fill("609")
            jump.press("Tab")
            assert abs(float(page.input_value("#percent")) - 209 / 3) < 1e-8
            jump.fill("701")
            jump.press("Enter")
            assert not jump.evaluate("input => input.validity.valid")
            jump.press("Escape")
            assert jump.input_value() == "609"
            page.locator("#return").click()
            assert jump.input_value() == "437.5" and detail.inner_html() == initial
            page.close()


def browser(root):
    out = root / "Cuts"
    with sync_playwright() as playwright:
        chrome = playwright.chromium.launch()
        correspondence(root, chrome)
        contact(root, chrome)
        page = chrome.new_page(viewport={"width": 1310, "height": 956})
        page.goto((out / "weights.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.screenshot(path=root / "slider.png", full_page=True)
        page.check("#digits")
        assert (
            page.locator("#focus div").first.evaluate(
                "e=>getComputedStyle(e).fontVariantNumeric"
            )
            == "tabular-nums"
        )
        page.uncheck("#digits")
        page.uncheck("#static")
        page.evaluate("document.fonts.ready")
        assert (
            page.locator("#stack section div").first.evaluate(
                "e=>getComputedStyle(e).fontFamily"
            )
            == "Study"
        )
        page.check("#static")
        page.evaluate("document.fonts.ready")
        assert (
            page.locator("#stack section div").first.evaluate(
                "e=>getComputedStyle(e).fontFamily"
            )
            == "Static"
        )
        pixels = set()
        for w in (400, 475, 500, 550, 600, 625, 700):
            page.locator("#weight").fill(str(w))
            assert page.locator("#value").inner_text() == str(w)
            pixels.add(page.locator("#focus").screenshot())
        assert len(pixels) == 7
        page.evaluate(
            """words=>{
          const grid=document.createElement('main')
          for(const w of [400,475,500,550,600,625,700]){
            for(const text of words){
              for(const face of w%100===0?['Study','Static']:['Study']){
                const span=document.createElement('span')
                span.style.cssText='display:inline-block;white-space:pre;font:'+w+' 80px '+face+';font-synthesis:none;text-rendering:geometricPrecision'
                span.dataset.face=face;span.dataset.weight=w;span.textContent=text
                grid.append(span)
              }
            }
          }
          document.body.replaceChildren(grid)
          return document.fonts.ready
        }""",
            WORDS,
        )
        records = page.locator("span").evaluate_all(
            """els=>els.map(e=>[e.dataset.face,+e.dataset.weight,e.textContent,e.getBoundingClientRect().width])"""
        )
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        doc = session.send("DOM.getDocument")["root"]["nodeId"]
        nodes = session.send(
            "DOM.querySelectorAll", {"nodeId": doc, "selector": "span"}
        )["nodeIds"]
        cuts = dict(json.loads((out / "report.json").read_bytes())["static"])
        for node, (face, w, text, width) in zip(nodes, records, strict=True):
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})[
                "fonts"
            ]
            assert (
                len(fonts) == 1
                and fonts[0]["isCustomFont"]
                and "Stave" in fonts[0]["familyName"]
            ), fonts
            name = "Variable" if face == "Study" else cuts[w]
            hb_font = opened(out / f"{name}.ttf", w)
            expected = sum(g[1] for g in shape(hb_font, text)) * 0.08
            assert abs(width - expected) < 0.5, (face, w, text, width, expected)
        print(len(nodes), "custom-font lines checked")
        chrome.close()


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if not root.exists():
        draw(root)
    verify(root)
    browser(root)
    # The SDK must also vary pair adjustments and attachment origins.
    path = root / "Cuts/Variable.ttf"
    for weight in [400, 475, 500, 550, 600, 625, 700]:
        text = "AT AV H́ Q́ 120"
        rows = run(
            "inspect", path, text, "--axis", f"wght={weight}", "--feature", "tnum=1"
        )["glyphs"]
        expected = shape(opened(path, weight), text, tnum=True)
        for row, values in zip(rows, expected, strict=True):
            assert row["id"] == values[0]
            assert all(
                abs(row[field] - n) <= 1
                for field, n in zip(
                    ["advance", "x_offset", "y_offset"], values[1:], strict=True
                )
            )
