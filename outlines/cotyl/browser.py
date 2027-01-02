"""Set the same seed packet in both approved exports. Inspect the failed and accepted revisions."""

import sys
from base64 import b64encode
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent / "packet"


def packet(project):
    def url(mime, path):
        return f"data:{mime};base64,{b64encode(path.read_bytes()).decode()}"

    page = (HERE / "packet.html").read_text()
    page = page.replace("../Cotyl.ttf", url("font/ttf", project / "Cotyl.ttf"))
    for image in ["Moon.svg", "Ember.svg", "grain.svg"]:
        page = page.replace(image, url("image/svg+xml", HERE / image))
    path = project / "Exchange.html"
    path.write_text(page)
    precise = project / "Precise.html"
    precise.write_text(page.replace("optimizeLegibility", "geometricPrecision"))
    return path, precise


def check_font(page):
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    doc = session.send("DOM.getDocument")["root"]["nodeId"]
    nodes = session.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "main *"})[
        "nodeIds"
    ]
    count = 0
    for node in nodes:
        for font in session.send("CSS.getPlatformFontsForNode", {"nodeId": node})[
            "fonts"
        ]:
            assert font["isCustomFont"] and font["familyName"] == "Cotyl", font
            count += font["glyphCount"]
    assert count > 300, count
    session.detach()


def layout(page, path):
    page.goto(path.as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate(
        "document.documentElement.scrollWidth<=innerWidth && Array.from(document.images).every(i=>i.naturalWidth)"
    )
    check_font(page)
    boxes = page.evaluate("""() => {
      const all=s=>Array.from(document.querySelectorAll(s));
      function bounds(e){
        const range=new Range();
        range.selectNodeContents(e);
        const {x,y,width,height}=range.getBoundingClientRect();
        return [e.innerText,x,y,width,height];
      }
      for(const sel of ['td:first-child','td:last-child']){
        const cells=all(sel).map(bounds);
        if(cells.length!==6||new Set(cells.map(c=>c[3])).size!==1)throw Error('Figure columns');
      }
      return all('article,div,span,td,th').map(e=>{
        if(e.clientWidth&&e.scrollWidth>e.clientWidth+1)throw Error('Overflow '+e.innerText);
        return bounds(e);
      });
    }""")
    return boxes


def revision(page, root, rejected):
    path = root / ("Early.html" if rejected else "Revision.html")
    page.goto(path.as_uri())
    assert page.locator("#status").inner_text() == (
        "Review needed" if rejected else "Matches plan"
    )
    assert page.locator("#list button").count() == (25 if rejected else 53)
    page.locator("#find").fill("U+0048")
    assert page.locator("#item").inner_text() == "H"
    assert ("Ink right" in page.locator("#metrics").inner_text()) == rejected
    page.locator("#draw").click()
    assert page.locator("#zoom").input_value() == "4"
    for mode in ("1", "0", "2"):
        page.locator(f'#modes button[value="{mode}"]').click()
        assert page.locator("#draw .layer").count() == (2 if mode == "2" else 1)
    page.locator("#scope").select_option("all")
    assert page.locator("#list button").count() == 164
    page.locator("#find").fill("U+0030")
    assert page.locator("#item").inner_text() == "0"
    paths = page.locator("#draw .layer").evaluate_all(
        "a=>a.map(n=>n.querySelector('path').getAttribute('d'))"
    )
    assert paths[0] == paths[1] and paths[0]
    page.locator("#scope").select_option("ink")
    assert page.locator("#list button").count() > 100
    page.locator("#find").fill("Люпин")
    assert page.locator("#item").inner_text() == "Lupin — Люпин"
    assert page.locator("#reading svg").count() == 2
    page.locator("#find").fill("0123456789")
    assert page.locator("#list button").count() == 1  # № changed, figures stayed
    page.locator("#scope").select_option("samples")
    assert page.locator("#list button").count() == 245
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def main(root):
    files = [packet(root / name) for name in ("Initial", "Recipient")]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in [390, 928, 1260]:
            page = browser.new_page(
                viewport={"width": width, "height": 850}, offline=True
            )
            errors = []
            page.on("pageerror", lambda e, log=errors: log.append(str(e)))
            # First preserve the creator's CSS and check for reflow. Font hinting
            # can round advances differently even when every nominal width agrees.
            before, after = [layout(page, file) for file, _ in files]
            assert len(before) == len(after) == 71
            assert all(
                a[::2] == b[::2] for a, b in zip(before, after, strict=True)
            )  # text, y and height
            drift = max(abs(a[3] - b[3]) for a, b in zip(before, after, strict=True))
            assert drift <= 3, drift
            print(
                width,
                sum(a != b for a, b in zip(before, after, strict=True)),
                "blocks moved, max width delta",
                drift,
            )
            # The alternative keeps subpixel metrics in this Chromium build.
            before, after = [layout(page, file) for _, file in files]
            assert before == after
            page.screenshot(path=root / f"Revised-{width}.png", full_page=True)
            for rejected in [True, False]:
                revision(page, root, rejected)
            assert not errors, errors
            print(
                width,
                len(before),
                "identical blocks with geometricPrecision, both proofs checked",
            )
            page.close()
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
