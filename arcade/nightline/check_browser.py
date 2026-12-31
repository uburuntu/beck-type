"""Open a built page with set_content and verify the private demo in offline Chromium."""

import argparse
import base64
import json
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright


FONT_CHECK = r"""
async ({first, current}) => {
  const require = (ok, message) => { if (!ok) throw new Error(message); };
  await document.fonts.ready;
  require([...document.fonts].every(f => f.status === 'loaded') && document.fonts.size === 2,
          "Both embedded faces must load");
  const canvas = document.createElement('canvas');
  canvas.width = 88;
  canvas.height = 104;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  function raster(family, name, size) {
    const ch = Nightline.symbol(name);
    ctx.font = size + 'px ' + family;
    ctx.clearRect(0,0,88,104);
    require(Math.abs(ctx.measureText(ch).width - 0.88 * size) < 0.03, name + ' advance');
    ctx.fillText(ch,4,76);
    const data = ctx.getImageData(0,0,88,104).data;
    const ink = data.reduce((v,x,i) => v + (i%4===3 ? x : 0),0);
    require(ink > size*size*18, name + ' ink at ' + size);
    return canvas.toDataURL();
  }
  const keys = Object.keys(Nightline.hex);
  require(keys.length === current.icons.length && keys.every(k => Nightline.symbol(k) === current.map[k]),
          'Public JS keys');
  const sizes = [16,20,24,32,48,72];
  for (let size of sizes) {
    const images = new Set(keys.map(key=>raster('Nightline',key,size)));
    require(images.size === keys.length,'Each symbol must render uniquely at ' + size);
    for (const key of keys) {
      if (!(key in first.map)) continue;
      const same = raster('Nightline',key,size) === raster('NightlineFirst',key,size);
      require(same === (key !== 'cable-car'), 'Unexpected revision ' + key + ' at ' + size);
    }
  }
  for (const key of keys) {
    const i=document.createElement('i');
    i.dataset.nightline=key;
    document.body.append(i);
    const s=getComputedStyle(i,'::before');
    require(s.fontFamily === 'Nightline' && s.content.slice(1,-1) === Nightline.symbol(key),
            'CSS / JS mismatch ' + key);
    i.remove();
  }
  for (const bad of ['bad-name','constructor','__proto__']) {
    let refused=false;
    try { Nightline.symbol(bad); } catch (e) { refused=e instanceof RangeError; }
    require(refused,'Invalid symbol names must fail');
  }
  const sample=document.createElement('span');
  sample.textContent='N7 — Линия 🚋';
  document.body.append(sample);
  require(!getComputedStyle(sample).fontFamily.includes('Nightline'),'Global font leak');
  sample.remove();
  return {sizes, distinct:keys.length, families:[...document.fonts].map(f=>f.family)};
}
"""

LAYOUT = """
({current,ru}) => {
  const issues=[];
  const test = (ok,info) => {if(!ok) issues.push(info)};
  for(const code of ['en','ru']) {
    document.getElementById(code).click();
    test(document.documentElement.lang===code,'language');
    for (const tile of document.querySelectorAll('.tile')) {
      tile.click();
      const name=tile.querySelector('span').textContent;
      const icon=current.icons.find(i=>i.name===name);
      const label=code==='en' ? icon.label : ru[name];
      test(tile.getAttribute('aria-label')===label && document.getElementById('label').textContent===label,'label '+name);
      test(document.getElementById('code').textContent===icon.code,'code '+name);
      test(tile.querySelector('i').textContent===current.map[name],'symbol '+name);
    }
    for (const px of [16,72]) {
      const input=document.getElementById('size');
      input.value=px;
      input.dispatchEvent(new Event('input'));
      test(getComputedStyle(document.querySelector('.tile i')).fontSize === px+'px','size');
      for (const stop of document.querySelectorAll('.stop')) {
        stop.click();
        test(document.documentElement.scrollWidth <= innerWidth,code+' '+px+' page width');
        const hit=stop.querySelector('i').dataset.nightline;
        test(document.getElementById('hero').dataset.nightline===hit,'active icon');
        test(document.getElementById('num').textContent === '0'+
             ([...document.querySelectorAll('.stop')].indexOf(stop)+1),'stop number');
        const mark=document.getElementById('mark');
        mark.click();
        test(mark.getAttribute('aria-pressed')==='true' && stop.classList.contains('v'),'log stop');
        mark.click();
        test(mark.getAttribute('aria-pressed')==='false' && !stop.classList.contains('v'),'unlog stop');
        // The ticket cuts extend a few pixels past .detail on purpose.
        const ticket=document.querySelector('.ticket').getBoundingClientRect();
        for (const block of document.querySelectorAll('.detail > div')){
          const r=block.getBoundingClientRect();
          test(r.left >= ticket.left && r.right <= ticket.right,'time or track outside ticket');
        }
        for (const el of document.querySelectorAll('button, .stamp, #dest, .detail > div, .manifest, .route, .revision, code, .testrow')) {
          test(el.scrollWidth <= el.clientWidth+1,code+' '+px+' text '+el.className+' '+el.textContent.slice(0,25));
        }
      }
    }
  }
  return [...new Set(issues)]
}
"""


WIDTHS = [
    320,
    360,
    367,
    368,
    390,
    430,
    600,
    601,
    620,
    621,
    768,
    820,
    821,
    920,
    921,
    1024,
    1060,
    1061,
    1160,
    1161,
    1280,
    1440,
]


def proof(page, folder, screenshots):
    """Verify the embedded bytes and exercise the standalone CLI specimen."""
    report = json.loads((folder / "icons.json").read_text())
    icons = report["icons"]
    page.set_content((folder / "proof.html").read_text())
    page.wait_for_selector(".tile")
    data = json.loads(page.locator("#data").text_content())
    assert base64.b64decode(data["font"]) == (folder / "Nightline.ttf").read_bytes()
    if folder.name == "current":
        original = folder.parent / "first" / "Nightline.ttf"
        assert base64.b64decode(data["original"]) == original.read_bytes()
        assert page.locator("#name").inner_text() == "cable-car"
        pixels = page.locator(".samples.dark")
        proposed = pixels.screenshot()
        page.locator("#old").click()
        assert pixels.screenshot() != proposed
        page.locator("#new").click()
        assert pixels.screenshot() == proposed
    else:
        assert not data.get("original")
    assert page.locator("#family").inner_text() == "Nightline"
    assert (
        page.locator("#notice").inner_text().strip() == (folder / "RIGHTS.txt").read_text().strip()
    )
    assert page.locator(".tile b").all_inner_texts() == [i["label"] for i in icons]
    assert page.locator(".tile code").all_inner_texts() == [i["code"] for i in icons]
    for index, icon in enumerate(icons):
        page.locator(".tile").nth(index).click()
        assert page.locator("#name").inner_text() == icon["name"]
        assert page.locator("h2").inner_text() == icon["label"]
        assert page.locator("#file").inner_text() == icon["file"]
        for metric in ("left", "advance"):
            assert page.locator("#" + metric).inner_text() == f"{icon[metric]} units"
        assert (
            page.locator("#preview .glyph").all_text_contents()
            == [report["map"][icon["name"]]] * 11
        )
    page.locator("#next").click()
    assert page.locator("#name").inner_text() == icons[0]["name"]
    page.locator("#prev").click()
    assert page.locator("#name").inner_text() == icons[-1]["name"]
    search = page.locator(".search input")
    for query in ("cable-car", "Cable CAR", "e704", "uE704.svg", report["map"]["cable-car"]):
        search.fill(query)
        assert page.locator("#name").inner_text() == "cable-car"
        assert page.locator("#next").is_disabled() and page.locator("#prev").is_disabled()
    for button, expected in [("character", report["map"]["cable-car"]), ("code", "U+E704")]:
        page.locator("#" + button).click()
        assert page.locator("#manual").input_value() == expected
        assert page.locator("#message").inner_text()
    search.fill("no such stop")
    assert page.locator("#empty").is_visible() and not page.locator("#preview").is_visible()
    search.press("Escape")
    search.press("Enter")
    assert page.locator(".tile:focus").count() == 1
    for key, pos in [("End", -1), ("ArrowRight", 0), ("ArrowLeft", -1), ("Home", 0)]:
        page.keyboard.press(key)
        assert page.locator("#name").inner_text() == icons[pos]["name"]
    page.keyboard.press("ArrowDown")
    assert page.locator("#name").inner_text() != icons[0]["name"]
    page.keyboard.press("ArrowUp")
    assert page.locator("#name").inner_text() == icons[0]["name"]
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        page.evaluate("""() => {
          for (const px of [16,96]) {
            const size = document.querySelector('#size');
            size.value = px;
            size.dispatchEvent(new Event('input'));
            document.querySelector('#invert').click();
            if (document.querySelector('#grid').classList.contains('dark') !== (px===16)
                || getComputedStyle(document.querySelector('.tile .glyph')).fontSize !== px+'px')
              throw Error('Specimen size or color');
            for(const el of document.querySelectorAll('body,.tools,.size,.hero,#grid,.tile,#copy button,.samples,.nav,footer')) {
              if(el.scrollWidth > el.clientWidth + 1) throw Error(innerWidth+' px overflow '+el.outerHTML.slice(0,80));
            }
          }
        }""")
    page.locator("#size").press("ArrowLeft")
    page.locator("#grid .tile").nth(4).click()
    page.screenshot(path=screenshots / (folder.name + "-proof.png"), full_page=True)
    return {"count": len(icons), "sha256": report["sha256"]}


def run(app, screenshots, chromium):
    screenshots.mkdir(parents=True, exist_ok=True)
    errors = []
    requests = []
    reports = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium)
        context = browser.new_context(offline=True, viewport={"width": 1440, "height": 960})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("request", lambda req: requests.append(req.url.split(":")[0]))
        page.set_content(app.read_text())
        data = {
            k: json.loads((app.parent / k / "icons.json").read_text()) for k in ("first", "current")
        }
        data["ru"] = json.loads(Path(__file__).with_name("ru.json").read_text())
        reports["font"] = page.evaluate(FONT_CHECK, data)
        page.screenshot(path=screenshots / "nightline-en.png", full_page=True)
        page.locator("#ru").click()
        page.locator(".stop").nth(3).click()
        page.locator("#mark").click()
        assert page.locator("#dest").inner_text() == "Канатная дорога"
        assert page.locator("#mark").get_attribute("aria-pressed") == "true"
        assert "01 / " in page.locator("#logbook").inner_text()
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=screenshots / "nightline-ru.png", full_page=True)
        page.locator("#mark").press("Space")
        assert page.locator("#mark").get_attribute("aria-pressed") == "false"
        page.locator("#en").click()
        page.locator('.stop:has([data-nightline="moon-ferry"])').click()
        assert page.locator("#dest").inner_text() == "Moon Pier"
        page.set_viewport_size({"width": 1200, "height": 900})
        page.locator("#size").press("Home")
        assert page.locator("#value").inner_text() == "16 px"
        page.screenshot(path=screenshots / "new-stop-16px.png", full_page=True)
        for tile in page.locator(".tile").all():
            tile.click()
            key = tile.locator("span").inner_text()
            assert tile.get_attribute("aria-pressed") == "true"
            assert f'"{key}"' in page.locator("#js").inner_text()
            assert f'"{key}"' in page.locator("#example").inner_text()
        reports["widths"] = WIDTHS
        for width in reports["widths"]:
            page.set_viewport_size({"width": width, "height": 900})
            issues = page.evaluate(LAYOUT, data)
            if issues:
                errors.append(f"{width} {issues}")
        reports["proofs"] = {
            edition: proof(page, app.parent / edition, screenshots)
            for edition in ("first", "current")
        }
        # A downloaded proposal must still carry Moon Ferry's registration.
        stage = app.parent / "current"
        with context.new_page() as review:
            review.on("pageerror", lambda e: errors.append(str(e)))
            review.set_content((stage / "spacing.html").read_text())
            review.wait_for_selector("#pairs button")
            summary = review.locator("#artSummary").text_content()
            assert "@cable-car" in summary and "@moon-ferry" in summary, summary
            assert review.locator("#slide").is_disabled()
            review.locator("#review").click()
            with review.expect_download() as response:
                review.locator("#download").click()
            carried = json.loads(response.value.path().read_bytes())
            assert carried == json.loads((stage / "changes.patch").read_bytes())
        reports["browser"] = browser.version
        browser.close()
    reports.update(errors=errors, requests=requests)
    print(json.dumps(reports, ensure_ascii=False, indent=2))
    assert not errors and not requests
    (screenshots / "check.json").write_text(json.dumps(reports, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("screenshots", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    run(args.app, args.screenshots, args.chromium)
