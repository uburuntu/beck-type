"""Check Knotbit's line boxes against real Chromium text, entirely offline."""

import argparse
import base64
import io
import shutil
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

SAMPLE = "ЁЙДЩ_"
DEVICES = [("desktop", 960, 1, [92, 32, 16]), ("phone", 390, 2, [44, 24, 16])]


def old_metrics(font):
    # Only change the metrics in a throwaway control. Keep every outline.
    hhea, os2 = font["hhea"], font["OS/2"]
    hhea.ascent = os2.sTypoAscender = os2.usWinAscent = 940
    hhea.descent = os2.sTypoDescender = -60
    os2.usWinDescent = 60
    hhea.lineGap = os2.sTypoLineGap = 0
    control = io.BytesIO()
    font.save(control)
    return control.getvalue()


def check(browser, data, layout, width, scale, sizes, *, control=False):
    phone = layout == "phone"
    page = browser.new_page(
        viewport={"width": width, "height": 210},
        device_scale_factor=scale,
        is_mobile=phone,
        has_touch=phone,
        offline=True,
    )
    encoded = base64.b64encode(data).decode("ascii")
    mime = "woff2" if data.startswith(b"wOF2") else "ttf"
    page.set_content(f"""<!doctype html>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
        @font-face {{font-family:probe;src:url(data:font/{mime};base64,{encoded})}}
        body {{margin:32px; -webkit-text-size-adjust:100%}}
        div {{white-space:nowrap; font-family:probe}}
        </style><div>{SAMPLE}</div>""")
    page.evaluate("document.fonts.ready")
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    node = session.send("DOM.querySelector", {"nodeId": root, "selector": "div"})
    row = page.locator("div")
    heights = ["normal"] if control else ["normal", "1.2"]
    for line in heights:
        for px in sizes:
            case = (layout, px, line, "old metrics" if control else "current")
            row.evaluate(
                """(el, font) => {
                    el.style.font = font
                    el.style.overflow = "visible"
                }""",
                f"{px}px/{line} probe",
            )
            assert row.evaluate("el => el.scrollWidth <= el.clientWidth"), case
            used = session.send("CSS.getPlatformFontsForNode", node)["fonts"]
            actual = [(f["postScriptName"], f["isCustomFont"], f["glyphCount"]) for f in used]
            assert actual == [("Knotbit-Regular", True, len(SAMPLE))], (case, actual)
            # Capture the surrounding margin too. A screenshot of just the
            # element would crop overhanging ink even in the visible case.
            bounds = row.bounding_box()
            visible = page.screenshot()
            row.evaluate('el => el.style.overflow = "hidden"')
            assert row.bounding_box() == bounds, case
            clipped = page.screenshot() != visible
            assert clipped == control, (case, "clipping" if clipped else "control missed")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    args = parser.parse_args()
    data = args.font.read_bytes()
    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    cmap = font.getBestCmap()
    for char in SAMPLE:
        assert font["glyf"][cmap[ord(char)]].numberOfContours, char
    old = old_metrics(font)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        for device in DEVICES:
            check(browser, data, *device)
            check(browser, old, *device, control=True)
            print(
                f"Chromium {browser.version} {device[0]} {device[3]} px passed "
                "normal and 1.2. Old metrics clipped at all three sizes."
            )
        browser.close()
