"""Use the returned font on a recipe. Catch broken measures and unit wraps."""

import base64
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
LAYOUT = r"""() => {
  const amounts = [...document.querySelectorAll('.amount')];
  const right = amounts.map(n=>n.getBoundingClientRect().right);
  const joined = [...document.querySelectorAll(".duration")].map(n=>{
      if (!n.textContent.includes("\u00a0")) throw new Error("missing space");
      return n.getClientRects().length;
  });
  return [right, joined, amounts[0].textContent.trim(), document.documentElement.scrollWidth];
}"""
CONTROL = r"""() => {
    const box = document.createElement("div");
    box.style.cssText = "font:17px Sorrel;text-rendering:geometricPrecision;width:72px";
    document.body.append(box);
    const counts = [' ', '\u00a0','\u202f'].map(space=>{
      box.textContent = 'Add 200'+space+'ml';
      const r=new Range();
      r.setStart(box.firstChild,4);
      r.setEnd(box.firstChild,box.textContent.length);
      return r.getClientRects().length;
    });
    box.remove();
    return counts;
}"""


def fonts(page):
    client = page.context.new_cdp_session(page)
    client.send("DOM.enable")
    client.send("CSS.enable")
    doc = client.send("DOM.getDocument")["root"]["nodeId"]
    ids = client.send(
        "DOM.querySelectorAll", {"nodeId": doc, "selector": "h1,.qty,section p,button"}
    )["nodeIds"]
    assert len(ids) >= 12
    for node in ids:
        items = client.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert (
            len(items) == 1
            and items[0]["isCustomFont"]
            and items[0]["postScriptName"] == "Sorrel-Regular"
        ), items
    client.detach()


def trial(browser, file, width, dpr):
    page = browser.new_page(
        viewport={"width": width, "height": 844},
        device_scale_factor=dpr,
        is_mobile=True,
        has_touch=True,
        offline=True,
    )
    page.goto(file.as_uri())
    page.evaluate("document.fonts.ready")
    control = page.evaluate(CONTROL)
    assert control == [2, 1, 1], control
    edge = []
    for lang in ("en", "ru"):
        page.locator(f'[data-lang="{lang}"]').click()
        for n in [2, 6, 8, 4]:
            page.locator(f'[data-scale="{n}"]').click()
            right, joined, qty, actual = page.evaluate(LAYOUT)
            assert qty == str(250 * n) and actual == width
            assert joined == [1, 1], joined
            edge.extend(right)
        fonts(page)
        if width == 360:
            page.screenshot(path=file.with_name(lang + ".png"), full_page=True)
    page.close()
    assert max(edge) - min(edge) < 0.02, edge
    print(width, "px, 40 aligned amounts and 16 unbroken durations")


def main(root):
    font = base64.b64encode((root / "Returned/Sorrel.ttf").read_bytes()).decode()
    file = root / "Recipe.html"
    file.write_text((HERE / "recipe.html").read_text().replace("@@FONT@@", font))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, dpr in [(320, 1), (360, 2), (390, 1), (740, 1)]:
            trial(browser, file, width, dpr)
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
