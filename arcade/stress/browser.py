"""Play the Port Picnic specimen offline and measure Russian stress marks in Chromium."""

import argparse
from base64 import b64encode
from html import escape
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
NAMES = ["Оле́г", "Мари́я", "И́ра", "Пётр"]
VOWELS = "АЕИОУЫЭЮЯаеиоуыэюя"


def render(args, notice):
    html = (HERE / "station.html").read_text(encoding="utf-8")
    for label, path in [("BEFORE", args.before), ("AFTER", args.after), ("WEB", args.web)]:
        html = html.replace("{{" + label + "}}", b64encode(path.read_bytes()).decode())
    scene = (HERE / "train.js").read_text(encoding="utf-8")
    return html.replace("{{SCENE}}", scene).replace("{{NOTICE}}", escape(notice))


def single_face(tab):
    """Check both the visible labels and a temporary strip of all measured pairs."""
    tab.evaluate(
        """vowels => {
      for (const family of ["Old","New","Kit"]) {
        const strip = document.createElement("div")
        strip.className = "probe"
        strip.style.font = "16px " + family
        strip.textContent = [...vowels].map(c => c + "\u0301г").join(" ")
        document.body.append(strip)
      }
    }""",
        VOWELS,
    )
    session = tab.context.new_cdp_session(tab)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    selector = ".before,.after,output,.stub,.probe"
    nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": selector})
    assert len(nodes["nodeIds"]) == 2 * len(NAMES) + 2 + 3
    for node in nodes["nodeIds"]:
        fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"], fonts
    session.detach()
    tab.locator(".probe").evaluate_all("nodes => nodes.forEach(node => node.remove())")


def check_ink(tab):
    """Compare each marked name fragment against its unmarked rendering."""
    probes = tab.evaluate(
        """vowels => {
      const canvas = document.createElement("canvas")
      canvas.width = 192
      canvas.height = 120
      const ctx = canvas.getContext("2d", {willReadFrequently:true})
      function ink(s) {
        ctx.clearRect(0,0,192,120)
        ctx.fillText(s,8,100)
        return ctx.getImageData(0,0,192,120).data
      }
      const samples = {Old:[], New:[], Kit:[]}
      for (const family of Object.keys(samples)) {
        for (const size of [16,18,32,64,96]) {
          ctx.font = size + "px " + family
          for (const c of vowels) {
            const base = ink(c+"г"), marked = ink(c+"\u0301г")
            const width = ctx.measureText(c).width
            if (width !== ctx.measureText(c+"\u0301").width) throw Error("Advance changed")
            let left=192, right=0, bottom=0, top=120
            for (let i=3; i<marked.length; i+=4) {
              const x = (i>>2)%192-8, y = Math.floor(i/768)
              if (base[i]>8) top=Math.min(top,y)
              if (marked[i]-base[i]<=8) continue
              left=Math.min(left,x)
              right=Math.max(right,x+1)
              bottom=Math.max(bottom,y+1)
            }
            samples[family].push({c,size,left,right,width,bottom,top})
          }
        }
      }
      return samples
    }""",
        VOWELS,
    )
    for family, rows in probes.items():
        assert len(rows) == 90
        for r in rows:
            assert r["left"] < r["right"], (family, "no added ink", r)
            if family == "Old":
                # The inherited accent starts beyond the base, even at 16 px.
                assert r["left"] >= r["width"] - 0.5, (family, r)
            else:
                assert 0 <= r["left"] and r["right"] <= r["width"], (family, "off base", r)
                assert r["bottom"] <= r["top"], (family, "too low", r)
    assert probes["New"] == probes["Kit"], "TTF and WOFF2 bounds differ"


def exercise(browser, source, notice, touch):
    width, height = (390, 844) if touch else (1120, 768)
    tab = browser.new_page(
        viewport={"width": width, "height": height}, is_mobile=touch, has_touch=touch, offline=True
    )
    errors = []
    tab.on("pageerror", lambda e: errors.append(str(e)))
    tab.on("request", lambda r: errors.append(r.url[:80]))
    tab.set_content(source)
    tab.evaluate("document.fonts.ready")
    assert tab.locator(".before").all_text_contents() == NAMES
    assert tab.locator(".after").all_text_contents() == NAMES
    assert tab.evaluate("""() => [...document.querySelectorAll("button")].every(row => {
      const [,a,b] = row.children
      return row.offsetHeight >= 44 && a.offsetWidth >= a.scrollWidth && b.offsetWidth >= b.scrollWidth
        && getComputedStyle(a).fontFamily === "Old" && getComputedStyle(b).fontFamily === "New"
    }) && getComputedStyle(document.querySelector("output")).fontFamily === "Kit" """)
    assert tab.locator("output").text_content() == NAMES[0]
    if touch:
        tab.locator("button").nth(1).tap()
        assert tab.locator("output").text_content() == NAMES[1]
    single_face(tab)
    assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert tab.evaluate("document.documentElement.scrollHeight <= innerHeight")
    screenshot = tab.screenshot()
    if not touch:
        check_ink(tab)
    for i in [2, 3, 0] if touch else [1, 2, 3, 0]:
        if touch:
            tab.locator("button").nth(i).tap()
        else:
            tab.keyboard.press("ArrowDown")
        assert tab.locator("output").text_content() == NAMES[i]
        assert tab.locator("mark").text_content() == ["ЛЕГ", "РИ", "И", "ПЁТР"][i]
    summary = tab.locator("summary")
    if touch:
        summary.tap()
    else:
        summary.click()
    # The native details toggle event is queued after the click.
    tab.locator("pre").wait_for(state="visible")
    assert tab.locator("pre").text_content() == notice
    assert not errors, errors
    tab.close()
    return screenshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("before", "after", "web"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--save", type=Path, help="Write an offline HTML review and two PNGs")
    args = parser.parse_args()
    notice = (args.before.parent / "OFL.txt").read_text(encoding="utf-8")
    source = render(args, notice)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        desktop = exercise(browser, source, notice, touch=False)
        phone = exercise(browser, source, notice, touch=True)
        print(f"Chromium {browser.version} passed the passenger list and 90 probes per font.")
        browser.close()
    if args.save:
        args.save.mkdir(parents=True, exist_ok=True)
        (args.save / "index.html").write_text(source, encoding="utf-8")
        (args.save / "desktop.png").write_bytes(desktop)
        (args.save / "phone.png").write_bytes(phone)
