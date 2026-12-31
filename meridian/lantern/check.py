"""Exercise two local Lantern Bay kits in Chromium. No network or live server."""

import argparse
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ORIGIN = "https://lantern.invalid/"
NAMES = ["Łucja", "Sébastien", "Ірина", "Мія", "Åke", "Але\u0308на"]
EXTRAS = ["Žofie", "Şahin", "Ґанок", "Әлия", "Илья", "Алёна", "Але\u0308на", "€$£₴₽", "↑↓←→↔↕↖↗↘↙"]

GEOMETRY = """() => {
  const chart = document.querySelector(".chart").getBoundingClientRect();
  const marks = [...document.querySelectorAll(".pin, .pin > span, .north")];
  const boxes = marks.map(e => e.getBoundingClientRect());
  const problems = [];
  for (const [i, b] of boxes.entries()) {
    if (b.left < chart.left || b.right > chart.right ||
        b.top < chart.top || b.bottom > chart.bottom)
      problems.push("Outside map: " + marks[i].innerText);
    for (const [j, c] of boxes.entries()) {
      if (i < j && b.left < c.right && b.right > c.left && b.top < c.bottom && b.bottom > c.top)
        problems.push("Overlap: " + marks[i].innerText + " / " + marks[j].innerText);
    }
  }
  if (document.documentElement.scrollWidth > innerWidth) problems.push("Horizontal overflow");
  const stable = [...marks, ...document.querySelectorAll(".coords, li, li b, input")];
  return {problems, boxes: stable.map(e => {
    const {x,y,width,height} = e.getBoundingClientRect();
    return [x,y,width,height];
  })};
}"""


def check_view(browser, kit, revised, width, save):
    page = browser.new_page(viewport={"width": width, "height": 800})
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    # Only these exact on-disk resources can be fulfilled, even if the page is edited.
    assets = {ORIGIN + f: kit / f for f in ("index.html", "chart.css", "font.css", "font.woff2")}
    responses = []

    def serve(route):
        path = assets.get(route.request.url)
        if path:
            route.fulfill(path=path)
        else:
            route.abort()

    page.route("**/*", serve)
    page.on("response", lambda response: responses.append(response))
    page.goto(ORIGIN + "index.html")
    page.evaluate("document.fonts.ready")
    assert page.locator("li b").all_text_contents() == NAMES
    assert page.locator(".coords").inner_text() == "60°00′ N · 020°08′ E"
    layout = page.evaluate(GEOMETRY)
    assert not layout["problems"], (width, layout["problems"])
    root = session.send("DOM.getDocument")["root"]["nodeId"]

    def check_fonts(selector, count, custom=True):
        ids = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": selector})["nodeIds"]
        assert len(ids) == count, (selector, ids)
        families = set()
        for node in ids:
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            families.update(f["familyName"] for f in fonts)
            assert fonts and all(
                f["glyphCount"] > 0 and f["isCustomFont"] == custom
                and (not custom or f["familyName"] == "JetBrains Mono")
                for f in fonts
            ), (kit, width, selector, fonts)
        return ", ".join(sorted(families))

    check_fonts(".pin, .pin > span, .pin [lang=ru], li [lang=en], li [lang=ru], li b", 36)
    check_fonts(".folio, h1, .north, figcaption, h2, .fare, label, input, footer", 9)
    greek = check_fonts("li [lang=el]", 6, custom=revised)
    if save and width in (1280, 360):
        image = "desktop.png" if width == 1280 else "phone.png"
        page.screenshot(path=save / (image if revised else "initial-" + image), full_page=True)

    coords = page.locator(".coords")
    slashed = coords.screenshot()
    coords.evaluate('e => e.style.fontFeatureSettings = \'"zero" 0\'')
    assert slashed != coords.screenshot(), "Disabling slashed zero had no effect"
    field = page.locator("input")
    for sample in [*EXTRAS, "ΡΟΛΟΪ", "王"]:
        field.fill(sample)
        page.evaluate("document.fonts.ready")
        check_fonts("input", 1, custom=sample != "王" and (sample != "ΡΟΛΟΪ" or revised))

    assert sorted(r.url for r in responses) == sorted(assets)
    for response in responses:
        assert response.ok and response.body() == assets[response.url].read_bytes(), response.url
    page.close()
    return layout["boxes"], slashed, greek


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("initial", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("--save", type=Path, metavar="DIR", help="write both editions at 1280 and 360 px")
    args = parser.parse_args()
    for kit in (args.initial, args.revised):
        for name in ("index.html", "chart.css"):
            assert (kit / name).read_bytes() == (HERE / name).read_bytes(), f"Changed {kit / name}"
        size = (kit / "font.woff2").stat().st_size
        assert size < 35_000, (kit, size)
        print(f"{kit} · {size:,} WOFF2 bytes")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version)
        for width in (1280, 360, 320):
            before = check_view(browser, args.initial, False, width, args.save)
            after = check_view(browser, args.revised, True, width, args.save)
            assert before[0] == after[0], f"Layout shifted at {width} px"
            assert before[1] == after[1], f"Coordinates changed at {width} px"
            print(f"{width}px · Greek {before[2]} → {after[2]} · names, map and slashed zeros intact")
        browser.close()


if __name__ == "__main__":
    main()
