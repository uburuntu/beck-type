"""Offline Chromium proofing. Use the system Playwright environment."""

from pathlib import Path
import sys, shutil, json
from playwright.sync_api import sync_playwright

work = Path(sys.argv[1])
results = {}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), timeout=120000)
    for file, w, h, scale in [
        ("Roller-Daze", 1080, 1440, 1),
        ("Roller-Daze", 1080, 1440, 2),
        ("Sunwheel", 1360, 1220, 1),
    ]:
        page = browser.new_page(
            viewport={"width": w, "height": h}, device_scale_factor=scale, offline=True
        )
        page.set_default_timeout(90000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        if file == "Sunwheel":
            page.clock.install()
        page.set_content((work / (file + ".html")).read_text())
        fonts = page.evaluate(
            """async()=>{await document.fonts.ready;return [...document.fonts].map(f=>[f.family,f.status])}"""
        )
        assert len(fonts) == (2 if file == "Sunwheel" else 1) and all(
            state == "loaded" for face, state in fonts
        )
        filename = file + ("@2x" if scale == 2 else "") + ".png"
        page.screenshot(path=work / filename, full_page=True)
        results[filename] = dict(fonts=fonts, viewport=[w, h], scale=scale)
        if file == "Sunwheel":

            def clock():
                return page.locator("#timer").text_content()

            def advance(ms):
                page.clock.fast_forward(ms)

            assert clock() == "01:27"
            page.locator("#start").click()
            advance(1200)
            page.locator("#start").press("Enter")
            held = clock()
            assert held < "01:27"
            advance(3100)
            assert held == clock()
            page.locator("#start").press("Space")
            advance(88000)
            assert clock() == "00:00"
            page.locator("#reset").click()
            assert clock() == "01:27"
            widths = page.evaluate("""() => {
              const n=document.getElementById('timer'), orig=n.textContent
              const out={}
              for (const txt of ['00:00','01:27','11:11','88:88','99:59']) {
                n.textContent=txt
                out[txt]=n.getComputedTextLength()
              }
              n.textContent=orig
              return out
            }""")
            assert max(widths.values()) - min(widths.values()) < 0.01
            results["clock"] = dict(
                started=True, held=held, resumed=True, expired=True, reset=True, svg_advance=widths
            )
        assert not errors, errors
        page.close()
    browser.close()
(work / "render-check.json").write_text(json.dumps(results, indent=2) + "\n")
print(results)
