"""Load the single-file proof with networking disabled and verify selection."""
import base64
import re
import shutil

from playwright.sync_api import sync_playwright

from standalone import FONTS, ROOT, page

document = page()
assert document == page()
assets = re.findall(rb"data:font/ttf;base64,([a-zA-Z0-9+/=]+)", document)
assert len(assets) == len(FONTS)
assert {base64.b64decode(asset) for asset in assets} == {(ROOT / p).read_bytes() for p in FONTS}

with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=shutil.which("chromium"))
    tab = browser.new_page(offline=True, viewport={"width": 360, "height": 800})
    errors = []
    tab.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
    tab.on("pageerror", lambda exc: errors.append(str(exc)))
    tab.set_content(document.decode("utf8"))
    cdp = tab.context.new_cdp_session(tab)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": "#player"})
    for face, family in [("pip","Pip Orchard"), ("revised","Pip Orchard"), ("port","Port Picnic")]:
        tab.select_option("#face", face)
        tab.fill("#name", "Олег и Паша")
        tab.evaluate("document.fonts.ready")
        fonts = cdp.send("CSS.getPlatformFontsForNode", node)["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"] and fonts[0]["familyName"] == family
        assert tab.evaluate("document.documentElement.scrollWidth") == 360
    tab.click("summary")
    assert tab.locator("pre").count() == 2
    assert not errors, errors
    print(browser.version, "offline proof passed")
