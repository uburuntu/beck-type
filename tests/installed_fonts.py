"""Optional Linux check after ./beck site. Requires fontconfig, Chromium and Playwright."""
from base64 import b64encode
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from playwright.sync_api import sync_playwright


PAIRWISE = Path(__file__).resolve().parents[1] / "dist" / "site" / "pairwise"


def install(folder):
    # Old hashed files may still be cached. Use only the specimen's current URLs.
    html = (PAIRWISE / "index.html").read_text(encoding="utf8")
    page, _ = json.JSONDecoder().raw_decode(html.partition("const data=")[2])
    banks = [("A", "Regular", page["bank"]["inter"]), ("B", "Regular", page["bank"]["ss3"]),
             ("M", "Regular", page["mixer"]["bank"]["Regular"]), ("M", "Bold", page["mixer"]["bank"]["Bold"])]
    fonts = folder / "fonts"
    fonts.mkdir()
    installed = {}
    for series, style, bank in banks:
        for i in range(16):
            code = f"{i:04b}"
            asset = Path(bank[code])
            assert asset.parent == Path("fonts") and asset.suffix == ".ttf", asset
            installed[series + code, style] = shutil.copyfile(PAIRWISE / asset, fonts / asset.name)

    # No system or user config includes. The private cache is deleted with the fonts.
    config = folder / "fonts.conf"
    config.write_text(f"<fontconfig><dir>{escape(str(fonts))}</dir>"
                      f"<cachedir>{escape(str(folder / 'cache'))}</cachedir></fontconfig>")
    env = dict(os.environ, FONTCONFIG_FILE=str(config))
    for (code, style), path in installed.items():
        family = f"Beck Pairwise {code}"
        actual = subprocess.check_output(["fc-match", "-f", "%{family}|%{style}|%{file}",
                                          f"{family}:style={style}"], text=True, env=env)
        assert actual == f"{family}|{style}|{path}", actual
    print(f"fontconfig matched all {len(installed)} active Pairwise family and style combinations")
    return installed, env


def pixels(page, code, style, path):
    raw = b64encode(path.read_bytes()).decode()
    page.evaluate("""async ([code, style, bytes]) => {
        const weight = style === 'Bold' ? '700' : '400';
        const face = new FontFace('Export', Uint8Array.from(atob(bytes), c => c.charCodeAt(0)), {weight});
        document.fonts.add(await face.load());
        const canvas = document.createElement('canvas');
        canvas.width = 900; canvas.height = 44;
        const ctx = canvas.getContext('2d');
        function draw(family, size) {
            ctx.clearRect(0,0,900,44);
            ctx.font = weight + ' ' + size + 'px "' + family + '"';
            ctx.fillText("Ila0 modern --> [#####-----] [1254376589] (!)", 2, 32);
            return canvas.toDataURL();
        }
        for (const px of [14, 18, 24]) {
            const installed = draw('Beck Pairwise ' + code, px);
            if (installed === draw('Beck Pairwise M0000', px))
                throw Error(code + ' ' + style + ' ' + px + 'px matched the wrong font');
            if (installed !== draw('Export', px))
                throw Error(code + ' ' + style + ' ' + px + 'px differed from file');
        }
        document.fonts.delete(face);
    }""", [code, style, raw])


if __name__ == "__main__":
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        installed, env = install(Path(temp))
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium"), env=env)
        page = browser.new_page()
        for code, style in [("A1101", "Regular"), ("B0011", "Regular"), ("M1111", "Regular"), ("M1111", "Bold")]:
            pixels(page, code, style, installed[code, style])
            print(code, style, "installed and file pixels agree at 14, 18 and 24 px")
        browser.close()
