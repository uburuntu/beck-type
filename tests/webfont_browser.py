"""Exercise the standalone WOFF2 script in offline Chromium without a built site."""
import base64
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from toolkit.fonts import ROOT, read_font
from toolkit.webfont import encoder_script


def check():
    sources = [(ROOT / f"vendor/plexmono/IBMPlexMono-{weight}.ttf").read_bytes()
               for weight in ("Regular", "Bold")]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, service_workers="block")
        requests, errors = [], []
        page.on("request", lambda req: requests.append(req.url))
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.set_content("""<meta http-equiv="Content-Security-Policy"
          content="default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'"><script>
          const A = 1, g = 2, instantiate = WebAssembly.instantiate;
          let starts = 0;
          WebAssembly.instantiate = (...args) => { starts++; return instantiate(...args); };
        </script>""" + f"<script>{encoder_script()}</script>")
        assert page.evaluate("[A, g, starts]") == [1, 2, 0]
        outputs = page.evaluate("""async data => {
          const inputs = data.map(s => Uint8Array.from(atob(s), c => c.charCodeAt(0)));
          const results = await Promise.all(inputs.map(encodeWoff2));
          for (const bytes of results) {
            if (!(bytes instanceof Uint8Array)) throw Error("Expected WOFF2 bytes");
            await new FontFace("Test", bytes).load();
          }
          return results.map(bytes => btoa(Array.from(bytes, b => String.fromCharCode(b)).join("")));
        }""", [base64.b64encode(s).decode() for s in sources])
        assert page.evaluate("starts") == 1
        assert page.evaluate("encodeWoff2(new Uint8Array(12)).then(() => false, () => true)")
        assert not requests, requests
        assert not errors, errors
        browser.close()
    for source, result in zip(sources, outputs, strict=True):
        data = base64.b64decode(result)
        assert data.startswith(b"wOF2") and len(data) < len(source)
        with read_font(source) as before, read_font(data) as after:
            assert before.getBestCmap() == after.getBestCmap()
            assert before["hmtx"].metrics == after["hmtx"].metrics
            for name in before.getGlyphOrder():
                old = before["glyf"][name].getCoordinates(before["glyf"])
                assert old == after["glyf"][name].getCoordinates(after["glyf"]), name
            for tag in ("name", "GSUB", "GPOS"):
                assert before.getTableData(tag) == after.getTableData(tag), tag


if __name__ == "__main__":
    check()
