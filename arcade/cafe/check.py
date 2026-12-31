"""Check the two source trees, fonts and actual editor download in a café kit."""

from base64 import b64encode
import json
from pathlib import Path
from shutil import which
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
from check_live import live


def load(filename):
    return json.loads(filename.read_bytes())


def pairs(font):
    letters = {glyph: chr(n) for n, glyph in font.getBestCmap().items()}
    result = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        assert lookup.LookupType == 2
        for table in lookup.SubTable:
            assert table.Format == 1
            for first, record in zip(table.Coverage.glyphs, table.PairSet, strict=True):
                for pair in record.PairValueRecord:
                    assert not pair.Value2
                    assert list(vars(pair.Value1)) == ["XAdvance"]
                    key = letters[first] + letters[pair.SecondGlyph]
                    assert key not in result
                    result[key] = pair.Value1.XAdvance
    return result


def verify(kit):
    sign, game = kit / "Sign", kit / "Toovo"
    old, new = [TTFont(p / "Toovo.ttf") for p in (sign, game)]
    f1, f2 = (p.getBestCmap() for p in (old, new))
    assert set(f2) - set(f1) == set(map(ord, "0123456789:"))
    assert all(f2.get(k) == v for k, v in f1.items())
    for glyph in old.getGlyphOrder():
        assert old["glyf"][glyph].compile(old["glyf"]) == new["glyf"][glyph].compile(new["glyf"])
        assert old["hmtx"][glyph] == new["hmtx"][glyph]
    for tag, fields in {
        "OS/2": [
            "sTypoAscender",
            "sTypoDescender",
            "sTypoLineGap",
            "usWinAscent",
            "usWinDescent",
            "sCapHeight",
        ],
        "head": ["unitsPerEm"],
        "hhea": ["ascent", "descent", "lineGap"],
    }.items():
        for k in fields:
            assert getattr(old[tag], k) == getattr(new[tag], k)
    source = load(sign / "outline.json")
    after = load(game / "outline.json")
    for k, v in source["drawings"].items():
        assert after["drawings"][k] == v
    assert {k: v for k, v in source.items() if k != "drawings"} == {
        k: v for k, v in after.items() if k != "drawings"
    }
    for path in [sign / "RIGHTS.txt", *(sign / "art").glob("*.svg")]:
        assert (game / path.relative_to(sign)).read_bytes() == path.read_bytes()
    assert pairs(new) == pairs(old) == source["kern"] == after["kern"]
    settings = load(game / "project.json")
    assert settings["tabular"] == "0123456789"
    assert all(k in settings["required"] for k in " TOVТОВ0123456789:")
    assert len({new["glyf"][f2[ord(c)]].compile(new["glyf"]) for c in "0123456789:O"}) == 12
    for c in "0123456789:O":
        glyph = f2[ord(c)]
        assert new["hmtx"][glyph][0] == {":": 300, "O": 776}.get(c, 650)
        if c in ("0", "O"):
            assert new["glyf"][glyph].numberOfContours == (4 if c == "0" else 3)
    for file in ["Register.html", "Moon-Cafe.html"]:
        body = (kit / file).read_bytes()
        assert body.count(b64encode((game / "Toovo.ttf").read_bytes())) == 1
        assert (sign / "RIGHTS.txt").read_bytes().strip() in body


def editor(kit):
    with sync_playwright() as api, TemporaryDirectory() as tmp:
        browser = api.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        page.set_content((kit / "Studio.html").read_text(encoding="utf-8"))
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        assert page.input_value("#sample") == "00:11"
        assert page.text_content("#before").strip() == "Base"
        for key in ("00", "0:", ":1", "11"):
            page.click(f'#pairs [data-key="{key}"]')
            assert page.is_disabled("#exact") and page.is_disabled("#pin")
            assert page.get_attribute("#reading", "data-check") == "clear"
            page.keyboard.press("ArrowRight")
            assert page.input_value("#exact") == "0"
        page.click("#next")
        assert page.input_value("#sample") == "T:00"
        page.click('#pairs [data-key="T:"]')
        page.fill("#exact", "-32")
        page.press("#exact", "Enter")
        assert page.text_content("#guardSummary") == "3 of 4 scores fixed"
        assert page.is_disabled("#download")
        page.click("#reset")
        page.click("#review")
        assert "U+003A" in page.text_content("#artReview")
        assert page.is_enabled("#download")
        with page.expect_download() as dl:
            page.click("#download")
        output = Path(tmp) / "saved.patch"
        dl.value.save_as(output)
        assert load(output) == load(kit / "digits.patch")
        trial = Path(tmp) / "preview"
        subprocess.run(["glyphry", "preview", kit / "Sign", output, "--fonts", trial], check=True)
        assert (trial / "Toovo.ttf").read_bytes() == (kit / "Toovo" / "Toovo.ttf").read_bytes()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    root = Path(sys.argv[1])
    verify(root)
    editor(root)
    measurements = live(root)
    print(
        "Sign, editor, register and both timer readouts verified.",
        {px: measurements[px]["widths"] for px in ["36", "64"]},
    )
