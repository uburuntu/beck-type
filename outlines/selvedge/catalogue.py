"""Build an offline textile archive from the three returned versions."""

import base64
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
STYLES = ["Regular", "Medium", "Semibold", "Bold"]


def font_faces(root):
    files = []
    for project, family in [("Baseline", "Flare"), ("Reopened", "Shuttle")]:
        folder = root / project / "Cuts"
        files.append((family, "400 700", folder / "Variable.ttf"))
        for w, cut in enumerate(STYLES, 4):
            files.append((family + "Static", str(w * 100), folder / (cut + ".ttf")))
    files.append(("Short", "400 700", root / "Short.ttf"))
    for family, weight, path in files:
        data = base64.b64encode(path.read_bytes()).decode()
        yield f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/ttf;base64,{data}) format('truetype')}}"


def swatches(browser):
    page = browser.new_page(offline=True)
    page.add_script_tag(content=(HERE / "weave.js").read_text())
    result = page.evaluate("""() => fabrics.map((f,i)=>{
        const grid=Array.from({length:f.repeat},(_,y)=>Array.from({length:f.repeat},(_,x)=>Number(f.over(x,y))));
        const photos=[false,true].map(reverse=>cloth(i,reverse).toDataURL("image/webp",0.9));
        return {...f,grid,photos};
    })""")
    page.close()
    return result


def main(root):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        textiles = json.dumps(swatches(browser), ensure_ascii=False)
        browser.close()
    text = (HERE / "catalogue.html").read_text()
    out = root / "Catalogue.html"
    out.write_text(
        text.replace("/*FACES*/", "\n".join(font_faces(root))).replace(
            "__TEXTILES__", textiles
        )
    )
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
