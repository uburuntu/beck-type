"""Exercise the standalone HTML with system Chromium and Playwright in offline mode."""

import argparse
from pathlib import Path
import json
import shutil
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

FRIENDS = ["Квітка", "Ґудзик", "Єва", "Їжачок", "Мар’ян", "Іскра", "Ґава"]
SIZE_CHECKS = [
    (320, 568),
    (360, 640),
    (375, 667),
    (390, 844),
    (568, 320),
    (768, 1024),
    (844, 390),
    (912, 912),
    (1024, 768),
    (1366, 768),
    (1440, 900),
    (1920, 1080),
]
UI_CHECK = """() => {
    const visible = n => {
      const box=n.getBoundingClientRect();
      return box.top>=-.5 && box.left>=-.5 && box.right<=innerWidth+.5 && box.bottom<=innerHeight+.5;
    };
    const controls = document.querySelectorAll("h1,.tally,header button,#name,#fire,#hint,#rail");
    const boxes = Array.from(controls).map(n=>n.getBoundingClientRect());
    const hit = [];
    boxes.forEach((a,i)=>boxes.slice(i+1).forEach((b,j)=>{
      if (a.top<b.bottom && a.bottom>b.top && a.left<b.right && a.right>b.left)
        hit.push([controls[i].tagName,controls[j+i+1].id]);
    }));
    return {clipped:Array.from(controls).filter(el=>!visible(el)).map(n=>n.id||n.tagName),
            overlapping:hit};
}"""
FONT_CHECK = """async () => {
   const face=await document.fonts.load("32px Puffin");
   const c=document.createElement('canvas');
   c.width=1200; c.height=120;
   const ctx=c.getContext('2d');
   const pairs=[["Їжачок їде у гай. Київ, йод, Йосип.", "Їжачок їде у гай. Київ, йод, Йосип.".normalize("NFD")],
      ["Мар’ян","Марʼян"],["Мар’ян","Мар'ян"]];
   const paint=(s,px)=>{
      ctx.clearRect(0,0,c.width,c.height);
      ctx.font=px+"px Puffin";
      ctx.fillText(s,8,75);
      return c.toDataURL();
   };
   const sizes=[16,22,32,48];
   return { loaded:face.length===1 && face[0].status==="loaded",
      equivalent:pairs.map(([a,b])=>sizes.every(px=>paint(a,px)===paint(b,px))),
      scoreWidth:new Set(Array.from("0123456789",n=>ctx.measureText(n).width)).size };
}"""


def observe(page, expression):
    assert page.evaluate(expression), (
        expression,
        page.evaluate("[mode,power,document.querySelector('#hint').textContent]"),
    )


def advance(page, ms):
    # Keep real pointer/keyboard input. Land the animation frame on the
    # same instant even when the renderer is busy taking a screenshot.
    page.clock.fast_forward(ms)
    page.clock.run_for(17)


def run(game, out, executable):
    out.mkdir(parents=True, exist_ok=True)
    html = (game / "index.html").read_text(encoding="utf-8")
    rights = (game / "RIGHTS.txt").read_text(encoding="utf-8").strip()
    errors = []
    requests = []
    results = {"viewports": {}, "deliveries": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable)
        results["chromium"] = browser.version

        def open_game(w, h, *, touch=False, scale=1, reduced=False):
            page = browser.new_page(
                viewport={"width": w, "height": h},
                offline=True,
                has_touch=touch,
                device_scale_factor=scale,
                reduced_motion="reduce" if reduced else "no-preference",
            )
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "request",
                lambda r: requests.append(r.url) if not r.url.startswith("data:") else None,
            )
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            instant = datetime(2020, 1, 1, tzinfo=timezone.utc)
            page.clock.install(time=instant)
            page.clock.pause_at(instant + timedelta(minutes=1))
            page.set_content(html)
            page.evaluate("document.fonts.ready")
            advance(page, 40)
            assert rights in page.locator("#guide").text_content()
            assert "<use" in html
            return page

        def shot(page, name):
            page.screenshot(path=out / (name + ".png"), animations="disabled")

        page = open_game(1440, 900)
        shot(page, "desk")
        results["font"] = page.evaluate(FONT_CHECK)
        assert results["font"] == {"loaded": True, "equivalent": [True] * 3, "scoreWidth": 1}, (
            results["font"]
        )
        page.locator("#book").click()
        assert page.locator(".route").all_text_contents() == FRIENDS
        shot(page, "book")
        page.get_by_role("button", name="Їжачок").click()
        assert page.locator("#name").text_content() == "Їжачок"
        page.locator("#book").click()
        page.get_by_role("button", name="Квітка").click()

        # Quick release and Escape both leave the parcel with the sender.
        page.locator("#fire").click()
        advance(page, 750)
        observe(
            page, "mode==='ready' && document.querySelector('#hint').textContent.includes('довше')"
        )
        assert page.locator("#count").text_content() == "00/07"
        page.keyboard.down("Space")
        page.keyboard.press("Escape")
        page.keyboard.up("Space")
        assert page.evaluate("mode==='ready' && power===0")
        results["missAndCancel"] = True

        # Use genuine pointer and keyboard events. Timing targets are read from the visible meter.
        durations = [850, 600, 960, 705, 390, 970, 600]
        for i, friend in enumerate(FRIENDS):
            observe(page, "mode==='ready'")
            assert page.locator("#name").text_content() == friend
            mouse = i % 2 != 0
            button = page.locator("#fire").bounding_box()
            if mouse:
                page.mouse.move(
                    button["x"] + button["width"] / 2, button["y"] + button["height"] / 2
                )
                page.mouse.down()
            else:
                page.keyboard.down("Space")
            advance(page, durations[i])
            observe(
                page,
                """() => {
               const t=document.querySelector('#target').getBoundingClientRect();
               const p=document.querySelector('#pin').getBoundingClientRect();
               return p.left + p.width/2 > t.left+t.width*.30 && p.left<t.right;
            }""",
            )
            if mouse:
                page.mouse.up()
            else:
                page.keyboard.up("Space")
            advance(page, 750)
            observe(page, "mode==='next' || mode==='done'")
            assert page.locator("#count").text_content() == f"{i + 1:02d}/07", friend
            results["deliveries"].append(
                {
                    "name": friend,
                    "input": "mouse" if mouse else "Space",
                    "score": page.locator("#count").text_content(),
                }
            )
            print("Verified", friend, flush=True)
            if i == 6:
                assert page.locator("#hint").text_content() == "Усі листи доставлено!"
                shot(page, "finish")
            page.locator("#fire").click()
            advance(page, 1100)
        observe(page, "mode==='ready'")
        assert page.locator("#count").text_content() == "00/07"
        results["replay"] = True

        # Keep an actual mid-hold view of the envelope trajectory for the art review.
        page.locator("#book").click()
        page.get_by_role("button", name="Їжачок").click()
        page.keyboard.down("Space")
        advance(page, 660)
        observe(page, "power>.44 && power<.57")
        shot(page, "aim")
        page.keyboard.press("Escape")
        page.keyboard.up("Space")
        page.locator("#book").click()
        page.get_by_role("button", name="Квітка").click()

        for w, h in SIZE_CHECKS:
            page.set_viewport_size({"width": w, "height": h})
            advance(page, 40)
            checks = page.evaluate(UI_CHECK)
            results["viewports"][f"{w}x{h}"] = checks
            if any(checks.values()):
                print(w, h, checks, flush=True)
            if (w, h) in [(1366, 768), (768, 1024), (844, 390)]:
                shot(page, {1366: "wide", 768: "tablet", 844: "land"}[w])
        page.close()

        # Touch and slow mode are exercised independently of mouse and keyboard.
        page = open_game(390, 844, touch=True, scale=2, reduced=True)
        shot(page, "mobile")
        page.locator("#help").tap()
        page.locator("#slow").check()
        page.locator("#guide .close").tap()
        page.locator("#book").tap()
        shot(page, "mobile-book")
        page.get_by_role("button", name="Ґудзик").tap()
        btn = page.locator("#fire").bounding_box()
        cdp = page.context.new_cdp_session(page)
        cdp.send(
            "Input.dispatchTouchEvent",
            {
                "type": "touchStart",
                "touchPoints": [
                    {"x": btn["x"] + btn["width"] / 2, "y": btn["y"] + btn["height"] / 2}
                ],
            },
        )
        advance(page, 1180)
        observe(page, "power>.4 && power<.48")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        advance(page, 260)
        observe(page, "mode==='next'")
        assert page.locator("#count").text_content() == "01/07"
        page.locator("#fire").tap()
        assert page.locator("#name").text_content() == "Єва"
        results.update(touch=True, slow=True, reducedMotion=True)
        page.close()
        browser.close()
    results.update(consoleErrors=errors, externalRequests=requests)
    (out / "browser-checks.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert not errors and not requests, results
    assert all(not any(v.values()) for v in results["viewports"].values()), results["viewports"]
    print("All offline checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    opts = parser.parse_args()
    run(opts.game, opts.proof, opts.chromium)
