"""Check Selvedge's 1,000 unfamiliar labels at seven variable locations."""

import base64
import json
import math
import sys
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parents[1] / "qa"),
    str(HERE.parent / "sorrel"),
    str(HERE.parent / "editions/languages"),
]
from linebox import check, face
from readers import check_page, pixels, shape
from vietnamese import labels

WEIGHTS = [400, 475, 500, 550, 600, 625, 700]
SIZES = [12, 14, 16, 17, 18, 20, 22, 24, 26, 28, 32, 34]


def rendered(browser, path, words, w, px):
    font = hb.Font(hb.Face(path.read_bytes()))
    font.set_variations({"wght": w})
    ft = face(path, px, {"wght": w})
    with TTFont(path) as tt:
        family = tt["name"].getDebugName(1)
        em = tt["head"].unitsPerEm
        top = math.ceil(tt["hhea"].ascent * px / em)
        box = (top, top + math.ceil(-tt["hhea"].descent * px / em))
    font.scale = (em * 64, em * 64)
    terms = []
    lengths = []
    errors = []
    for word in words:
        a, b = word, normalize("NFD", word)
        result = shape(font, a, "vi")
        assert result == shape(font, b, "vi") and all(x[0] for x in result)
        width = sum(x[1] for x in result) * px / (64 * em)
        image, length = pixels(ft, a, "vi", box)
        assert (image, length) == pixels(ft, b, "vi", box)
        errors.append(abs(length - width))
        terms.extend([a, b])
        lengths.extend([width, width])
    assert max(errors) < 0.35, max(errors)
    page = browser.new_page(offline=True)
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    page.set_content(f"""<style>
    @font-face{{font-family:Reading0;src:url(data:font/ttf;base64,{data});font-weight:400 700}}
    .specimen{{width:max-content;white-space:pre;font:{w} {px}px Reading0;
    font-kerning:normal;text-rendering:geometricPrecision;font-synthesis:none}}
    </style><div id="sheet"></div>""")
    page.evaluate(
        """async words=>{
      const sheet=document.getElementById('sheet');
      for(const text of words){
        const el=document.createElement('div');
        el.lang='vi';el.className='specimen';el.textContent=text;
        sheet.append(el);
      }
      sheet.getBoundingClientRect();
      await document.fonts.ready;
    }""",
        terms,
    )
    err = check_page(page, box, lengths, family, px, "AΩЖ@", weight=w)
    page.close()
    return {"freetype": max(errors), "chromium": err}


def trial(book, dest):
    dest.mkdir()
    path = book / "Reopened/Cuts/Variable.ttf"
    words = labels()
    sample = dest / "words.json"
    sample.write_text(json.dumps(words, ensure_ascii=False))
    with sync_playwright() as api:
        browser = api.chromium.launch()
        for w in WEIGHTS:
            result = rendered(browser, path, words, w, 17)
            print(w, result, flush=True)
            report = check(
                path, sample, "vi", SIZES, dest / f"{w}.png", axes=[f"wght={w}"]
            )
            assert report["coordinates"] == {"wght": w} and not report["incomplete"]
            assert all(not row["blank"] for row in report["sizes"].values())
            assert not report["sizes"][17]["outside"]
            assert report["sizes"][14]["outside"]
            assert report["padding"] == {"above": 1, "below": 0}
            report["width_error"] = result
            report["chromium"] = browser.version
            (dest / f"{w}.json").write_text(json.dumps(report, indent=2))
        browser.close()


if __name__ == "__main__":
    trial(Path(sys.argv[1]), Path(sys.argv[2]))
