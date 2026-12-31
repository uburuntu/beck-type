"""Check the editable type proof offline."""

import os
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

base = Path(sys.argv[1])
out = base / "screens"
out.mkdir(exist_ok=True)
notice = (base / "RIGHTS.txt").read_text()
(out / "RIGHTS.txt").write_text(notice)
source = (base / "letterbox.html").read_text()
assert notice.strip() in source
with sync_playwright() as b:
    chromium = os.environ.get("CHROMIUM", shutil.which("chromium"))
    browser = b.chromium.launch(executable_path=chromium)
    page = browser.new_page(viewport={"width": 1200, "height": 764}, offline=True)
    page.set_content(source)
    page.evaluate("document.fonts.ready")
    assert page.evaluate(
        "Array.from(document.fonts).some(f=>f.family==='Pocket'&&f.status==='loaded')"
    )
    page.screenshot(path=out / "letters.png", full_page=True)
    for w in [1200, 390]:
        page.set_viewport_size({"width": w, "height": 844})
        page.locator("input").fill("Плюша & Tilly")
        assert page.locator("output").text_content() == ""
        overflow = page.locator("section p, input").evaluate_all(
            "es=>es.map(e=>e.scrollWidth-e.clientWidth)"
        )
        assert not any(overflow), (w, overflow)
        name = "Е\u0308жик и МаИ\u0306"
        page.locator("input").fill(name)
        assert (
            page.locator("input").input_value() == name
            and not page.locator("output").text_content()
        )
        page.locator("input").fill("K")
        assert page.locator("output").text_content() == "Missing U+212A"
        page.locator("input").fill("Puff#%")
        assert page.locator("output").text_content() == "Missing U+0025"
    browser.close()
