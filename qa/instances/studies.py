"""Rasterize every adaptive Pairwise trial from a local site build in Chromium."""
import argparse
import json
from pathlib import Path
import shutil
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from families.pairwise import charts, studies

URL = "https://specimen.test/pairwise/"


def published(folder):
    html = (folder / "index.html").read_text(encoding="utf8")
    payload, _ = json.JSONDecoder().raw_decode(html.partition("const data=")[2])
    if not payload["site"] or html.count((ROOT / "toolkit/instances.js").read_text(encoding="utf8")) != 1:
        raise ValueError("Rebuild the Pairwise site with the current instance compiler")
    expected = charts.attach(studies.metadata())
    if payload["studies"].keys() != expected.keys():
        raise ValueError("Unexpected adaptive studies")
    for name, spec in expected.items():
        local = payload["studies"][name]
        if local["keys"] != spec["keys"] or local["fitting"] != spec["fitting"]:
            raise ValueError(f"Stale trial data for {name}")
        if set(local["bank"]) != set(studies.PREFIXES):
            raise ValueError(f"Missing templates for {name}")
        for prefix, item in local["bank"].items():
            if list(item["program"]["writes"]) != spec["keys"][2:]:
                raise ValueError(f"Wrong bit order for {name} {prefix}")


# Use the published loader, including its font digest check, and the desktop
# chart's four computed sizes. A fixed origin prevents differences caused only
# by centering or by the position of the two charts on screen.
RASTER = r"""async () => {
  const styles = [...document.querySelectorAll('#chart-a .exam-line')].map(row => {
    const css = getComputedStyle(row);
    return {size: css.fontSize, spacing: css.wordSpacing};
  });
  if (styles.length !== 4) throw new Error('Expected four chart rows');
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d', {willReadFrequently:true});

  function difference(faces, text, row, label) {
    const {size, spacing} = styles[row];
    const px = Math.ceil(parseFloat(size));
    canvas.width = 768;
    canvas.height = px * 2;
    const images = faces.map(face => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.font = size + ' ' + face;
      ctx.wordSpacing = spacing;
      const metrics = ctx.measureText(text);
      if (metrics.actualBoundingBoxRight + px >= canvas.width ||
          metrics.actualBoundingBoxLeft >= px || metrics.actualBoundingBoxAscent >= px ||
          metrics.actualBoundingBoxDescent >= px) throw new Error('Clipped row: ' + label);
      ctx.fillText(text, px, px);
      return ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    });
    // Both draws use solid black on transparency. Compare their alpha masks.
    let changed = 0, inkA = 0, inkB = 0;
    for (let i = 3; i < images[0].length; i += 4) {
      inkA += images[0][i];
      inkB += images[1][i];
      if (images[0][i] !== images[1][i]) changed++;
    }
    if (!inkA || !inkB) throw new Error('Empty row: ' + label);
    return changed;
  }

  const report = {};
  for (const [name, {bank, keys, fitting}] of Object.entries(studies)) {
    const counts = {templates:Object.keys(bank).length, trials:0, comparisons:0,
                    changed_rows:0, unchanged_controls:0, min_changed_pixels:Infinity};
    for (const [index, {key, visits}] of fitting.rounds.entries()) {
      counts.trials += visits.length;
      for (const prefix of Object.keys(bank)) {
        // Each metric has two pairs of templates, each form has four.
        if (prefix[index] === '1') continue;
        const a = prefix.padEnd(keys.length, '0');
        const b = a.slice(0, index) + '1' + a.slice(index + 1);
        const faces = await Promise.all([a,b].map(bits => load(name, bits)));
        const label = name + ' ' + key + ' ' + a + '/' + b;
        for (const face of faces) {
          if (![...document.fonts].some(f => f.family === face && f.status === 'loaded'))
            throw new Error('Missing face: ' + label);
        }
        if (index >= 2) {
          if (difference(faces, 'B', 0, label)) throw new Error('Control changed: ' + label);
          counts.unchanged_controls++;
        }
        for (const [visit, lines] of visits.entries()) {
          counts.comparisons++;
          for (const [row, text] of lines.entries()) {
            const sample = label + ' visit ' + (visit+1) + ' / ' + text;
            const delta = difference(faces, text, row, sample);
            if (!delta) throw new Error('Identical pixels: ' + sample);
            counts.changed_rows++;
            counts.min_changed_pixels = Math.min(counts.min_changed_pixels, delta);
          }
        }
      }
    }
    report[name] = counts;
  }
  return {row_sizes:styles.map(s => s.size), studies:report};
}"""


def run(site):
    folder = site / "pairwise"
    published(folder)
    files = {URL + "index.html": folder / "index.html"}
    files.update({URL + "fonts/" + path.name: path for path in (folder / "fonts").iterdir() if path.is_file()})
    unexpected = []

    def serve(route):
        path = files.get(route.request.url)
        if path is None:
            unexpected.append(route.request.url)
            route.abort()
        else:
            route.fulfill(path=path)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1440, "height": 900}, service_workers="block")
        page.context.route("**/*", serve)
        page.context.set_offline(True)
        page.goto(URL + "index.html#adaptive")
        page.locator('#exam[data-ready="true"]').wait_for()
        report = page.evaluate(RASTER)
        report["chromium"] = browser.version
        browser.close()
    if unexpected:
        raise ValueError(f"Unexpected requests: {unexpected}")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=ROOT / "dist/site",
                     help="Generated collection root containing pairwise/index.html")
    print(json.dumps(run(cli.parse_args().site), indent=2))
