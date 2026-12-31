"""Compare every Pip source cell and advance with real FreeType and canvas ink."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw, ImageFont, features
from playwright.sync_api import sync_playwright

PIP = Path(__file__).resolve().parent / "pip"
SIZES = (16, 20, 32)
CANVAS = """async ({url, chars, sizes}) => {
  const font = await new FontFace("Subject", "url(" + url + ")").load();
  document.fonts.add(font);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 48;
  const ctx = canvas.getContext("2d", {willReadFrequently: true});
  return sizes.map(size => {
    ctx.font = size + "px Subject";
    ctx.textBaseline = "alphabetic";
    return chars.map(c => {
      ctx.clearRect(0,0,48,48);
      ctx.fillText(c,4,4+size*0.75);
      const data = ctx.getImageData(0,0,48,48).data;
      let mask = "";
      for (let i=3;i<data.length;i+=4) mask += String.fromCharCode(data[i]);
      return [ctx.measureText(c).width, btoa(mask)];
    });
  });
}"""


def reference(rows, size):
    grid = Image.new("L", (48, 48))
    scale = size // 16
    for y, line in enumerate(rows):
        for x, cell in enumerate(line):
            if cell == "#":
                corner = 4+x*scale, 4+y*scale
                grid.paste(255, (*corner, corner[0]+scale, corner[1]+scale))
    return grid.tobytes()


def test(page, filename, source):
    font = PIP / filename
    data = font.read_bytes()
    url = "data:font/ttf;base64," + base64.b64encode(data).decode()
    samples = page.evaluate(CANVAS, dict(url=url, chars=list(source), sizes=SIZES))
    report = {"sha256": sha256(data).hexdigest(), "characters": len(source)}
    for size, canvas in zip(SIZES, samples):
        face = ImageFont.truetype(str(font), size)
        result = report[size] = {}
        for renderer in ["FreeType", "Chromium"]:
            blurred, shifted, wrong = [], [], []
            for c, (advance, mask) in zip(source, canvas):
                rows = source[c]
                while isinstance(rows, str):
                    rows = source[rows]
                if renderer == "FreeType":
                    surface = Image.new("L", (48, 48))
                    ImageDraw.Draw(surface).text((4, 4+size*3//4), c, font=face, anchor="ls", fill=255)
                    pixels = surface.tobytes()
                    width = face.getlength(c)
                else:
                    pixels = base64.b64decode(mask)
                    width = advance
                if abs(width - (len(rows[0])+1)*size/16) > 0.001:
                    shifted.append(c)
                if set(pixels) - {0, 255}:
                    blurred.append(c)
                if size % 16 == 0 and pixels != reference(rows, size):
                    wrong.append(c)
            result[renderer] = {
                "partial_alpha": len(blurred), "advance_mismatch": len(shifted),
                "different_masks": wrong if size % 16 == 0 else None,
            }
            if size % 16 == 0:
                assert not wrong and not shifted, (filename, renderer, size, wrong, shifted)
            else:
                assert blurred, "fractional control failed to show antialiasing"
    return report


if __name__ == "__main__":
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(device_scale_factor=1)
        source = json.loads((PIP / "art.json").read_text())
        evidence = {"chromium": browser.version, "freetype": features.version("freetype2")}
        evidence["original"] = test(page, "PipOrchard.ttf", source)
        source["0"] = json.loads((PIP / "alt.json").read_text())
        source["!"][10:12] = [".##", ".##"]
        evidence["revision"] = test(page, "revised.ttf", source)
        print(json.dumps(evidence, indent=2, ensure_ascii=False))
