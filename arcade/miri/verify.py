#!/usr/bin/env python3
"""Offline smoke/playthrough tests using actual keyboard and touchscreen input."""

import argparse
from base64 import b64decode
from io import BytesIO
import re
from fontTools.ttLib import TTFont
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

# Give the game a frame clock independent of CI load. No game state is written.
CLOCK = """() => {
  let milliseconds = 0;
  let frame;
  window.requestAnimationFrame = callback => {frame=callback};
  window.tick = duration => {
    while(duration>0){
      let dt=Math.min(80,duration);
      duration-=dt;
      frame(milliseconds+=dt);
    }
  };
}"""


def check(browser, html, out, mobile):
    lang = "ru" if mobile else "en"
    viewport = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 720}
    context = browser.new_context(offline=True, viewport=viewport, has_touch=mobile)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append("Unexpected request " + r.url[:90]))
    page.evaluate(CLOCK)
    page.set_content(html)
    page.evaluate("document.fonts.ready")
    client = context.new_cdp_session(page)

    def screenshot(name):
        page.screenshot(path=out / f"{name}-{lang}.png", animations="disabled")

    def tick(ms):
        page.evaluate("(ms)=>tick(ms)", ms)
        assert not errors, errors

    def verify_mode(expected):
        assert page.locator("main").get_attribute("data-mode") == expected

    def click(selector):
        if mobile:
            page.tap(selector)
        else:
            page.click(selector)

    def hold():
        if mobile:
            box = page.locator("#jump").bounding_box()
            client.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touchStart",
                    "touchPoints": [
                        {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
                    ],
                },
            )
        else:
            page.keyboard.down("Space")

    def release():
        if mobile:
            client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        else:
            page.keyboard.up("Space")

    tick(100)
    if mobile:
        click("#lang")
    assert page.locator("html").get_attribute("lang") == lang
    assert page.evaluate("document.fonts.check('32px Pocket')")
    verify_mode("home")
    # Include strings from other views that have not been mounted yet.
    labels = page.evaluate("Object.values(copy).flatMap(dictionary=>Object.values(dictionary))")
    with TTFont(
        BytesIO(b64decode(re.search(r"data:font/ttf;base64,([A-Za-z0-9+/=]+)", html)[1]))
    ) as face:
        glyphs = face.getBestCmap()
        missing = {c for c in "".join(labels) + "0123456789/x+" if ord(c) not in glyphs}
        assert not missing, missing
        assert all(face["hmtx"][glyphs[ord(str(i))]][0] == 600 for i in range(10))
    screenshot("miri")
    click("#info")
    assert page.locator("#about").is_visible()
    click("#again")
    if mobile:
        click("#start")
    else:
        page.keyboard.press("Enter")
    tick(160)
    verify_mode("run")
    width = page.locator("#score").bounding_box()["width"]
    tick(1480)
    assert page.evaluate("run.collected===3 && run.hearts===3")
    if mobile:
        click("#pause")
    else:
        page.keyboard.press("p")
    verify_mode("paused")
    old_x = page.evaluate("run.x")
    tick(1200)
    assert page.evaluate("run.x") == old_x
    screenshot("pause")
    if mobile:
        click("#again")
    else:
        page.keyboard.press("Escape")
    verify_mode("run")

    # Time each jump from its approach, using only the simulated input state.
    n = page.evaluate("run.logs.length")
    for i in range(n):
        page.evaluate(
            """i=>{
          let frames=0;
          while(mode==="run" && run.logs[i].x-run.x>run.speed*.496){
            if(++frames>60)throw new Error('stalled');
            const lead=(run.logs[i].x-run.x)/run.speed;
            tick(Math.min(80,Math.max(10,(lead-.49)*1000)));
          }
        }""",
            i,
        )
        verify_mode("run")
        if i == 0:
            screenshot("approach")
        hold()
        tick(300)
        assert page.evaluate("run.air")
        release()
        tick(80)
        if i in (0, 7, 15):
            label = {0: "jump", 7: "ridge", 15: "dawn"}[i]
            screenshot(label)
            print(lang, label, page.locator("#score").text_content(), flush=True)
        assert abs(width - page.locator("#score").bounding_box()["width"]) < 0.1
    tick(2600)
    verify_mode("won")
    assert page.evaluate("run.hearts===3 && run.collected===69")
    assert page.locator("#final").text_content() == "018680"
    screenshot("finish")
    click("#again")
    verify_mode("run")
    tick(160)
    # Tap once, then ride into three stumps to check damage and the game-over state.
    if mobile:
        page.touchscreen.tap(175, 360)
    else:
        page.keyboard.press("ArrowUp")
    tick(150)
    assert page.evaluate("run.air")
    tick(8500)
    verify_mode("lost")
    assert page.locator("#record").text_content() == "018680"
    assert page.evaluate("run.hearts===0")
    screenshot("snowbank")
    click("#home")
    verify_mode("home")
    assert not errors, errors
    print(lang, "won 018680, 69/69, 3/3. Pause, replay, tap, loss and home passed.", flush=True)
    context.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("screens", type=Path)
    cli.add_argument("--only", choices=["en", "ru"])
    args = cli.parse_args()
    args.screens.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=which("chromium"),
            headless=True,
            args=[
                "--disable-background-networking",
                "--disable-gpu",
                "--disable-sync",
                "--no-first-run",
            ],
        )
        for language in [args.only] if args.only else ["en", "ru"]:
            check(browser, args.html.read_text(encoding="utf8"), args.screens, language == "ru")
        browser.close()
