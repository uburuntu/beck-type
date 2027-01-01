"""Exercise both cuts and languages in the actual offline register."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

EXERCISE = """async () => {
  window.scrollTo(0,0);
  const all = selector => [...document.querySelectorAll(selector)];
  const size = node => {
    const range = document.createRange();
    range.selectNodeContents(node);
    const {x,y,width,height} = range.getBoundingClientRect();
    return [x,y,width,height];
  };
  const findings = [];
  const require = (ok, detail) => { if (!ok) throw new Error(detail); };
  const dates = all('#dates button'), events = all('#events button');
  require(dates.length === 7 && events.length === 4, 'missing events');
  for (const date of dates) {
    date.click();
    for (const event of events) {
      event.click();
      const at = document.querySelector('#at').textContent;
      const height = document.querySelector('#height').textContent;
      require(date.ariaPressed === 'true' && event.ariaPressed === 'true', 'selection');
      require(event.querySelector('time').textContent === at, at);
      require(event.querySelector('.level').textContent === height, height);
      const chart = document.querySelector('#chart');
      require(chart.ariaLabel.includes(at+' '+height), 'chart alternative');
      const [h,m] = at.split(':').map(Number);
      const marker = chart.querySelector('circle[r="7"]');
      require(Math.abs(+marker.getAttribute('cx')-chart.clientWidth*(60*h+m)/1440)<.01, at);
      const lines = all('main *:not(svg *)').filter(el =>
        [...el.childNodes].some(node => node.nodeType===3 && node.textContent.trim()));
      const overflow = lines.filter(el => el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+1);
      require(!overflow.length && document.documentElement.scrollWidth<=innerWidth,
              'overflow: '+overflow.map(el => el.textContent).join(' / '));
      findings.push(lines.map(size));
    }
  }
  const axis = all('.axis span');
  require(new Set(axis.map(el=>size(el)[2])).size===1, 'axis figures');
  // Hold the time and level constant in the same slot while changing days.
  for (const sel of ['time','.level']) {
    const lines = all('#events '+sel);
    const widths = new Set();
    for (const date of dates) {
      date.click();
      lines.forEach(el=>widths.add(size(el)[2]));
    }
    require(widths.size===1, sel+' figures '+[...widths]);
  }
  return findings;
}"""


def check_fonts(page):
    session = page.context.new_cdp_session(page)
    session.send("DOM.enable")
    session.send("CSS.enable")
    root = session.send("DOM.getDocument")["root"]["nodeId"]
    query = session.send(
        "DOM.querySelectorAll", {"nodeId": root, "selector": "main *:not(svg *)"}
    )
    seen = 0
    for node in query["nodeIds"]:
        result = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})
        for font in result["fonts"]:
            assert font["isCustomFont"] and font["familyName"] == "Shoal", font
            seen += font["glyphCount"]
    assert seen > 175, seen
    session.detach()


def examine(browser, html):
    page = browser.new_page(offline=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.on(
        "request",
        lambda request: (
            errors.append(request.url) if request.url.startswith("http") else None
        ),
    )
    page.goto(html.resolve().as_uri())
    for width in [320, 360, 621, 768, 1100]:
        page.set_viewport_size({"width": width, "height": 900})
        for lang in ["en", "ru"]:
            page.locator(f'[data-lang="{lang}"]').click()
            versions = []
            for i, cut in enumerate(["First", "Second"]):
                page.locator("#cut button").nth(i).click()
                page.evaluate("document.fonts.ready")
                assert page.evaluate(
                    "getComputedStyle(document.body).fontFamily"
                ).startswith(cut)
                samples = page.evaluate(EXERCISE)
                if width == 320:
                    check_fonts(page)
                image = page.locator(".example").screenshot()
                versions.append((samples, image))
            assert versions[0][0] == versions[1][0], (width, lang, "layout moved")
            assert versions[0][1] != versions[1][1], (width, lang, "no visible redraw")
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as runner:
        chromium = runner.chromium.launch()
        examine(chromium, Path(sys.argv[1]) / "register.html")
        chromium.close()
    print(
        "Shoal register passed 560 reading states and 10 visible revision comparisons"
    )
