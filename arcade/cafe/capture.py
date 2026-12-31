"""Create offline examples with one fresh browser and deterministic page clock."""

from pathlib import Path
from sys import argv
from shutil import which
from playwright.sync_api import sync_playwright
from test_game import best_path, press

source = Path(argv[1] if len(argv) > 1 else "moon-cafe.html").read_text(encoding="utf8")


def run():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        for w, h, dpr, mobile in ((1600, 1000, 1, False), (390, 844, 2, True)):
            p = b.new_page(
                offline=True,
                locale="en-US",
                has_touch=mobile,
                is_mobile=mobile,
                viewport={"width": w, "height": h},
                device_scale_factor=dpr,
                reduced_motion="reduce",
            )
            p.on("pageerror", lambda e: print("ERROR", e))
            p.clock.install(time=1700000000000)
            p.clock.pause_at(1700000001000)
            p.set_content(source)
            p.evaluate("document.fonts.ready")
            p.screenshot(path="portrait.png" if mobile else "desktop.png")
            if mobile:
                p.set_viewport_size({"width": 320, "height": 568})
                p.evaluate('document.getElementById("lang").click()')
                p.keyboard.press("1")
                p.keyboard.press("3")
                p.screenshot(path="small.png")
            else:
                p.evaluate("""() => {
                  let seed=19;
                  Math.random = () => {seed = (seed*16807)%2147483647;return seed/2147483647};
                  document.getElementById("lang").click();
                  document.getElementById("rush").click();
                }""")
                for recipe in best_path(p.evaluate("recipes")):
                    press(p, recipe)
                p.clock.fast_forward(18000)
                path = best_path(p.evaluate("recipes"))
                press(p, path[0])
                assert p.locator("#clock").inner_text() == "0:42"
                assert p.locator("#score").inner_text() == "6"
                p.screenshot(path="rush.png")
            p.close()
        b.close()


if __name__ == "__main__":
    run()
