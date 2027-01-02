"""Exercise the archive under actual CSS and print each language."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

# Include the line fragments and positions of each word, not only the
# container sizes. The paragraph can wrap differently inside a fixed box.
LAYOUT = r"""async ([revision,kind,weight])=>{
    const select=(what,value)=>{
      const node=document.querySelector(what);
      node.value=value;
      node.dispatchEvent(new Event(what==="#weight"?"input":"change"));
    }
    select("#version",revision);
    select("#kind",kind);
    select("#weight",weight);
    const card=document.querySelector('article:not([hidden])');
    card.getBoundingClientRect();
    await document.fonts.ready;
    const box=n=>[n.x,n.y,n.width,n.height];
    const lines=[];
    for(const el of card.querySelectorAll('h1,.story,.folio,dd,dt,figcaption span')){
      if(el.scrollWidth>el.clientWidth+1)throw new Error("overflow "+el.textContent);
      lines.push(box(el.getBoundingClientRect()));
      const run=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      for(let n=run.nextNode();n;n=run.nextNode()){
        for(const m of n.textContent.matchAll(/\S+/gu)){
          const r=new Range();
          r.setStart(n,m.index);r.setEnd(n,m.index+m[0].length);
          lines.push(...[...r.getClientRects()].map(box));
        }
      }
    }
    if(document.documentElement.scrollWidth>innerWidth)throw new Error('page overflow');
    return lines;
}"""


def probe(page, expected):
    page.evaluate(
        "() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))"
    )
    client = page.context.new_cdp_session(page)
    client.send("DOM.enable")
    client.send("CSS.enable")
    doc = client.send("DOM.getDocument")["root"]["nodeId"]
    selectors = ["h1", ".story", ".folio", "dd"]
    target = ",".join("article:not([hidden]) " + s for s in selectors)
    ids = client.send("DOM.querySelectorAll", {"nodeId": doc, "selector": target})[
        "nodeIds"
    ]
    assert len(ids) == 7
    names = set()
    for node in ids:
        fonts = client.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert fonts and all(f["isCustomFont"] for f in fonts), fonts
        names.update(f["postScriptName"] for f in fonts)
    assert names == {"Selvedge-" + n for n in expected}, names
    client.detach()


def inspect(page):
    page.locator("details").evaluate("n=>n.open=true")
    for kind, weights in [
        ("Static", [400, 500, 600, 700]),
        ("Variable", [400, 475, 500, 550, 600, 625, 700]),
    ]:
        for w in weights:
            revisions = (
                ["Flare", "Shuttle"]
                if kind == "Static"
                else ["Flare", "Shuttle", "Short"]
            )
            baseline = None
            for version in revisions:
                rows = page.evaluate(LAYOUT, [version, kind, w])
                if baseline is None:
                    baseline = rows
                assert rows == baseline, (
                    version,
                    kind,
                    w,
                    next(((x, y) for x, y in zip(rows, baseline) if x != y), None),
                )
                if w == 500:
                    probe(
                        page,
                        ["Regular", "Medium", "Semibold"]
                        if kind == "Static"
                        else ["Regular"]
                        if version == "Short"
                        else ["Variable"],
                    )
    page.evaluate(LAYOUT, ["Shuttle", "Static", 500])
    page.locator("details").evaluate("n=>n.open=false")


def visit(browser, root, width):
    page = browser.new_page(offline=True, viewport={"width": width, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((root / "Catalogue.html").as_uri())
    for lang in page.locator("#lang button").evaluate_all(
        "buttons=>buttons.map(b=>b.value)"
    ):
        page.locator(f"#lang button[value={lang}]").click()
        for i in range(3):
            page.locator("nav button").nth(i).click()
            card = page.locator("article").nth(i)
            assert card.is_visible()
            inspect(page)
            if i == 0:
                page.evaluate("scrollTo(0,0)")
                page.screenshot(path=root / f"{lang}-{width}.png", full_page=True)
                button = card.locator(".fabric")
                button.click()
                assert button.get_attribute("aria-pressed") == "true"
                button.click()
            flip = card.locator("figcaption button")
            before = card.locator("img").evaluate("n=>n.src.slice(-128)")
            flip.click()
            assert before != card.locator("img").evaluate("n=>n.src.slice(-128)")
            flip.click()
        if width == 1280:
            page.emulate_media(media="print")
            page.evaluate(
                "async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))}"
            )
            assert page.locator("article:visible").count() == 3
            assert not page.locator("figcaption:visible").count()
            assert page.evaluate("""()=>[...document.querySelectorAll('article')].every(a=>
                a.querySelector(".entry").getBoundingClientRect().bottom < a.querySelector(".colophon").getBoundingClientRect().top)""")
            page.pdf(
                path=root / f"Catalogue-{lang}.pdf",
                prefer_css_page_size=True,
                print_background=True,
            )
            page.emulate_media(media="screen")
        print(width, lang, "all three weaves and versions checked", flush=True)
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in [360, 1280]:
            visit(browser, Path(sys.argv[1]).resolve(), width)
        browser.close()
