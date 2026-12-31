"""Check a Glyphry grid family independently with FontTools and HarfBuzz.

.venv/bin/python tools/check_family.py OUT Sprigpost Regular Bold --text 'Post Ёж 12'
Add --fontconfig for Linux matching, --chromium /usr/bin/chromium for installed
rendering and --css OUT/family.css for web rendering. Browser checks also need
Playwright. No system installation, network service or screenshots required.
"""

import argparse
from contextlib import closing
from html import escape
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
import uharfbuzz as hb


# name ID 2, usWeightClass, CSS style, fsSelection (including USE_TYPO_METRICS), macStyle
STYLES = {
    "Regular": ("Regular", 400, "normal", 192, 0),
    "Bold": ("Bold", 700, "normal", 160, 1),
    "Italic": ("Italic", 400, "italic", 129, 2),
    "BoldItalic": ("Bold Italic", 700, "italic", 161, 3),
}


def expect(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label} expected {expected!r}, got {actual!r}")


def check_file(path, family, style, text):
    label, weight, slant, selection, mac = STYLES[style]
    ps = path.stem
    with TTFont(path) as font:
        names = {1: family, 2: label, 3: f"1.000;NONE;{ps}", 4: f"{family} {label}", 6: ps}
        for platform in [(1, 0, 0), (3, 1, 0x409)]:
            for key, value in names.items():
                record = font["name"].getName(key, *platform)
                expect(f"{ps} name {key} on {platform}", record and record.toUnicode(), value)
        # Preferred names can override a correct legacy pair.
        for record in font["name"].names:
            if record.nameID in (16, 17, 21, 22):
                expected = family if record.nameID in (16, 21) else label
                expect(f"{ps} name {record.nameID}", record.toUnicode(), expected)
        expect(f"{ps} weight", font["OS/2"].usWeightClass, weight)
        expect(f"{ps} fsSelection", font["OS/2"].fsSelection, selection)
        expect(f"{ps} macStyle", font["head"].macStyle, mac)
        run, rise = font["hhea"].caretSlopeRun, font["hhea"].caretSlopeRise
        expect(f"{ps} slanted caret", run != 0, slant == "italic")
        angle = -math.degrees(math.atan2(run, rise))
        # post.italicAngle is stored as a signed 16.16 fixed-point number.
        if rise <= 0 or abs(font["post"].italicAngle - angle) > 1 / 65536:
            raise ValueError(f"{ps} inconsistent italic angle and caret slope")

    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    face = hb.Face(path.read_bytes())
    hb.shape(hb.Font(face), buffer)
    if not buffer.glyph_infos or any(g.codepoint == 0 for g in buffer.glyph_infos):
        raise ValueError(f"{ps} cannot shape {text!r} without missing glyphs")
    # A 64px em gives a whole pixel count for each 1/16 em grid cell.
    width = sum(g.x_advance for g in buffer.glyph_positions) * 64 / face.upem
    print(f"{ps} names and style OK, HarfBuzz width {width:g}px")
    return width


def isolated_env(folder, paths):
    fonts = folder / "fonts"
    fonts.mkdir()
    for path in paths:
        shutil.copyfile(path, fonts / path.name)
    config = folder / "fonts.conf"
    config.write_text(
        f"<fontconfig><dir>{escape(str(fonts))}</dir>"
        f"<cachedir>{escape(str(folder / 'cache'))}</cachedir></fontconfig>"
    )
    return dict(os.environ, FONTCONFIG_FILE=str(config))


def check_matches(env, family, files):
    for style, path in files.items():
        _, weight, slant, _, _ = STYLES[style]
        pattern = f"{family}:weight={'bold' if weight == 700 else 'regular'}"
        pattern += f":slant={'italic' if slant == 'italic' else 'roman'}"
        found = subprocess.check_output(["fc-match", "-f", "%{file}", pattern], env=env, text=True)
        expect(f"fontconfig {pattern}", Path(found).name, path.name)
        print(f"fontconfig {pattern} -> {path.name}")


def browser_check(args, env, files, widths):
    from playwright.sync_api import sync_playwright

    origin = "https://family.test/"
    assets = {origin + path.name: path for path in files.values()}
    loaded = set()
    if args.css:
        assets[origin + "family.css"] = args.css

    def serve(route):
        url = route.request.url
        if url == origin:
            return route.fulfill(
                content_type="text/html", body="<!doctype html><meta charset=utf-8>"
            )
        if url in assets:
            loaded.add(url)
            return route.fulfill(path=assets[url])
        route.abort()

    with (
        sync_playwright() as pw,
        closing(pw.chromium.launch(executable_path=args.chromium, env=env)) as browser,
    ):
        page = browser.new_page()
        page.route("**/*", serve)
        page.goto(origin)
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        for style in files:
            _, weight, slant, _, _ = STYLES[style]
            page.evaluate(
                """([id, family, sample, weight, slant]) => {
                const tag = document.createElement("div");
                tag.id = id;
                tag.textContent = sample;
                Object.assign(tag.style, {font: slant + ' ' + weight + ' 64px "' + family + '"',
                    fontSynthesis: "none", whiteSpace: "pre", width: "max-content"});
                document.body.append(tag);
            }""",
                [style, args.family, args.text, weight, slant],
            )
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        for mode in ["installed", "css"] if args.css else ["installed"]:
            if mode == "css":
                page.add_style_tag(url=origin + "family.css")
            page.evaluate("async () => { document.body.offsetWidth; await document.fonts.ready }")
            if mode == "css":
                # A 500 face can still win a 700 query as the nearest available weight.
                declared = page.evaluate("Array.from(document.fonts, f => [f.weight, f.style])")
                expected = [[str(STYLES[s][1]), STYLES[s][2]] for s in files]
                expect("CSS weight and style", sorted(declared), sorted(expected))
            for style, path in files.items():
                selector = "#" + style
                width = page.locator(selector).bounding_box()["width"]
                node = session.send("DOM.querySelector", {"nodeId": root, "selector": selector})
                fonts = session.send("CSS.getPlatformFontsForNode", node)["fonts"]
                actual = [(f["postScriptName"], f["isCustomFont"]) for f in fonts]
                label = f"Chromium {browser.version} {mode} {style}"
                expect(label, actual, [(path.stem, mode == "css")])
                expect(label, width, widths[style])
                print(f"{label} -> {path.stem} {width:g}px")
        if args.css:
            expect("CSS resources", sorted(loaded), sorted(assets))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("family")
    parser.add_argument("styles", choices=STYLES, nargs="+")
    parser.add_argument("--text", help="Single line available in every style")
    parser.add_argument("--fontconfig", action="store_true")
    parser.add_argument("--chromium", metavar="PATH")
    parser.add_argument("--css", type=Path, help="Actual CSS file, requires --chromium")
    args = parser.parse_args()
    if args.css and not args.chromium:
        parser.error("--css requires --chromium")
    if args.family.strip() == "" or not args.family.replace(" ", "").isalnum():
        parser.error("expected a grid family name")
    stem = args.family.replace(" ", "")
    files = {style: args.directory / f"{stem}-{style}.ttf" for style in args.styles}
    if args.text is None:
        with TTFont(next(iter(files.values()))) as font:
            args.text = next(
                (chr(c) for c in sorted(font.getBestCmap()) if not chr(c).isspace()), ""
            )
    if not args.text.strip() or len(args.text.splitlines()) != 1:
        parser.error("supply a visible sample with --text")
    widths = {s: check_file(f, args.family, s, args.text) for s, f in files.items()}
    if args.fontconfig or args.chromium:
        with TemporaryDirectory() as folder:
            env = isolated_env(Path(folder), files.values())
            if args.fontconfig:
                check_matches(env, args.family, files)
            if args.chromium:
                browser_check(args, env, files, widths)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError) as error:
        raise SystemExit(str(error)) from None
