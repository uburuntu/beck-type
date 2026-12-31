"""Exercise the self-contained pages in offline Chromium and capture proofs."""

import argparse
import shutil
import base64
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from build import SOURCE, ICONS, TEXT

# SVG paint is black on white. Use the same white background for TrueType
# rasterization, since white paint is knocked out of the finished font.
RASTER = """
async pages => {
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    const results = [];
    function reset(w,h) {
        canvas.width = w;
        canvas.height = h;
        ctx.fillStyle = "white";
        ctx.fillRect(0,0,w,h);
        ctx.fillStyle = "black";
    }
    function pixels() {
        return ctx.getImageData(0,0,canvas.width,canvas.height).data;
    }
    function font(family, char, size) {
        reset(size, size);
        ctx.font = size + 'px ' + family;
        ctx.fillText(char, 0, size * .75);
        return pixels();
    }
    function compare(a,b) {
        let sum = 0, ink = 0;
        for (let n = 0; n < a.length; n += 4) {
            ink += 255-a[n];
            sum += Math.abs(a[n]-b[n]);
        }
        if(!ink) throw Error('Empty raster');
        return sum/ink;
    }
    for (const [char,uri] of Object.entries(pages)) {
        const img = new Image();
        img.src = uri;
        await img.decode();
        reset(500,500);
        ctx.drawImage(img,0,0,420,400);
        const original = pixels();
        const revised = font('Cache',char,500);
        const metrics = {code:'U+'+char.codePointAt(0).toString(16).toUpperCase(),
                         inkError:compare(original,revised),advance:ctx.measureText(char).width};
        for (const size of [16,24,64,96]) {
            const before = font('Early',char,size);
            const after = font('Cache',char,size);
            metrics[size] = compare(before,after);
        }
        results.push(metrics);
    }
    return results;
}
"""


def verify(out):
    pages = {}
    for name, char in zip(ICONS, TEXT):
        source = SOURCE / ("redraw" if name == "lantern" else "sketches") / (name + ".svg")
        pages[char] = "data:image/svg+xml;base64," + base64.b64encode(source.read_bytes()).decode()
    errors, requests = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(
            viewport={"width": 1160, "height": 772},
            offline=True,
            reduced_motion="reduce",
            has_touch=True,
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request", lambda req: requests.append(req.url) if req.url.startswith("http") else None
        )
        page.set_default_timeout(60000)

        def load(name):
            page.set_content((out / name).read_text())
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.fonts.check('16px Cache')")

        def screen(name, w, h):
            page.set_viewport_size({"width": w, "height": h})
            page.screenshot(path=out / (name + ".png"), full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if page.locator("#pack").count():
                bad = page.evaluate("""[...document.querySelectorAll('.slot,#pack')].filter(el=>{
                    const r=el.getBoundingClientRect();
                    const t=el.querySelector('.label, #pack span').getBoundingClientRect();
                    return r.x<0 || r.right>innerWidth || r.bottom>innerHeight ||
                           t.x<r.x || t.right>r.right || t.bottom>r.bottom;
                }).map(el=>el.textContent)""")
                assert not bad, (name, bad)
            print(name, flush=True)

        load("Mallow-Cache.html")
        screen("specimen", 1160, 780)
        checks = page.evaluate(RASTER, pages)
        (out / "raster.json").write_text(json.dumps(checks, indent=2))
        print("ink errors", [round(c["inkError"], 4) for c in checks], flush=True)
        load("Seed-Library.html")
        assert page.locator(".slot .glyph").all_text_contents() == list(TEXT)
        # Inspect the actual rendered inventory. A missing face can still
        # measure correctly if a local font happens to contain the same code.
        cdp = page.context.new_cdp_session(page)
        cdp.send("DOM.enable")
        cdp.send("CSS.enable")
        doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
        nodes = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": ".slot .glyph"})[
            "nodeIds"
        ]
        assert len(nodes) == 8
        for node in nodes:
            fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert len(fonts) == 1 and fonts[0]["familyName"] == "Mallow Cache", fonts
            assert fonts[0]["isCustomFont"] and fonts[0]["glyphCount"] == 1
        cdp.detach()
        assert page.locator("#pack").is_disabled()
        screen("desktop", 1440, 900)
        slots, pack = page.locator(".slot"), page.locator("#pack")
        slots.nth(0).click()
        assert page.locator(".slot.wrong").count() == 1
        assert pack.is_disabled()
        slots.nth(0).click()
        slots.nth(2).click()
        slots.nth(3).click()
        screen("phone", 390, 844)
        screen("compact", 320, 640)
        screen("tablet", 768, 1024)
        slots.nth(4).tap()
        assert pack.is_enabled()
        screen("ready-to-pack", 1440, 900)
        pack.click()
        # Use the labels printed on the order. Their sequence differs from
        # the inventory order, and the third order includes the first button.
        for n in range(2, 6):
            labels = page.locator(".wanted .label").all_text_contents()
            assert len(labels) == 3 and pack.is_disabled()
            for label in labels:
                page.get_by_role("button", name=label, exact=True).click()
            assert pack.is_enabled() and page.locator(".found").count() == 3
            pack.click()
        assert page.locator("#round").inner_text().lower() == "complete!"
        assert page.locator(".slot:disabled").count() == 8
        pack.click()
        assert pack.is_disabled()
        for key in "345":
            page.keyboard.press(key)
        assert pack.is_enabled() and page.locator(".found").count() == 3
        browser.close()
    assert not errors and not requests, (errors, requests)
    for i, sample in enumerate(checks):
        assert abs(sample["advance"] - 420) < 0.01, sample
        assert sample["inkError"] < 0.02, sample
        for px in ("16", "24", "64", "96"):
            assert (sample[px] > 0) == (i == 4), sample
    print("Five orders, restart, keyboard, mouse, touch, two fonts, eight sources. Offline.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    if not __debug__:
        parser.error("Use a Python interpreter with assertions enabled")
    verify(parser.parse_args().output)
