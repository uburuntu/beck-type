"""Check both Miri illustrations and the score on a desktop and a phone."""

from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright


def check(root):
    data = (root / "Miri.html").read_text()
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, has_touch=True)
        page.on("request", lambda r: errors.append(r.url))
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_content(data)
        page.evaluate("""async () => {
            await Promise.all([...document.images].map(image => image.decode()));
            await Promise.all([...document.fonts].map(face => face.load()));
        }""")
        metrics = page.evaluate("""() => {
            const c = document.createElement('canvas');
            c.width = 110; c.height = 128;
            const ctx = c.getContext("2d");
            function ink(family, letter) {
                ctx.font = "104px "+family;
                ctx.clearRect(0,0,110,128);
                ctx.fillText(letter, 10, 95);
                return c.toDataURL();
            }
            return [..."!.:;?iЁё•…j019"].map(letter =>
                ink("Plain", letter) !== ink("Winter", letter));
        }""")
        assert metrics == [True] * 10 + [False] * 4
        page.set_viewport_size({"width": 1190, "height": 870})
        assert page.locator("img.snow").is_visible()
        assert not page.locator("img.original").is_visible()
        assert "304 kerning pairs" in page.inner_text("aside")
        assert (root / "RIGHTS.txt").read_text().strip() in page.inner_text("footer")
        page.screenshot(path=root / "poster.png", full_page=True)
        for w in (1024, 390, 320):
            page.set_viewport_size({"width": w, "height": 740})
            for control, family in (("orig", "Plain"), ("flake", "Winter")):
                page.tap("#" + control)
                assert page.get_attribute("#" + control, "aria-pressed") == "true"
                assert page.eval_on_selector(
                    "#score", "s=>getComputedStyle(s).fontFamily"
                ).startswith(family)
                page.fill("#score", "7a0b")
                page.locator("#score").blur()
                assert page.input_value("#score") == "000070"
                assert page.evaluate("document.body.scrollWidth<=innerWidth")
        assert not errors, errors
        browser.close()
    print("Miri comparison passed for 10 changed masks and four protected masks.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
