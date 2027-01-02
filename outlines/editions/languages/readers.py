"""Check the selected family, advance, ink and neighbouring lines on name cards."""

import json
import math
import sys
from pathlib import Path
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from names import CARDS, cards
from PIL import Image, ImageDraw, ImageFont, features
from playwright.sync_api import sync_playwright

PX = 32
BORDER = 6


def shape(font, text, language, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = language
    hb.shape(font, buf, features or {})
    return [
        (g.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def pixels(font, text, lang, box):
    image = Image.new("L", (800, box[1] + 2 * BORDER))
    draw = ImageDraw.Draw(image)
    baseline = box[0] + BORDER
    origin = (BORDER, baseline)
    draw.text(origin, text, font=font, language=lang, anchor="ls", fill=255)
    bounds = image.getbbox()
    assert (
        bounds
        and bounds[0] > 0
        and bounds[1] >= BORDER
        and bounds[2] < image.width
        and bounds[3] <= BORDER + box[1]
    ), (text, bounds)
    return image.tobytes(), font.getlength(text, language=lang)


CANVAS = """([box,border,px,weight]) => {
  const canvas=document.createElement('canvas');
  canvas.width=800;
  canvas.height=box[1]+2*border;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  ctx.textRendering='geometricPrecision';
  ctx.fontKerning='normal';
  const shapes=[];
  let previous=null;
  for (const line of document.querySelectorAll('#sheet .specimen')) {
    canvas.lang=line.lang;
    ctx.font=weight+' '+px+'px Reading0';
    const text=line.textContent;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.fillText(text,border,border+box[0]);
    const raw=ctx.getImageData(0,0,canvas.width,canvas.height).data;
    let black=0;
    for (let i=3;i<raw.length;i+=4) {
      if (!raw[i]) continue;
      const x=(i>>2)%canvas.width, y=Math.floor((i>>2)/canvas.width);
      if(x==0 || x+1==canvas.width || y<border || y>=border+box[1]) throw Error('outside line: '+text);
      black++;
    }
    if(!black) throw Error('empty ink');
    if(previous && !previous.every((a,i)=>a===raw[i])) throw Error('different NFC and NFD pixels: '+text);
    previous=previous? null:raw;
    shapes.push([line.getBoundingClientRect().width,ctx.measureText(text).width]);
  }
  return shapes;
}"""


def browser_read(browser, html, box, expected, family, px, control, *, postscript=None):
    page = browser.new_page()
    page.goto(html.resolve().as_uri())
    page.locator("#mode").click()
    error = check_page(page, box, expected, family, px, control, postscript=postscript)
    page.close()
    return error


def check_page(
    page, box, expected, family, px, control, *, postscript=None, weight=400
):
    page.locator("#sheet .specimen").first.wait_for(state="visible")
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
    query = {"nodeId": doc, "selector": "#sheet .specimen"}
    nodes = cdp.send("DOM.querySelectorAll", query)["nodeIds"]
    assert len(nodes) == len(expected)
    for node in nodes:
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert (
            len(fonts) == 1
            and fonts[0]["isCustomFont"]
            and fonts[0]["familyName"] == family
            and (postscript is None or fonts[0]["postScriptName"] == postscript)
        ), fonts
    actual = page.evaluate(CANVAS, [box, BORDER, px, weight])
    assert len(actual) == len(expected)
    error = max(
        abs(px - w) for row, w in zip(actual, expected, strict=True) for px in row
    )
    assert error < 0.1, error
    # Force an unsupported scalar on a duplicate line after the positive check.
    # Require actual fallback. Generic font availability varies across Linux images.
    # Replacing the text invalidates its layout. Force a fresh measurement
    # before querying the actual glyph runs, even on a busy CI runner.
    assert (
        page.locator("#sheet .specimen").first.evaluate(
            "(el,text)=>{el.textContent=text;return el.getBoundingClientRect().width}",
            control,
        )
        > 0
    )
    controls = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": nodes[0]})["fonts"]
    assert any(f["isCustomFont"] for f in controls) and any(
        not f["isCustomFont"] for f in controls
    ), controls
    return error


def read(root, run, *, collections=None, path=None, px=PX, control="AΩЖ@"):
    assert features.check("raqm")
    path = path or root / "final" / "Crema.ttf"
    font = hb.Font(hb.Face(path.read_bytes()))
    freetype = ImageFont.truetype(path, px, layout_engine=ImageFont.Layout.RAQM)
    with TTFont(path) as tt:
        # Chromium on Linux reports the legacy family (name ID 1), which
        # can include Medium or Semibold. Require the specific face too.
        family = tt["name"].getDebugName(1)
        postscript = tt["name"].getDebugName(6)
        assert family and postscript
        em = tt["head"].unitsPerEm
        top = math.ceil(tt["hhea"].ascent * px / em)
        box = (top, top + math.ceil(-tt["hhea"].descent * px / em))
    unsupported = root / "negative.json"
    unsupported.write_text(json.dumps([control]))
    failure = run("audition", path, "--samples", unsupported, status=1)
    assert "sample 1" in failure["error"]
    gaps = run("inspect", path, "--samples", unsupported)
    assert not gaps["complete"] and gaps["incomplete"] == [1]
    stats = {
        "freetype": features.version("freetype2"),
        "raqm": features.version("raqm"),
        "px": px,
        "line_px": box[1],
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        stats["chromium"] = browser.version
        for lang in CARDS if collections is None else collections:
            words = cards(lang) if collections is None else collections[lang]
            if lang == "vi" and collections is None:
                words += ["VIỆT", "MỘC", "Việt", "Mộc"]
            lines = [normalize(form, s) for s in words for form in ("NFC", "NFD")]
            sample = root / f"{lang}.json"
            sample.write_text(json.dumps(lines, ensure_ascii=False, indent=2))
            submitted = root / f"{lang}-input.json"
            submitted.write_text(json.dumps(lines[::2], ensure_ascii=False))
            batch = run("inspect", path, "--samples", submitted, "--language", lang)
            assert batch["checked"] == len(words) and batch["complete"]
            assert not batch["different_layout"] and not batch["outside_line"]
            assert batch["spellings"] == len(words) + sum(
                a != b for a, b in zip(lines[::2], lines[1::2], strict=True)
            )
            proof = root / f"{lang}.html"
            r = run(
                "audition",
                path,
                "--samples",
                sample,
                "--language",
                lang,
                "--sizes",
                f"{px},{px * 2}",
                "--proof",
                proof,
            )
            record = r["fonts"][0]
            changed = [
                i + 1 for i in range(0, len(lines), 2) if lines[i] != lines[i + 1]
            ]
            assert record["same_ink"] == [[i, i + 1] for i in changed]
            errors = []
            expected = []
            for pos in range(0, len(lines), 2):
                a, b = lines[pos : pos + 2]
                shaped = shape(font, a, lang)
                assert all(g[0] for g in shaped) and shaped == shape(font, b, lang)
                width = sum(g[1] for g in shaped)
                assert record["advances"][pos : pos + 2] == [width, width]
                for spelling in batch["labels"][pos // 2]:
                    assert spelling["same_layout"] and spelling["advance"] == width
                image, length = pixels(freetype, a, lang, box)
                assert (image, length) == pixels(freetype, b, lang, box)
                errors.append(abs(length - width * px / em))
                expected.extend([width * px / em] * 2)
            assert max(errors) < 0.35
            error = browser_read(
                browser,
                proof,
                box,
                expected,
                family,
                px,
                control,
                postscript=postscript,
            )
            stats[lang] = {
                "words": len(words),
                "different_forms": len(changed),
                "freetype_error": max(errors),
                "browser_error": error,
            }
            print(lang, stats[lang], flush=True)
        browser.close()
    (root / "readings.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from replay import run

    read(Path(sys.argv[1]), run)
