"""Photograph seven moves in an ordinary motion-enabled offline Chromium page."""

import shutil
from argparse import ArgumentParser
from pathlib import Path

from browser import load, score
from playwright.sync_api import sync_playwright

parser = ArgumentParser(description=__doc__)
parser.add_argument("game", type=Path)
parser.add_argument("snapshot", type=Path)
opts = parser.parse_args()
if opts.snapshot.exists():
    raise FileExistsError(opts.snapshot)
with sync_playwright() as pw:
    chromium = pw.chromium.launch(
        executable_path=shutil.which("chromium"), args=["--disable-dev-shm-usage"]
    )
    page = chromium.new_page(viewport={"width": 1200, "height": 768}, offline=True)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    load(page, opts.game.read_text())
    for i in (1, 2, 3, 7, 11, 10, 9):
        page.locator(f'[data-cell="{i}"]').click()
    page.locator("#sparks i").first.wait_for(state="detached", timeout=8000)
    score(page, 7)
    assert not errors
    options = {"quality": 94} if opts.snapshot.suffix == ".jpg" else {}
    page.screenshot(path=opts.snapshot, full_page=True, **options)
    chromium.close()
