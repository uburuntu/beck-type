"""Exercise the HUD in Chromium. Requires Playwright, FontTools and Pillow."""
import argparse
import io
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
FACES = {"pip": "Pip Orchard", "revised": "Pip Orchard", "port": "Port Picnic", "base": "Pixelify Sans"}
NAMES = ["Олег и Паша", "Алёна", "Але\u0308на", "Жанна-Люся", "Щербаков", "Finley", "Ёж и Йонас"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def inspect(page, output, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]

    def fonts(selector):
        page.evaluate("document.fonts.ready")
        node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": selector})
        return cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]

    def check(selector, missing=0):
        runs = fonts(selector)
        custom = {r["familyName"] for r in runs if r["isCustomFont"]}
        fallback = sum(r["glyphCount"] for r in runs if not r["isCustomFont"])
        assert custom == {family} and fallback == missing, (selector, family, runs)
        return runs

    def probe(text, missing=0):
        page.fill("#name", text)
        assert page.text_content("#player") == text
        return check("#player", missing)

    repertoire = json.loads((ROOT / "pip/project.json").read_text())["required"]
    report = {}
    originals = {}
    for face, family in FACES.items():
        page.select_option("#face", face)
        item = report[face] = {}
        item["control"] = probe(NAMES[0], 2 if face == "base" else 0)
        item["outside"] = probe("Әлия", 1)
        if face == "base":
            continue
        for size in [16, 32]:
            page.click(f'[data-size="{size}"]')
            assert page.eval_on_selector("#player", "e=>getComputedStyle(e).fontSize") == f"{size}px"
            check("#sample")
            for start in range(0, len(repertoire), 15):
                probe(repertoire[start:start+15])
            for name in reversed(NAMES):
                probe(name)
                assert page.eval_on_selector("#player", "e=>e.scrollWidth===e.clientWidth")
            probe("Алёна")
            composed = page.locator("#player").screenshot()
            probe("Але\u0308на")
            assert page.locator("#player").screenshot() == composed
            probe(NAMES[0])
            box = None
            edges = item[str(size)] = {}
            for digits in ["111111", "000000", "888888", "105080"]:
                page.get_by_role("button", name=digits).click()
                field = page.locator("#score")
                assert field.text_content() == digits
                check("#score")
                if box is None:
                    box = field.bounding_box()
                assert field.bounding_box() == box
                image = Image.open(io.BytesIO(field.screenshot())).convert("L")
                if face == "pip":
                    originals[size, digits] = image.tobytes()
                elif face == "revised":
                    changed = image.tobytes() != originals[size, digits]
                    assert changed == ("0" in digits), (size, digits)
                # Ignore rounded corners and fractional screenshot padding.
                ink = image.crop((6, 2, image.width-6, image.height-2)).point(lambda p: 255 if p > 130 else 0).getbbox()
                assert ink and 0 < ink[1] < ink[3] < image.height-4, (digits,ink,image.size)
                edges[digits] = [ink[0]+6, image.width - ink[2]-6]
                assert min(edges[digits]) > 6
            assert len(set(map(tuple, edges.values()))) == 1, (face, size, edges)
            page.mouse.move(0, 0)
            if output:
                page.screenshot(path=output / f"{face}-{size}.png", full_page=True)
                if face == "revised" and size == 32:
                    page.locator("#screen").screenshot(path=output / "apple-run.png")
        probe("Я" * 120)
        assert "shortened" in page.inner_text("#notice")
    page.select_option("#face", "port")
    # Damage a disposable output only, leaving both project files intact.
    page.evaluate("""async () => {
        const damaged = new FontFace("broken","url(broken.ttf)");
        document.fonts.add(await damaged.load());
        document.querySelector("#player").style.fontFamily = "broken, sans-serif";
    }""")
    family = FACES["port"]
    report["missing П in export"] = probe(NAMES[0], 1)
    page.click("#start")
    page.keyboard.down("ArrowRight")
    page.wait_for_function("x>=177")
    page.keyboard.up("ArrowRight")
    page.wait_for_function("document.querySelector('#score').textContent==='105090'", timeout=2500)
    page.click("#start")
    assert not errors, errors
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save screenshots and measurements here")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as temp, sync_playwright() as p:
        for file in ["index.html", "game.js", "game.css", "pip/PipOrchard.ttf",
                     "pip/revised.ttf", "port/PortPicnic.ttf", "port/base.ttf"]:
            target = Path(temp, file)
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / file, target)
        with TTFont(ROOT / "port/PortPicnic.ttf", recalcTimestamp=False) as font:
            for table in font["cmap"].tables:
                table.cmap.pop(ord("П"), None)
            font.save(Path(temp, "broken.ttf"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=temp))
        with server, p.chromium.launch(executable_path=shutil.which("chromium")) as browser:
            Thread(target=server.serve_forever, daemon=True).start()
            page = browser.new_page(viewport={"width": 1100, "height": 840}, device_scale_factor=1)
            try:
                result = inspect(page, args.output, f"http://127.0.0.1:{server.server_port}/")
            finally:
                server.shutdown()
            result["Chromium"] = browser.version
            data = json.dumps(result, indent=2, ensure_ascii=False)
            if args.output:
                (args.output / "report.json").write_text(data + "\n")
            print(data)


if __name__ == "__main__":
    main()
