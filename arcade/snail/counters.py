"""Make a local HTML proof from two complete offline Snail Mail pages."""

import argparse
import json
import re
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

HTML = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Knotbit in Snail Mail</title>
<style>
body{box-sizing:border-box;width:1200px;margin:0 auto;padding:28px 30px 24px;background:#fffae8;color:#173f3a;font:16px Arial,sans-serif}
header,section{display:grid;grid-template-columns:1fr 1fr;gap:20px;text-align:center}
section{background:#e4f4de;border-radius:12px;overflow:hidden}
h1{font-size:30px;letter-spacing:-1.2px;margin:0 0 6px}
p{margin:0 0 24px;color:#326349}
article{position:relative;overflow:hidden;margin:auto}
iframe{position:absolute;border:0;pointer-events:none}
h2{font-size:18px;line-height:1.4;margin:0;letter-spacing:-.4px}
h3{font-size:14px;margin:18px 0 8px;letter-spacing:.1px;color:#24684a}
header div{padding:14px 0;border-radius:12px;background:#173f3a;color:#fffce3}
strong{display:block;font-weight:400;font-size:64px;line-height:1.3;color:#ffd342}
small{display:block;margin-top:20px;color:#326349}
@font-face{font-family:before;src:url(data:font/ttf;base64,OLDTTF)}
@font-face{font-family:after;src:url(data:font/ttf;base64,NEWTTF)}
</style><body><h1>Knotbit in Snail Mail</h1><p>Compare the letter O with the digit 0 at 64 px, then check the counters at game size.</p>
<header>
<div><h2>Original slash</h2><strong style="font-family:before">O0 08 10 60</strong></div>
<div><h2>Floating leaf</h2><strong style="font-family:after">O0 08 10 60</strong></div>
</header>
<main></main><small>Private design review &nbsp; / &nbsp; Original and revised drafts pending attribution and distribution rights.</small>
<script>
const pages=PAGES;
const rows=[[1280,800,'en',0],[1280,800,'ru',8],[390,844,'ru',0],[320,568,'en',8],[844,390,'ru',0]];
async function example(group,src,[w,h,lang,n]){
  const box=document.createElement('article'), frame=document.createElement('iframe');
  group.append(box);
  frame.width=w; frame.height=h; frame.tabIndex=-1; frame.title='Snail Mail '+lang;
  const ready=new Promise(resolve=>frame.onload=resolve);
  frame.srcdoc=src;
  box.append(frame);
  await ready;
  const doc=frame.contentDocument, at=q=>doc.querySelector(q);
  if(lang==='ru') at('#language').click();
  for(let i=0;i<n;i++)doc.querySelectorAll('.tile')[3].click();
  await doc.fonts.ready;
  const rect = at('header').getBoundingClientRect(), el=at('output');
  const size=parseFloat(getComputedStyle(el).fontSize);
  const left=Math.max(0,Math.floor(rect.x)-4), top=Math.floor(rect.y)-7;
  frame.style.left=-left+'px';frame.style.top=-top+'px';
  box.style.width=(Math.ceil(rect.right)+4-left)+'px';
  box.style.height=(Math.ceil(rect.bottom)+10-top)+'px';
  const saved=el.textContent, positions=new Set();
  for(let i=0;i<100;i++){
      el.textContent=String(i).padStart(2,'0');
      const r=doc.createRange(); r.selectNodeContents(el);
      const b=r.getBoundingClientRect();
      positions.add(JSON.stringify([b.x,b.y,b.width,b.height]));
  }
  el.textContent=saved;
  if(positions.size!==1 || doc.documentElement.lang!==lang || saved!==String(n).padStart(2,'0')) throw Error('Counter layout');
  return {w,h,lang,n,size,box:JSON.parse([...positions][0])};
}
window.results=Promise.all(rows.map(async row=>{
  const main=document.querySelector('main'), head=document.createElement('h3'), group=document.createElement('section');
  main.append(head,group);
  const [a,b]=await Promise.all(pages.map(src=>example(group,src,row)));
  if(JSON.stringify(a)!==JSON.stringify(b)) throw Error('Drawing changed positions');
  head.textContent=a.w+' × '+a.h+'   /   '+(a.lang==='en'?'English':'Russian')+'   /   '+a.size.toFixed(2)+' px';
  return [a,b];
}));
</script></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    for suffix in [".html", ".json", ".png"]:
        if args.destination.with_suffix(suffix).exists():
            parser.error("choose a new prefix for the comparison files")
    pages = [p.read_text(encoding="utf8") for p in [args.before, args.after]]
    doc = HTML
    for tag, page in zip(["OLDTTF", "NEWTTF"], pages):
        doc = doc.replace(tag, re.search("data:font/ttf;base64,([A-Za-z0-9+/=]+)", page)[1])
    doc = doc.replace("PAGES", json.dumps(pages).replace("<", r"\u003c"))
    args.destination.with_suffix(".html").write_text(doc, encoding="utf8")
    with sync_playwright() as pp:
        browser = pp.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(
            offline=True, reduced_motion="reduce", viewport={"width": 1200, "height": 640}
        )
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on(
            "request", lambda req: errors.append(req.url) if req.url.startswith("http") else None
        )
        page.set_content(doc)
        results = page.evaluate("window.results")
        page.evaluate("document.fonts.ready")
        assert len(results) == 5 and not errors, errors
        args.destination.with_suffix(".json").write_text(json.dumps(results, indent=2) + "\n")
        page.screenshot(path=args.destination.with_suffix(".png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
