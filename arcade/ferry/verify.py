"""Re-run in a Python environment with Playwright and an installed Chromium."""

from base64 import b64decode
from hashlib import sha256
from json import loads
from pathlib import Path
import re
import os
import sys
import shutil
from playwright.sync_api import sync_playwright
from solutions import paths

os.chdir(sys.argv[1])
game = Path("Last-Ferry.html").read_text()
inventory = loads(Path("proof/after.json").read_text())
notice = Path("RIGHTS.txt").read_text()
embedded = b64decode(re.search("font/ttf;base64,([A-Za-z0-9+/=]+)", game).group(1))
assert sha256(embedded).hexdigest() == inventory["sha256"]
assert embedded == Path("project/Nightline.ttf").read_bytes()
assert notice in game
assert len(inventory["icons"]) == 13
for icon in inventory["icons"]:
    assert icon["advance"] == 880
    assert (
        icon["source_sha256"] == sha256(Path("project/art", icon["file"]).read_bytes()).hexdigest()
    )
levels = loads(Path(__file__).resolve().parent.joinpath("src/routes.json").read_text())
routes = [paths(level) for level in levels]
assert [len(p) for p in routes] == [12, 4, 1]
print("Asset checks passed. Accepted TTF", inventory["sha256"])
print("Complete valid routes", [len(p) for p in routes])
seen = set()
requests = []
errors = []
out = Path("proof/screens")
out.mkdir(exist_ok=True, parents=True)


def page_for(width, height, html=game, phone=False):
    p = browser.new_page(
        viewport={"width": width, "height": height},
        offline=True,
        reduced_motion="reduce",
        device_scale_factor=1,
        has_touch=phone,
    )
    p.set_default_timeout(12000)
    p.on("request", lambda req: requests.append(req.url))
    p.on("pageerror", lambda err: errors.append(str(err)))
    p.on("console", lambda item: errors.append(item.text) if item.type == "error" else None)
    p.set_content(html)
    p.evaluate("document.fonts.ready")
    return p


def check_game(page):
    assert page.evaluate("ICONS") == inventory["map"]
    assert page.evaluate("document.fonts.check('16px Nightline', ICONS.planetarium)")
    metrics = page.evaluate("""() => {
      const ctx=document.createElement('canvas').getContext('2d');
      ctx.font='16px Nightline';
      return Object.values(ICONS).map(symbol=>{
        ctx.clearRect(0,0,24,24);
        ctx.fillText(symbol,4,17);
        const data=ctx.getImageData(0,0,24,24).data;
        return [ctx.measureText(symbol).width,data.filter((x,i)=>i%4===3&&x>=100).length];
      });
    }""")
    assert all(abs(width - 14.08) < 0.05 and dots > 15 for width, dots in metrics), metrics
    print("16 px canvas · 13 symbols with a 14.08 px advance and visible ink")
    assert page.evaluate(
        "document.body.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight+1"
    )
    assert page.evaluate(
        "document.querySelector('#ticket').scrollWidth<=document.querySelector('#ticket').clientWidth+1"
    )


def screen(page, name):
    page.mouse.move(0, 0)
    page.screenshot(path=str(out / (name + ".png")), animations="disabled", full_page=True)


def act(page, selector, phone=False):
    control = page.locator(selector)
    if phone:
        control.tap()
    else:
        control.click()


def at(page, stop):
    return page.locator('[data-stop="' + stop + '"]')


def trip_checks(page, phone):
    for n, solutions in enumerate(routes):
        assert page.evaluate("level") == n
        symbols = page.evaluate("""Array.from(document.querySelectorAll('[data-icon]')).map(e=>{
           if(getComputedStyle(e).fontFamily!=='Nightline'||e.textContent!==ICONS[e.dataset.icon])
              throw Error('Broken font or character');
           return e.dataset.icon;
        })""")
        seen.update(symbols)
        route = solutions[0]
        if n == 2:
            act(page, "#hint", phone)
            assert page.locator(".suggest").get_attribute("data-stop") == route[1]
        for i, stop in enumerate(route[1:], 1):
            assert at(page, stop).get_attribute("aria-disabled") == "false"
            act(page, '[data-stop="' + stop + '"]', phone)
            assert page.evaluate("path") == route[: i + 1]
            if n == 1 and i == 3:
                screen(page, "phone-2-fr" if phone else "trip-2-en")
            if n == 2 and i == 7 and not phone:
                screen(page, "trip-3-en")
        assert page.locator("#dialog").is_visible()
        assert page.locator(".stamp.stamped").count() == 4
        if n == 2 and not phone:
            screen(page, "home-en")
        act(page, "#proceed", phone)
        print("Completed", route, "by touch" if phone else "by click")
    assert page.evaluate("path==='S' && level===0")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
    print("Offline Chromium", browser.version)
    page = page_for(1280, 820)
    check_game(page)
    screen(page, "trip-1-en")
    act(page, "#help")
    assert notice.strip() in page.locator("#dialog").text_content()
    page.keyboard.press("Escape")
    act(page, "#hint")
    assert page.locator(".suggest").get_attribute("data-stop") == "A"
    at(page, "A").press("Enter")
    assert page.evaluate("path") == "SA"
    assert page.evaluate("document.activeElement.classList.contains('ready')")
    act(page, "#fr")
    assert page.evaluate("document.documentElement.lang==='fr' && path==='SA'")
    act(page, "#undo")
    assert page.evaluate("path==='S'")
    act(page, "#en")
    for stop in "ABC":
        at(page, stop).click()
    x = at(page, "D").bounding_box()
    page.mouse.click(x["x"] + x["width"] / 2, x["y"] + x["height"] / 2)
    assert page.evaluate(
        "path==='SABC' && document.querySelector('#toast').textContent.includes('Planetarium')"
    )
    for stop in "GH":
        at(page, stop).click()
    assert page.locator(".ready").count() == 0
    act(page, "#hint")
    assert "blocked" in page.locator("#toast").text_content()
    act(page, "#reset")
    print(
        "Help, Escape, hint, keyboard navigation, live language switch, undo, out-of-order rejection, dead end and reset passed"
    )
    trip_checks(page, False)
    page.close()
    page = page_for(390, 844, phone=True)
    check_game(page)
    act(page, "#fr", True)
    screen(page, "phone-1-fr")
    trip_checks(page, True)
    page.close()
    page = page_for(980, 890, Path("proof/comparison.html").read_text())
    page.wait_for_selector("body[data-ready=true]")
    assert page.evaluate(
        """new Set(Array.from(document.querySelectorAll("canvas")).map(c=>c.toDataURL())).size===3"""
    )
    screen(page, "optical")
    page.close()
    browser.close()
assert seen == inventory["map"].keys(), seen
assert not requests and not errors, (requests, errors)
print("All 13 symbols rendered from the embedded map. No network requests or console/page errors.")
