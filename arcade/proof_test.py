"""Compare inline before/after proofs with their individual Chromium renders."""
from pathlib import Path
import re
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def render(page, *proofs):
    page.set_content("<style>body{margin:0}svg{display:block}</style>" + "".join(proofs))
    return [svg.screenshot() for svg in page.locator("svg").all()]


with sync_playwright() as browser_api:
    browser = browser_api.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1200, "height": 920}, offline=True)
    for folder, second in [("crest", "after"), ("shout", "shout")]:
        left, right = [(ROOT / folder / f"{name}.svg").read_text() for name in ("before", second)]
        individual = render(page, left) + render(page, right)
        assert individual[0] != individual[1], folder
        assert render(page, left, right) == individual
        assert render(page, right, left) == individual[::-1]
        # Reproduce the original failure by giving both drawings one ID.
        same_id = [re.sub("glyphry-[0-9a-f]+", "run", data) for data in (left, right)]
        collision = render(page, *same_id)
        assert collision[0] == collision[1], folder
        print(folder, "inline and individual proofs agree, duplicate ID control failed as expected")
    browser.close()
