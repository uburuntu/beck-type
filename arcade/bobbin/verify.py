"""Exercise the actual offline page. Optionally write reproducible proof images."""

from pathlib import Path
from shutil import which
import sys

from playwright.sync_api import sync_playwright

# Independent of the game's hint search. One step per turn after the start knot.
ROUTES = [
    "LLD",
    "LLDRR",
    "DLULDDR",
    "LDRDLLLUUR",
    "LDRDLLUUL",
    "LLLDDRURRDL",
    "DDDLUUULDLDDR",
    "DDDLULDLLUUURDRUR",
    "DLULLDRDLDRRURD",
    "LDLULDLDDRURDRRUU",
    "DDLUULDLULDDRDLDRRURDRU",
    "LLDRRDLDRDLLULDLUURUULD",
]


def check_routes(levels):
    """Enumerate valid paths, independent of the game's move and hint functions."""
    for i, (en, ru, shape) in enumerate(levels):
        rows = shape.split()
        assert len(set(map(len, rows))) == 1
        cells = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}
        start = (len(rows[0]) - 1, 0)
        assert cells[start] == "1"
        for word in (en, ru):
            assert sorted(c for c in cells.values() if c != "o") == list("123456789"[: len(word)])

            def routes(path, count, steps):
                if len(path) == len(cells):
                    yield steps
                    return
                x, y = path[-1]
                for key, q in zip("LRUD", [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]):
                    if q in path or q not in cells:
                        continue
                    c = cells[q]
                    if c == str(len(word)) and len(path) + 1 != len(cells):
                        continue
                    if c != "o" and word[int(c) - 1] != word[count]:
                        continue
                    yield from routes(path + [q], count + (c != "o"), steps + key)

            assert list(routes([start], 1, "")) == [ROUTES[i]], (i + 1, word)
    print("Verified a unique solution for each board in both languages.", flush=True)


def exercise(page, shots):
    def resize(width, height):
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate(
            "() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))"
        )

    def capture(name):
        if shots:
            page.screenshot(path=shots / (name + ".png"))

    def check(expr):
        assert page.evaluate("!!(" + expr + ")"), expr

    def coords(x, y):
        return page.evaluate(
            """([x,y]) => {
          const p=game.spools.find(s=>s.x===x && s.y===y);
          return [p.cx,p.cy];
        }""",
            [x, y],
        )

    click = page.click
    press = page.keyboard.press
    check_routes(page.evaluate("levels"))
    check('lang==="en" && !game')
    assert page.evaluate("""async () => {
      const faces=await document.fonts.load('42px Alder','BOBBINPLAYБОБИНАИГРАТЬ');
      return faces.length===1 && faces[0].status==='loaded';
    }""")
    check('document.querySelectorAll(".glyph").length === 0')
    capture("title-en")
    click("#play")
    check(
        'level===0 && path.length===1 && getComputedStyle(document.querySelector(".glyph")).fontFamily==="Alder"'
    )
    capture("first-en")
    page.mouse.click(*coords(0, 1))
    check('path.length===1 && $("say").textContent===copy.en.far')
    page.mouse.move(*coords(2, 0))
    page.mouse.down()
    page.mouse.move(*coords(0, 0))  # cross two spools in one pointer event
    page.mouse.move(*coords(1, 0))
    page.mouse.up()
    check("path.length===2")
    click("#undo")
    check('path.length===1 && $("undo").disabled')
    page.mouse.click(*coords(1, 0))
    check("path.length===2")
    click("#restart")
    check("path.length===1")
    press("ArrowLeft")
    press("ArrowLeft")
    press("ArrowDown")
    check('won() && !$("next").hidden')
    click("#next")
    check("level===1")
    press("ArrowDown")
    check('path.length===1 && $("say").textContent===copy.en.early')
    press("ArrowLeft")
    press("ArrowDown")
    press("ArrowLeft")
    press("ArrowUp")
    check('path.length===5 && $("say").textContent===copy.en.tangled')
    press("KeyH")
    check('suggested===path[1] && $("say").textContent===copy.en.unwind')
    page.mouse.click(*coords(1, 0))
    check("path.length===2 && suggested===null")
    press("Backspace")
    check("path.length===1")
    click("#map")
    check('dialog.open && document.querySelectorAll("#choices .done").length===1')
    press("Escape")
    check("!dialog.open && level===1")
    click("#map")
    click("#choices button:nth-child(6)")
    check("level===5")
    press("ArrowDown")
    press("ArrowDown")
    check('path.length===2 && $("say").textContent.startsWith(copy.en.order)')
    press("KeyR")
    check("path.length===1")
    click("#home")
    click("#language")
    resize(390, 844)
    check('lang==="ru" && document.title==="Бобина" && !game')
    capture("title-ru-phone")
    page.tap("#play")
    page.tap("#map")
    page.tap("#choices button:first-child")
    page.touchscreen.tap(*coords(1, 0))
    check('path.length===2 && game.word==="БОБ"')
    resize(844, 390)
    check('path.length===2 && game.word==="БОБ"')
    page.touchscreen.tap(*coords(0, 0))
    page.touchscreen.tap(*coords(0, 1))
    check("won()")
    page.tap("#home")
    print(
        "Passed font load, pointer drag, taps, rotation, undo, restart, hints and map.", flush=True
    )

    # Replay independent routes via the same key handler in both locales.
    for locale in ("ru", "en"):
        if locale == "en":
            resize(1280, 720)
            click("#language")
            click("#play")
        else:
            press("Enter")
        check('level===0 && lang==="' + locale + '"')
        for i, route in enumerate(ROUTES):
            if locale == "ru" and i == 5:
                capture("play-ru-landscape")
            if locale == "ru" and i == 11:
                resize(390, 844)
            split = 12 if i in (8, 11) else 0
            for prefix in (route[:split], route[split:]):
                if not prefix:
                    continue
                result = page.evaluate(
                    """turns => {
                  for(const move of turns) {
                    const key = 'Arrow'+({L:'Left',R:'Right',U:'Up',D:'Down'})[move];
                    document.body.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true}));
                  }
                  return [level,path.length];
                }""",
                    prefix,
                )
                assert result == [i, 1 + (split if prefix == route[:split] else len(route))], (
                    locale, i, prefix, result
                )
                if prefix == route[:split]:
                    if i == 8 and locale == "en":
                        capture("play-en")
                    if i == 11 and locale == "ru":
                        capture("play-ru-phone")
            check(
                'won() && path.at(-1)===game.finish && game.word===path.map(s=>s.letter).join("")'
            )
            if i == 11:
                check('$("say").textContent===message("victory")')
                if locale == "en":
                    capture("final-en")
            press("Enter")
            check("level===" + str((i + 1) % len(ROUTES)) + " && path.length===1")
        check("level===0 && path.length===1 && done.length===levels.length")
        press("Escape")
        check("!game")
        print("Passed all routes and replay in", locale, flush=True)

    # Reproduce a fast transition without a repaint between activation and
    # the next key. A hidden Play button used to restart level one here.
    assert page.evaluate("""() => {
        $("play").focus();
        $("play").click();
        if (document.activeElement !== game.start.el) return false;
        for (const key of ["ArrowLeft", "ArrowLeft", "ArrowDown"]) {
            document.activeElement.dispatchEvent(new KeyboardEvent("keydown", {key,bubbles:true}));
            if (document.activeElement !== path.at(-1).el) return false;
        }
        const enter = new KeyboardEvent("keydown",{key:"Enter",bubbles:true,cancelable:true});
        document.activeElement.dispatchEvent(enter);
        return enter.defaultPrevented && level===1 && document.activeElement===game.start.el;
    }""")
    press("Escape")
    check('!game && document.activeElement===$("play")')

    # Boundaries for small screens. Use actual rendered hit areas.
    for w, h in [
        (320, 568),
        (480, 320),
        (568, 320),
        (390, 844),
        (844, 390),
        (768, 1024),
        (1024, 768),
        (1600, 900),
    ]:
        resize(w, h)
        stats = page.evaluate("""() => {
          play(levels.length-1);
          const buttons = [...document.querySelectorAll('#tools button, #pins button')];
          const ok = buttons.every(b => {
            const {left,top,width,height,right,bottom} = b.getBoundingClientRect();
            return left>=0 && top>=0 && right<=innerWidth && bottom<=innerHeight
                && b.contains(document.elementFromPoint(left+width/2,top+height/2));
          });
          return [ok,view.size];
        }""")
        assert stats[0] and stats[1] >= 42, (w, h, stats)
    check("document.getAnimations().length===0")
    page.emulate_media(reduced_motion="no-preference")
    check("document.getAnimations().length>0")
    print("Passed layout at eight viewport sizes and checked both motion settings.", flush=True)


def verify(html, shots=None):
    if shots:
        shots.mkdir(exist_ok=True, parents=True)
    errors, requests = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=which("chromium"), headless=True)
        page = browser.new_page(
            offline=True,
            has_touch=True,
            viewport=dict(width=1280, height=720),
            reduced_motion="reduce",
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: requests.append(req.url))
        page.set_content(html.read_text(encoding="utf-8"))
        exercise(page, shots)
        assert not errors, errors
        assert not requests, requests
        browser.close()
    print("No page errors or network requests.")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python3 verify.py SCREEN.html [PROOF-DIR]")
    verify(*map(Path, sys.argv[1:]))
