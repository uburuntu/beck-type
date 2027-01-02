"""Revise the River Arcade poster and print its pocket programme."""

import argparse
from base64 import b64encode
from collections import Counter
import os
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from corner import STYLES
from draw import HERE
from playwright.sync_api import sync_playwright


FIRST_TIMES = ("10:30", "11:15", "16:00", "18:45")
TIMES = ("09:45", "12:30", "14:10", "17:05")
BOUNDS = ("xMin", "yMin", "xMax", "yMax")


def editions(root):
    original = (HERE / "poster.svg").read_text()
    first = original.replace(
        'font-size="147.5" font-weight="700">OPEN HOUSE',
        'font-size="127.5" font-weight="700">RIVER ARCADE',
    )
    later = first.replace("14-17 MAY", "22-24 MAY").replace("AXIAL TOWERS", "NORTH TOWERS").replace("01 / 01", "01 / 02")
    for old, new in zip(FIRST_TIMES, TIMES, strict=True):
        later = later.replace(old, new)
    paths = [root / name for name in ("First.svg", "River-Arcade-Poster.svg", "River-Arcade-Walk.svg")]
    for path, svg in zip(paths, (first, later, (HERE / "walk.svg").read_text()), strict=True):
        path.write_text(svg)
    return paths


def layout(pdf):
    report = subprocess.check_output(["pdftotext", "-bbox", pdf, "-"])
    markup = ET.fromstring(report)
    assert len(markup.findall(".//{*}page")) == 1, pdf
    return [(el.text, *(float(el.attrib[k]) for k in BOUNDS)) for el in markup.findall(".//{*}word")]


def verify_text(source, words, times, *, desktop=False):
    expected = Counter(word for el in ET.parse(source).findall(".//{*}text") for word in el.text.split())
    actual = Counter(word for word, *_ in words)
    if desktop and actual != expected:
        # Cairo may omit Unicode for the tabular alternates in this font.
        missing = [word for word in actual if "\ufffd" in word]
        assert sum(actual.pop(word) for word in missing) == len(times), actual - expected
        for time in times:
            del expected[time]
        print("Desktop copy omits the four times in", source.name)
    assert actual == expected, (source.name, actual - expected, expected - actual)


def font_names(pdf):
    report = subprocess.check_output(["pdffonts", pdf], text=True)
    names = []
    for line in report.splitlines()[2:]:
        fields = line.split()
        assert fields[-5:-2] == ["yes"] * 3, line
        names.append(fields[0].split("+")[-1])
    return set(names)


def verify_times(words, times):
    boxes = {word: (x, right) for word, x, _, right, _ in words if word in times}
    for a, b in ((times[0], times[2]), (times[1], times[3])):
        assert all(abs(x - y) < 0.02 for x, y in zip(boxes[a], boxes[b], strict=True)), boxes


def chromium(browser, source, cuts, pdf, times, *, variable):
    svg = source.read_text()
    box = ET.fromstring(svg)
    dimensions = [box.attrib[key] for key in ("width", "height")]
    paper = " ".join(value + "px" if value.isdigit() else value for value in dimensions)
    weights = [("Variable", "400 700")] if variable else list(zip(STYLES, range(400, 701, 100), strict=True))
    css = []
    for style, weight in weights:
        data = b64encode((cuts / f"{style}.ttf").read_bytes()).decode("ascii")
        css.append(f"@font-face{{font-family:Stave;font-weight:{weight};src:url(data:font/ttf;base64,{data})}}")
    html = pdf.with_suffix(".html")
    html.write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><title>River Arcade</title><style>'
        f'@page{{size:{paper};margin:0}}body{{margin:0}}svg{{display:block;text-rendering:geometricPrecision}}'
        '@media screen{svg{max-width:100%;height:auto}}'
        + "".join(css) + "</style><body>" + svg + "</body></html>"
    )
    page = browser.new_page(offline=True)
    page.goto(html.as_uri())
    assert page.evaluate('''async () => {
        await document.fonts.ready;
        const svg = document.querySelector('svg');
        const view = svg.viewBox.baseVal;
        return [...svg.querySelectorAll('text')].every(node => {
            const {x, y, width, height} = node.getBBox();
            return x >= 25 && y > 0 && x + width <= view.width - 25 && y + height < view.height;
        });
    }'''), source
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    document = cdp.send("DOM.getDocument")["root"]["nodeId"]
    nodes = cdp.send("DOM.querySelectorAll", {"nodeId": document, "selector": "svg text"})["nodeIds"]
    expected = {"Stave-Variable"} if variable else {f"Stave-{style}" for style in STYLES}
    used = set()
    for node in nodes:
        fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
        assert len(fonts) == 1 and fonts[0]["isCustomFont"], fonts
        used.add(fonts[0]["postScriptName"])
    assert used == expected, used
    page.pdf(path=pdf, prefer_css_page_size=True, print_background=True, tagged=True)
    page.set_viewport_size({"width": 375, "height": 850})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), source
    page.close()
    assert font_names(pdf) == expected
    words = layout(pdf)
    verify_text(source, words, times)
    verify_times(words, times)
    return words


def desktop(source, cuts, directory, times, *, variable, rsvg=None):
    directory.mkdir()
    fonts = directory / "fonts"
    fonts.mkdir()
    for style in (("Variable",) if variable else STYLES):
        name = f"{style}.ttf"
        shutil.copyfile(cuts / name, fonts / name)
    rules = ""
    svg = source
    if rsvg:
        svg = directory / source.name
        svg.write_text(source.read_text().replace(
            'style="font-feature-settings:', 'font-family="Stave Schedule" style="font-feature-settings:',
        ))
        rules = """<alias><family>Stave Schedule</family><prefer><family>Stave</family></prefer></alias>
        <match target="font">
          <test target="pattern" name="family"><string>Stave Schedule</string></test>
          <edit name="fontfeatures" mode="append"><string>tnum=1</string></edit>
        </match>"""
    config = directory / "fonts.conf"
    config.write_text(
        f"<fontconfig><dir>{escape(str(fonts))}</dir>"
        f"<cachedir>{escape(str(directory))}/cache</cachedir>{rules}</fontconfig>"
    )
    env = dict(os.environ, FONTCONFIG_FILE=str(config), INKSCAPE_PROFILE_DIR=str(directory / "profile"))
    pdf = directory / source.with_suffix(".pdf").name
    if rsvg:
        args = [rsvg, "--format=pdf", f"--output={pdf}", svg]
    else:
        args = ["inkscape", source, f"--export-filename={pdf}"]
    subprocess.run(args, env=env, check=True)
    names = font_names(pdf)
    if variable:
        # Cairo embeds some non-default weights as CFF instead of using the variable name.
        assert "Stave-Variable" in names and len(names) >= 4, names
        assert all(name == "Stave-Variable" or name.startswith("CairoFont-") for name in names), names
    else:
        assert names == {f"Stave-{style}" for style in STYLES}, names
    words = layout(pdf)
    verify_text(source, words, times, desktop=rsvg is None)
    if rsvg:
        verify_times(words, times)
    return words


def verify_spacing(before, after):
    changed = []
    for old, new in zip(before, after, strict=True):
        assert old[0] == new[0]
        if old != new:
            changed.append(new[0])
            assert old[1:3] == new[1:3] and old[-1] == new[-1], (old, new)
            assert 0 < new[3] - old[3] < 0.4, (old, new)
    assert changed == ["TOWERS"], changed


def bundle(root, trial, sources):
    rights = trial / "Revision/Cuts/RIGHTS.txt"
    kit = trial / "Stave-Review.html"
    paths = [rights, kit]
    for source in sources:
        paths.extend([source, source.with_suffix(".html"), source.with_suffix(".pdf")])
    with ZipFile(root / "Stave-Publication-Review.zip", "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, arcname=path.name)
        archive.writestr("README.md", """# Stave publication review

Open the HTML pages locally to view and print with the embedded fonts.
The PDFs keep the schedule times searchable.

Open `Stave-Review.html` to audition the family. To edit the master
drawings, run `glyphry unpack Stave-Review.html Stave-Source`. The
exported UFOs and Designspace are in `Stave-Source/Cuts/Sources`.
To edit the SVGs in a desktop app, load the matching Stave fonts first.
Use the searchable PDFs when the schedule must be copied as text.

Keep `RIGHTS.txt` with the private proof.
""")


def replay(trial, root, rsvg=None):
    root.mkdir()
    first, revised, walk = editions(root)
    before, after = [trial / edition / "Cuts" for edition in ("Before", "Revision")]
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        chromium(browser, first, before, root / "First.pdf", FIRST_TIMES, variable=False)
        control = chromium(browser, revised, before, root / "Control.pdf", TIMES, variable=True)
        axis = chromium(browser, revised, after, root / "Variable.pdf", TIMES, variable=True)
        verify_spacing(control, axis)
        latest = chromium(browser, revised, after, root / "River-Arcade-Poster.pdf", TIMES, variable=False)
        # Named instances avoid the Type 3 bounds Chromium emits for the variable font.
        for variable, static in zip(axis, latest, strict=True):
            assert variable[0] == static[0]
            assert all(abs(variable[i] - static[i]) < 0.1 for i in (1, 3)), (variable, static)
        chromium(browser, walk, after, root / "River-Arcade-Walk.pdf", TIMES, variable=False)
    desktop(revised, after, root / "Desktop-Poster", TIMES, variable=False)
    desktop(walk, after, root / "Desktop-Walk", TIMES, variable=True)
    if rsvg:
        desktop(revised, after, root / "Native-Poster", TIMES, variable=False, rsvg=rsvg)
        desktop(walk, after, root / "Native-Walk", TIMES, variable=True, rsvg=rsvg)
    bundle(root, trial, (revised, walk))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path, help="private revision from revision.py")
    parser.add_argument("output", type=Path, help="new directory for the publication PDFs and editable SVGs")
    parser.add_argument("--rsvg", type=Path, help="also print searchable native PDFs with rsvg-convert")
    args = parser.parse_args()
    replay(args.trial.resolve(), args.output.resolve(), args.rsvg)
