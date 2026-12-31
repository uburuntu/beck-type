"""Check visible controls and the board in desktop and touch layouts."""

from pathlib import Path
import argparse
import shutil
from playwright.sync_api import sync_playwright

SIZES = [
    (320, 568),
    (360, 640),
    (390, 844),
    (430, 932),
    (568, 320),
    (640, 360),
    (844, 390),
    (932, 430),
    (768, 1024),
    (1024, 768),
    (720, 720),
    (900, 900),
    (1366, 768),
    (1440, 900),
    (1920, 1080),
]


def check(source, destination):
    issues = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(
            viewport=dict(width=390, height=844),
            has_touch=True,
            offline=True,
            reduced_motion="reduce",
        )
        page.on("pageerror", lambda e: issues.append(str(e)))
        page.set_content(source)
        page.evaluate("document.fonts.ready")
        for label, cmd in [
            ("title", """document.querySelector('[data-language="ru"]').click()"""),
            ("map", """document.querySelector('#home [data-action="map"]').click()"""),
            ("level", """document.querySelector('#board0').click()"""),
        ]:
            page.evaluate(cmd)
            for w, h in SIZES:
                page.set_viewport_size(dict(width=w, height=h))
                result = page.evaluate("""() => {
                  let errors=[]
                  const items=[...document.querySelectorAll('button,#board,#supply,#tip,.gauge,.brand,.headline')].filter(el=>el.offsetParent||el.id==='board'&&el.getBoundingClientRect().width>0)
                  for(const node of items){
                    const {x,y,width,height}=node.getBoundingClientRect()
                    if(x<-.5||y<-.5||x+width>innerWidth+.5||y+height>innerHeight+.5)
                      errors.push([node.id||node.className,x,y,width,height])
                    if(node.tagName==='BUTTON'&&document.elementFromPoint(x+width/2,y+height/2)?.closest('button')!==node) errors.push('Covered '+node.outerHTML.slice(0,65))
                  }
                  return errors
                }""")
                if result:
                    issues.append((label, w, h, result))
                if destination and (w, h) in [(320, 568), (844, 390), (768, 1024)]:
                    destination.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=destination / f"{label}-{w}.png")
        browser.close()
    if issues:
        for item in issues:
            print(item)
        raise ValueError("layout issues")
    print("Checked three screens across", len(SIZES), "viewport sizes.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", type=Path)
    ap.add_argument("--screenshots", type=Path)
    if not __debug__:
        ap.error("Use a Python interpreter with assertions enabled")
    args = ap.parse_args()
    check(args.html.read_text(encoding="utf8"), args.screenshots)
