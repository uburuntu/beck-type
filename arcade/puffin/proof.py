"""Offline checks with a system Python that has playwright. No server or network."""

import json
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
checks = json.loads((base / "verified.json").read_text())
chars = set(checks["chars"])
source = (base / "index.html").read_text()
assert notice.strip() in source
notes, errors = [], []
with sync_playwright() as b:
    chromium = os.environ.get("CHROMIUM", shutil.which("chromium"))
    browser = b.chromium.launch(executable_path=chromium)
    page = browser.new_page(
        viewport={"width": 1440, "height": 942}, reduced_motion="reduce", offline=True
    )
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append("External request " + r.url[:96])
            if not r.url.startswith("data:")
            else None
        ),
    )
    page.set_content(source)
    page.evaluate("document.fonts.ready")
    assert page.evaluate(
        "Array.from(document.fonts).some(f=>f.family==='Pocket'&&f.status==='loaded')"
    )
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    doc = session.send("DOM.getDocument")["root"]["nodeId"]

    def fonts():
        ids = session.send(
            "DOM.querySelectorAll", {"nodeId": doc, "selector": "#request,#count,.name"}
        )["nodeIds"]
        assert len(ids) == 5
        for node in ids:
            selected = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert selected and all(
                f["isCustomFont"] and f["familyName"] == "Puffin Pocket" for f in selected
            ), selected

    def get(selector):
        return page.locator(selector).text_content()

    def validate():
        fonts()
        texts = page.locator("svg text").all_text_contents()
        assert not set("".join(texts)) - chars, texts
        frames = page.evaluate("""() => [...document.querySelectorAll('.tag,#headline,#order,#tally,#language')].map(el=>{
          const b=el.getBoundingClientRect();
          return [el.id,b.left,b.top,innerWidth-b.right,innerHeight-b.bottom];
        })""")
        for part in frames:
            assert min(part[1:]) > -1, part
        widths = page.evaluate(
            """() => [...document.querySelectorAll('.name')].map(el=>el.getComputedTextLength())"""
        )
        assert max(widths) < 310, widths
        notes.append(
            {
                "line": get("#request"),
                "labels": page.locator(".name").all_text_contents(),
                "widths": widths,
                "viewport": page.viewport_size,
            }
        )

    def snap(label, w=1440, h=942):
        page.set_viewport_size({"width": w, "height": h})
        page.mouse.move(0, 0)
        page.evaluate(
            "()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))"
        )
        validate()
        page.screenshot(path=out / (label + ".png"), animations="disabled")

    snap("shop")
    assert get("#request") == "A gift for Пёрышко!"
    page.locator("#language").click()
    assert get("#request") == "Пёрышко ждёт!"
    snap("phone", 390, 844)
    snap("ru", 1366, 768)
    snap("tablet", 768, 1024)
    snap("compact", 320, 568)
    page.locator("#dragon").click()
    assert get("#count") == "0 / 5"
    page.wait_for_function("()=>!document.querySelector('.wrong')")
    page.locator("#language").press("Enter")
    assert get("#request") == "A gift for Пёрышко!"
    page.set_viewport_size({"width": 1152, "height": 754})
    for group in range(2):
        for n in range(5):
            validate()
            target = next(
                i
                for i, v in enumerate(page.locator(".name").all_text_contents())
                if v in get("#request")
            )
            button = page.locator(".toy").nth(target)
            if n % 2:
                button.press("Space")
            else:
                button.click()
            assert get("#count") == str(n + 1) + " / 5"
            if n == 0 and group == 0:
                page.mouse.move(0, 0)
                page.screenshot(path=out / "parcel.png")
            if n == 4:
                page.wait_for_selector('#win[visibility="visible"]')
                validate()
                assert get("#cheer") == ("All packed!" if group == 0 else "Всё готово!")
                if group:
                    page.screenshot(path=out / "complete.png")
                page.locator("#again").press("Enter")
                assert get("#count") == "0 / 5"
            else:
                page.wait_for_function("()=>!document.querySelector('.packed')")
        page.locator("#language").click()
        if group == 0:
            page.set_viewport_size({"width": 390, "height": 844})
    assert not errors, errors
    assert get("#title") == "Puffin Pocket"
    report = dict(
        chromium=browser.version,
        network="offline",
        font=checks["sha256"],
        rounds=10,
        errors=errors,
        checks=notes,
    )
    (out / "playtest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    browser.close()
    print("Checked both languages, 10 rounds, keyboard, pointer, retry and replay.")
