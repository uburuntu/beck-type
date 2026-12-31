"""Exercise the offline game through real controls. No state injection or test mode."""

import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

from playwright.sync_api import sync_playwright


def check_font(page):
    widths = page.evaluate("""async () => {
      await document.fonts.ready;
      const c=document.createElement('canvas').getContext('2d');
      // At half the UPM the left end of the hand-edited bar covers x=82.
      // The sheet's unedited diagonal stays to the right of all three probes.
      c.canvas.width=325;
      c.canvas.height=350;
      c.font='500px Sunwheel';
      c.fillText('7',0,350);
      const bar=[155,201,248].map(y=>c.getImageData(82,y,1,1).data[3]);
      c.font='100px Sunwheel';
      const samples=['00000','01111','07777','12216','88888','00:00','00:17','00:47'];
      return {
        seven_alpha_above_on_below:bar,
        families:[...document.fonts].map(f=>[f.family,f.status]),
        scoreboard:getComputedStyle(document.getElementById('score')).fontFamily,
        advances:Object.fromEntries(samples.map(s=>[s,c.measureText(s).width]))
      }
    }""")
    assert widths["seven_alpha_above_on_below"] == [0, 255, 0], widths
    assert widths["families"] == [["Sunwheel", "loaded"]]
    assert widths["scoreboard"].startswith("Sunwheel")
    for sample, k in widths["advances"].items():
        assert abs(k - (288 if ":" in sample else 325)) < 0.02, widths
    return widths


def exercise(browser, html, route, out, phone):
    width, height, dpr = (390, 844, 2) if phone else (1440, 900, 1)
    platform = "phone" if phone else "desktop"
    page = browser.new_page(
        viewport={"width": width, "height": height},
        device_scale_factor=dpr,
        offline=True,
        has_touch=phone,
        is_mobile=phone,
    )
    page.set_default_timeout(90000)
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("request", lambda r: problems.append(r.url) if not r.url.startswith("data:") else None)
    page.clock.install(time=0)
    page.clock.pause_at(1000)
    page.set_content(html)
    page.wait_for_selector('#rink[data-loaded="1"]')

    def snap(key):
        page.screenshot(path=out / f"{platform}-{key}.png")

    def tap(selector):
        rect = page.locator(selector).bounding_box()
        page.touchscreen.tap(rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2)

    def read():
        return page.evaluate("""() => {
          const el=id=>document.getElementById(id)
          return [el('rink').dataset.mode,el('clock').textContent,
                  el('score').textContent,el('meter').getAttribute('aria-valuenow')];
        }""")

    def measure():
        return page.evaluate("""() => ['score','clock'].map(id=>{
           const r=document.createRange();
           r.selectNodeContents(document.getElementById(id));
           return r.getBoundingClientRect().width;
        })""")

    def start():
        if phone:
            tap("#play")
        else:
            page.keyboard.press("Enter")
        assert read() == ["playing", "00:47", "00000", "0"], read()

    forward = page.clock.fast_forward
    result = {"viewport": [width, height], "dpr": dpr, "font": check_font(page)}
    assert read()[0] == "title"
    snap("title")
    start()
    result["initial_widths"] = measure()
    forward(1410)
    assert read() == ["playing", "00:46", "00100", "1"], read()
    if phone:
        tap("#pause")
    else:
        page.keyboard.press("Escape")
    held = read()
    forward(4000)
    assert held[0] == "paused" and held == read()
    if phone:
        tap("#resume")
    else:
        page.keyboard.press("Escape")
    forward(1560)
    assert read() == ["playing", "00:45", "00200", "2"], read()
    snap("rink")
    forward(430)
    assert read() == ["playing", "00:44", "00200", "0"], read()  # first center cone
    forward(44000)
    result["idle"] = read()
    assert result["idle"][:3] == ["lost", "00:00", "02200"], read()
    if not phone:
        snap("lost")
    start()
    # On replay the route is mirrored. Send only keypresses or screen taps,
    # allowing a human-sized gap between each change and the next crossing.
    lane, now, actions = 0, 0, 0
    for n, c in enumerate(route):
        target = 1 - "LCR".index(c)
        if target != lane:
            if phone:
                tap(f'[data-lane="{target}"]')
                actions += 1
            else:
                for _ in range(abs(target - lane)):
                    page.keyboard.press("ArrowRight" if target > lane else "ArrowLeft")
                    actions += 1
        lane = target
        at = round(1220 + 960 * n - 3.27 * n * n)
        forward(at + 127 - now)
        now = at + 127
        score = 100 * (n + 1) + 777 * ((n + 1) // 7)
        observed = read()
        assert observed[0] == "playing" and int(observed[2]) == score, (n, observed, score)
        if n == 6:
            result["jackpot"] = observed
            assert result["initial_widths"] == measure()
            result["jackpot_widths"] = measure()
            assert observed[2:] == ["01477", "7"]
            snap("jackpot")
        if n == 38:
            assert page.locator("#target").text_content() == "GOAL HIT!"
    assert result["initial_widths"] == measure()
    forward(47075 - now)
    assert read()[:3] == ["won", "00:00", "12216"], read()
    assert page.locator("#stats").text_content() == "60 STARS / 8 JACKPOTS"
    result.update(
        winner=read(), successful_turns=actions, paused=True, resumed=True, cone_reset=True
    )
    if not phone:
        snap("won")
    start()
    result["replay"] = read()
    if phone:
        page.set_viewport_size({"width": 844, "height": 390})
        forward(2960)
        assert read()[2] == "00200"
        rect = page.locator("#scene").bounding_box()
        assert rect["width"] > 800 and rect["height"] < 390, rect
        result["rotation"] = [844, 390]
    assert not problems, problems
    page.close()
    return result


def main(html_file, out):
    out.mkdir(parents=True, exist_ok=True)
    html = html_file.read_text(encoding="utf-8")
    encoded = re.search(r"data:font/ttf;base64,([a-zA-Z0-9+/=]+)", html).group(1)
    route = re.search(r'const ROUTE = "([LCR ]+)"', html).group(1).replace(" ", "")
    assert len(route) == 60
    report = {"ttf_sha256": hashlib.sha256(base64.b64decode(encoded)).hexdigest()}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"), timeout=120000)
        for phone in [False, True]:
            result = exercise(browser, html, route, out, phone)
            key = "phone" if phone else "desktop"
            report[key] = result
            print(
                key,
                result["winner"],
                "with",
                result["successful_turns"],
                "steering inputs",
                flush=True,
            )
        browser.close()
    (out / "checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 -B verify.py GAME.html OUTPUT-DIR")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
