"""Offline, real-size font and interaction checks on the proof and the standalone game."""

from base64 import b64encode
from pathlib import Path
from shutil import which
import json, sys
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
errors = []
measure = r"""async () => {
  await document.fonts.ready
  const click=(kind,v)=>document.querySelector('.tools [data-'+kind+'="'+v+'"]').click()
  const range=document.createRange()
  const q=s=>document.querySelector(s)
  const check=(pass,msg)=>{if(!pass)throw Error([innerWidth, document.body.dataset.size, msg].join(' '))}
  let runs=0,states=0, split=0, samples={}
  check([...document.fonts].every(f=>f.status==='loaded'),'font not loaded')
  const width=(e)=>{
     range.selectNodeContents(e)
     const r=range.getBoundingClientRect()
     return [r.x, r.y, r.width, r.height]
  }
  for(const pair of document.querySelectorAll('.pair:has(.old)')){
    const a=pair.querySelector('.old'), b=pair.querySelector('.new')
    check(width(a)[2]===width(b)[2] && a.textContent===b.textContent,'sample pair')
    check(a.scrollWidth<=a.clientWidth+1 && b.scrollWidth<=b.clientWidth+1,'overflow pair '+a.innerText)
  }
  for(const size of ['native','16','24','36','64']){
    click('size',size)
    for(const sample of ['default','mixed','ones','zero','7117','1177','0000','9959','7711','1010']){
      if(/^\d/.test(sample))for(const c of sample)q('.key[data-key="'+c+'"]').click()
      else click('fill',sample)
      const expected=({default:'0327',mixed:'1717',ones:'1111',zero:'0101'})[sample]??sample
      let geometry
      for(const side of ['old','new']){
         click('face',side)
         const clock=q('.clock').textContent
         check(q('#echo').textContent===clock && clock.replace(':','')===expected, 'timer '+clock)
         const cells=[...document.querySelectorAll('.clock, .line b, .serial, .key, .scene .logo, .scene .ru')]
         const points=cells.map(e=>{
            const css=getComputedStyle(e),box=e.getBoundingClientRect()
            check(css.fontFamily===(side==='old'?'Toovo':'Summit'),css.fontFamily)
            const row=width(e)
            check(box.left>=0 && box.right<=innerWidth,'offscreen '+e.className+' '+[box.left,box.right])
            if(e.matches('.clock,.line b,.serial')){
              const px=size==='native'?(e.matches('.clock')?64:36):Number(size)
              check(css.fontSize===px+'px','size '+css.fontSize)
              check(row[2]<=box.width+1,'cut off '+e.className)
              if(e.matches('.serial')&&size==='64'&&e.clientWidth<416){
                check(row[2]===208&&row[3]>px*1.4&&row[3]<px*2.4,'ticket split '+JSON.stringify(row))
                split++
              }else check(row[3]<px*1.4,'wrapped number '+e.className)
            }
            if(e.matches('.ticket .line b')){
              const parent=e.parentElement.getBoundingClientRect()
              check(box.right<=parent.right+1,'paper edge '+e.textContent)
            }
            return [...row,box.x,box.y,box.width,box.height]
         })
         check(document.documentElement.scrollWidth===innerWidth,'page overflow')
         if(side==='old')geometry=JSON.stringify(points)
         else {
            check(JSON.stringify(points)===geometry,'position shift '+sample)
            states++; runs+=cells.length
            if(sample==='mixed')samples[size]={clock:width(q('.clock'))[2],echo:width(q('#echo'))[2],serialLine:width(q('.serial'))[2]}
         }
      }
    }
  }
  return {viewport:innerWidth,dpr:devicePixelRatio,states,runs,twoLineSerialStates:split/2, mixedWidthPx:samples}
}"""


def content(page, filename):
    page.set_content((out / filename).read_text())
    page.evaluate("document.fonts.ready")


def choose(page, kind, value):
    page.evaluate(
        "([k,v])=>document.querySelector('.tools [data-'+k+'=\"'+v+'\"]').click()", [kind, value]
    )


def raster(page):
    cards = []
    for v in ("old", "new"):
        choose(page, "face", v)
        for s in (".ticket .serial", ".clock"):
            box = page.locator(s).bounding_box()
            box["y"] -= 6
            box["height"] += 12
            buf = page.screenshot(clip=box)
            cards.append(b64encode(buf).decode())
    assert cards[0] != cards[2] and cards[1] != cards[3], "identical raster despite drawing change"
    html = "<style>body{background:#fff1cf;color:#293349;text-align:center;font:16px sans-serif;margin:0}img{image-rendering:pixelated;display:block;width:100%;margin:10px auto}</style>"
    for i, text in enumerate(["Before", "Summit"]):
        html += f"<h3>{text} · 16 px enlarged 4×</h3>"
        for j in (0, 1):
            s = cards[2 * i + j]
            html += f'<img style="width:{"1264" if j == 0 else "1560"}px" src="data:image/png;base64,{s}">'
    page.set_viewport_size({"width": 1560, "height": 590})
    page.set_content(html)
    page.screenshot(path=out / "pixel-view.png", full_page=True)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=which("chromium"), headless=True)
    report = {"browser": b.version, "layouts": []}
    for w, dpr in [(1140, 1), (390, 2), (320, 1)]:
        page = b.new_page(
            viewport={"width": w, "height": 900}, device_scale_factor=dpr, offline=True
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") else None)
        content(page, "proof.html")
        if w == 1140:
            page.screenshot(path=out / "proof.png", full_page=True)
        if w == 390:
            page.screenshot(path=out / "phone.png", full_page=True, scale="css")
        report["layouts"].append(page.evaluate(measure))
        print(report["layouts"][-1], flush=True)
        if w == 1140:
            choose(page, "fill", "mixed")
            page.locator("#game").screenshot(
                path=out / "full-64.png", style=".tools{position:static}"
            )
            choose(page, "size", "16")
            page.locator("#game").screenshot(
                path=out / "full-16.png", style=".tools{position:static}"
            )
            raster(page)
        if w == 320:
            page.locator(".ticket").screenshot(path=out / "phone-64.png")
        page.close()
    page = b.new_page(viewport={"width": 1140, "height": 900}, offline=True)
    page.on("pageerror", lambda e: errors.append(str(e)))
    content(page, "register-summit.html")
    page.clock.install()
    page.keyboard.type("1177")
    page.locator("#play").click()
    assert "00–59" in page.locator("#guide").text_content()
    page.keyboard.type("1711")
    page.locator("#play").click()
    page.clock.fast_forward(1050)
    page.locator("#play").click()
    assert page.locator("#guide").text_content() == "Paused"
    assert page.locator("#echo").text_content() == page.locator(".clock").text_content() == "17:10"
    page.locator("#reset").click()
    assert page.locator("#echo").text_content() == page.locator(".clock").text_content() == "17:11"
    assert not errors, errors
    report["standalone"] = (
        "invalid seconds rejected, 17:11 to 17:10, pause, receipt sync and reset passed"
    )
    b.close()
(out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")
