"""Run offline Chromium tests from the same directory as moon-cafe.html."""

from itertools import permutations
from pathlib import Path
from shutil import which
from sys import argv
from playwright.sync_api import sync_playwright

source = Path(argv[1] if len(argv) > 1 else "moon-cafe.html").read_text(encoding="utf8")
assert "{{TOOVO_TTF_BASE64}}" not in source
assert (
    "Private design draft. Ownership and permission for distribution have not been established."
    in source
)


def best_path(orders):
    winners = [p for p in permutations(orders) if p[0][-1] == p[1][0] and p[1][-1] == p[2][0]]
    assert len(winners) == 1
    return winners[0]


def check_layout(p, w, h):
    p.set_viewport_size({"width": w, "height": h})
    bounds = p.evaluate("""()=>{
      const select=q=>document.querySelector(q).getBoundingClientRect();
      const bottom=q=>select(q).bottom, right=q=>select(q).right;
      const top=q=>select(q).top, left=q=>select(q).left;
      return {
       header:left('nav')-right('#stats'),
       pantry:top('#pantry')-bottom('.guide'),
       modes:top('.modes')-bottom('#pantry'),
       edge:innerHeight-bottom('.modes'),
       width:innerWidth-document.documentElement.scrollWidth
      };
    }""")
    assert all(x >= -1 for x in bounds.values()), (w, h, bounds)


def press(p, recipe):
    for ingredient in recipe:
        p.keyboard.press(str(ingredient + 1))


def verify_play(p):
    assert p.evaluate("document.fonts.check('36px Toovo','TOOVO ТООВО 0123456789:')")
    assert p.locator(".seat").count() == 3
    assert p.locator("#score").inner_text() == "0"
    p.keyboard.press("6")
    assert not p.locator(".checked").count()
    p.keyboard.press("1")
    assert p.locator(".checked").count() == 1
    p.keyboard.press("Backspace")
    assert not p.locator(".checked").count()
    press(p, [0, 2, 2, 1])
    assert p.locator("#score").inner_text() == "3"
    p.locator("#undo").tap()
    assert p.locator("#score").inner_text() == "1"
    p.locator("#retry").tap()
    assert p.locator("#score").inner_text() == "0"
    p.locator("#lang").tap()
    assert p.locator("#lang").inner_text() == "EN"
    p.locator("#help").tap()
    assert p.locator("#heading").inner_text() == "Как играть"
    p.keyboard.press("Escape")
    assert not p.locator("#sheet").is_visible()
    for table in [1, 2, 3]:
        assert p.evaluate("shift") == table
        for recipe in best_path(p.evaluate("recipes")):
            if table == 1:
                for n in recipe:
                    p.locator(".flavor").nth(n).tap()
            else:
                press(p, recipe)
        assert p.locator("#score").inner_text() == str(table * 5)
        p.clock.fast_forward(1800)
    assert p.locator("#sheet").is_visible()
    assert p.locator("#heading").inner_text() == "Идеальная смена!"
    p.locator("#other").tap()
    assert p.locator("#clock").is_visible()
    p.clock.fast_forward(3100)
    p.keyboard.press("Escape")
    assert p.locator("#sheet").is_visible(), "Escape must leave the pause dialog open"
    paused = p.locator("#clock").inner_text()
    p.clock.fast_forward(7100)
    assert p.locator("#clock").inner_text() == paused
    p.keyboard.press("Escape")
    assert not p.locator("#sheet").is_visible()
    p.clock.fast_forward(1300)
    assert p.locator("#clock").inner_text() != paused
    p.locator("#pause").tap()
    value = p.locator("#clock").inner_text()
    p.clock.fast_forward(5000)
    assert value == p.locator("#clock").inner_text()
    p.locator("#resume").tap()
    for recipe in best_path(p.evaluate("recipes")):
        press(p, recipe)
    p.clock.fast_forward(1200)
    assert p.locator("#score").inner_text() == "5"
    assert p.evaluate("shift") == 2
    press(p, best_path(p.evaluate("recipes"))[0])
    p.clock.fast_forward(60000)
    assert p.locator("#score").inner_text() == "6"
    assert p.locator("#heading").inner_text() == "Время вышло!"
    p.locator("#resume").tap()
    assert p.locator("#score").inner_text() == "0"
    p.locator("#quiet").tap()
    p.locator("#other").tap()
    assert p.locator("#tabno").is_visible()
    p.locator("#lang").tap()


def test():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        p = b.new_page(locale="en-US", offline=True, has_touch=True, reduced_motion="reduce")
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("request", lambda req: errors.append(req.url))
        p.clock.install()
        p.set_content(source)
        p.evaluate("document.fonts.ready")
        pairs = [
            (320, 568),
            (360, 640),
            (375, 667),
            (390, 844),
            (412, 915),
            (568, 320),
            (812, 375),
            (768, 1024),
            (1024, 768),
            (1280, 720),
            (1920, 1080),
        ]
        for w, h in pairs:
            check_layout(p, w, h)
        print("Layout OK", pairs, flush=True)
        p.set_viewport_size({"width": 844, "height": 390})
        for title in ("How to play", "Как играть"):
            p.keyboard.press("Escape")
            assert p.locator("#sheet").is_visible()
            p.keyboard.press("Escape")
            assert not p.locator("#sheet").is_visible()
            p.locator("#help").tap()
            assert p.locator("#heading").inner_text() == title
            assert p.evaluate("document.activeElement.id") == "heading"
            assert p.locator("#sheet").evaluate("s=>s.scrollTop") == 0
            p.keyboard.press("Tab")
            assert p.evaluate("document.activeElement.id") == "resume"
            p.keyboard.press("Enter")
            p.locator("#lang").tap()
        p.set_viewport_size({"width": 375, "height": 667})
        verify_play(p)
        for batch in p.evaluate("Array.from({length:100},()=>{shift=3;setTable();return recipes})"):
            best_path(batch)
        assert not errors, errors
        print(
            "PASS · 15 stars, touch, keyboard, Russian, hints, undo, retries, timed shift, pause, restart, 100 unique-solution boards, no network or page errors"
        )
        b.close()


if __name__ == "__main__":
    test()
