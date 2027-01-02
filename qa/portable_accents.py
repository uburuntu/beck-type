"""Follow a suggested seat into a mapped font and a shared-base revision."""

import argparse
from base64 import b64encode
from html import escape
from io import BytesIO
import json
from pathlib import Path
import platform
import subprocess

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
import uharfbuzz as hb


NAMES = {
    "tilde": ["eễe", "ee\u0302\u0303e", "eê\u0303e"],
    "dot": ["eệe", "ee\u0323\u0302e", "eê\u0323e"],
}
CONTROLS = ["x\u0303x", "x\u0323x", "ee", "e0e"]


def sheet(final=(), base_top=400, tilde=(0, 0), dot=(0, 0)):
    def use(part, x=0, y=0):
        return f'<use href="#{part}" transform="translate({x} {y})"/>'

    def group(c, body, width=480):
        return f'<g data-chars="{c}" data-width="{width}">{body}</g>'

    e = use("base")
    roof = use("roof", 75)
    tilde_ink = use("tilde", *tilde)
    dot_ink = use("dot", *dot)
    combined = {"ễ": e + roof + tilde_ink, "ệ": e + roof + dot_ink, "ẹ": e + dot_ink}
    groups = [
        group("e", e), group("ê", e + roof),
        group("x", '<path d="M105 400H335V680H105Z"/>'),
        group("0", '<rect x="30" y="400" width="330" height="280"/>'),
        group("\u0302", use("roof"), 260), group("\u0303", use("tilde"), 260),
        group("\u0323", use("dot"), 260),
    ]
    return f'''<svg xmlns="http://www.w3.org/2000/svg"><defs>
    <path id="base" d="M70 {base_top}H370V520H310V470H130V500H300V630H370V665H70Z"/>
    <path id="roof" d="M65 370L145 300L225 370L190 370L145 337L105 370Z"/>
    <path id="tilde" d="M75 500L128 476L163 497L210 472V503L162 526L125 506L75 530Z"/>
    <rect id="dot" x="120" y="460" width="50" height="44"/>
    </defs>{''.join(groups)}{''.join(group(c, combined[c]) for c in final)}</svg>'''


def shape(font, text):
    shaper = hb.Font(hb.Face(font.read_bytes()))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(shaper, buf)
    return [(g.codepoint, p.x_offset, p.y_offset, p.x_advance)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def footprint(font, word):
    shaped = shape(font, word)
    assert all(g[0] for g in shaped), (word, shaped)
    widths = [g[-1] for g in shaped if g[-1]]
    return sum(widths), widths


def paint(page, font, words, size, *, fallback=False):
    font_url = b64encode(font.read_bytes()).decode("ascii")
    rows = "".join(f'<div><span>{escape(word)}</span></div>' for word in words)
    family = "serif" if fallback else "Trial, serif"
    page.set_content(f'''<style>
    @font-face {{font-family:Trial;src:url(data:font/ttf;base64,{font_url})}}
    body {{margin:0;color:black;background:white;font:{size}px/{size * 1.5}px {family};font-kerning:normal}}
    div {{width:{size * 3}px; padding-inline:8px;}}
    </style>{rows}''')
    page.evaluate("document.fonts.ready")


def ink_shape(png):
    with Image.open(BytesIO(png)) as image:
        ink = ImageChops.invert(image.convert("L"))
    bounds = ink.getbbox()
    assert bounds
    cropped = ink.crop(bounds)
    return cropped.size, cropped.tobytes()


def render(fonts, webkit):
    results = {"control_raster_changes": {}, "shaping_only_fallback": {}}
    with sync_playwright() as pw:
        for engine in ([pw.chromium, pw.webkit] if webkit else [pw.chromium]):
            browser = engine.launch()
            page = browser.new_page(viewport={"width": 360, "height": 900}, offline=True)
            cdp = None
            if engine.name == "chromium":
                cdp = page.context.new_cdp_session(page)
                cdp.send("DOM.enable")
                cdp.send("CSS.enable")
            words = [*NAMES["tilde"], *NAMES["dot"], *CONTROLS, "@"]
            isolated = [word[1:-1] for word in words[:6]]

            def pixels():
                return [row.screenshot() for row in page.locator("div").all()]

            def faces():
                if cdp is None:
                    return None
                doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
                nodes = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "span"})["nodeIds"]
                return [cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"] for node in nodes]

            def custom_only(row):
                return len(row) == 1 and row[0]["isCustomFont"] and row[0]["familyName"] == "Accent Relay"

            changes = {}
            shaping_only = {}
            for size in (24, 64):
                paint(page, fonts["mapped"], words, size, fallback=True)
                fallback_ink = pixels()
                paint(page, fonts["seats"], words, size)
                seated = pixels()
                if cdp is not None and size == 64:
                    results["unmapped_chromium_uses_only_trial"] = [custom_only(f) for f in faces()[:6]]
                paint(page, fonts["mapped"], words, size)
                mapped = pixels()
                assert len(set(mapped[:3])) == len(set(mapped[3:6])) == 1
                # A missing glyph may sit on the webfont's baseline.
                assert ink_shape(mapped[-1]) == ink_shape(fallback_ink[-1])
                assert all(a != b for a, b in zip(mapped[:6], fallback_ink[:6]))
                if cdp is not None:
                    mapped_faces = faces()
                    assert all(custom_only(f) for f in mapped_faces[:-1]), mapped_faces
                    assert not any(f["isCustomFont"] for f in mapped_faces[-1]), mapped_faces[-1]
                paint(page, fonts["recipient"], words, size)
                revised = pixels()
                assert len(set(revised[:3])) == len(set(revised[3:6])) == 1
                assert all(a != b for a, b in zip(revised[:6], mapped[:6]))
                changes[size] = [i + 1 for i, (a, b) in enumerate(zip(revised[6:10], mapped[6:10])) if a != b]
                assert seated[-1] == revised[-1] == mapped[-1]
                if cdp is not None:
                    assert all(custom_only(f) for f in faces()[:-1])

                paint(page, fonts["mapped"], isolated, size, fallback=True)
                system_shapes = [ink_shape(png) for png in pixels()]
                paint(page, fonts["seats"], isolated, size)
                seat_shapes = [ink_shape(png) for png in pixels()]
                shaping_only[size] = [
                    word for word, seated_ink, system_ink in zip(isolated, seat_shapes, system_shapes, strict=True)
                    if seated_ink == system_ink
                ]
                paint(page, fonts["mapped"], isolated, size)
                assert all(ink_shape(png) != system for png, system in zip(pixels(), system_shapes, strict=True))
            results["control_raster_changes"][engine.name] = changes
            results["shaping_only_fallback"][engine.name] = shaping_only
            results[engine.name] = browser.version
            browser.close()
    return results


def trial(root, webkit):
    def run(*args, reject=False):
        proc = subprocess.run(["glyphry", *args], cwd=root, capture_output=True, text=True)
        assert bool(proc.returncode) == reject, (args, proc.stdout, proc.stderr)
        return json.loads(proc.stdout or proc.stderr)

    def save(path, value):
        (root / path).write_text(json.dumps(value, ensure_ascii=False))
        return path

    def art(name, value):
        (root / name).write_text(value)
        return name

    def preview(project, edits, name):
        run("preview", project, edits, "--fonts", name)
        return root / name / "AccentRelay.ttf"

    project = "face"
    run("init", project, "Accent Relay", "--outline", "--empty")
    initial = art("initial.svg", sheet())
    kern = save("pairs.json", {"ee": -9, "eê": -5})
    edit = save("draw.json", run("propose", project, "--sheet", initial, "--tabular", "0", "--kern", kern))
    run("apply", project, edit)
    samples = save("names.json", [*NAMES["tilde"], *NAMES["dot"], *CONTROLS])
    inventory = run("attach", project, "--samples", samples)
    recipe = save("recipe.json", inventory["draft"])
    seats = run("attach", project, recipe)
    edit = save("seats.json", seats)
    seated = preview(project, edit, "seats")
    run("apply", project, edit)
    assert seated.read_bytes() == (root / project / seated.name).read_bytes()
    assert footprint(seated, "eễe") == (1435, [475, 480, 480])
    assert 0x1EC5 not in TTFont(seated).getBestCmap()

    retained = [a for a in seats[-1]["attachments"] if a["on"] == "x"]
    assert {a["mark"] for a in retained} == {"\u0303", "\u0323"}

    def offset(mark):
        a = next(a for a in seats[-1]["attachments"] if a["on"] == "ê" and a["mark"] == mark)
        return a["at"][0] - a["anchor"][0], a["anchor"][1] - a["at"][1]

    offsets = {"tilde": offset("\u0303"), "dot": offset("\u0323")}
    explicit = save("retained.json", retained)
    direct = art("missing-intermediate.svg", sheet("ễệ", **offsets))
    direct_art = save("direct-art.json", run("propose", project, "--sheet", direct, "--from", initial))
    broken = save("broken.json", run("attach", project, explicit, "--review", direct_art))
    control = preview(project, broken, "missing-intermediate")
    assert footprint(control, "eễe")[0] == 1440
    assert shape(control, NAMES["dot"][0]) != shape(control, NAMES["dot"][1])

    complete = art("complete.svg", sheet("ễệẹ", **offsets))
    pairs = save("carry.json", {"eễ": -5})
    direct_art = save("complete-art.json", run("propose", project, "--sheet", complete, "--from", initial, "--kern", pairs))
    edit = save("ready.json", run("attach", project, explicit, "--review", direct_art))
    mapped = preview(project, edit, "mapped")
    run("apply", project, edit)
    assert mapped.read_bytes() == (root / project / mapped.name).read_bytes()
    assert footprint(mapped, "eễe") == footprint(seated, "eễe")
    run("pack", project, "editable.html")
    run("unpack", "editable.html", "recipient")
    reopened = root / "recipient" / mapped.name
    assert reopened.read_bytes() == mapped.read_bytes()
    run("redraw", "recipient", "--sheet", "reopened.svg")
    after = art("second.svg", (root / "reopened.svg").read_text().replace("M70 400H370", "M70 392H370"))
    change = save("revision.json", run("propose", "recipient", "--sheet", after, "--from", "reopened.svg"))
    revised = preview("recipient", change, "second")
    assert run("apply", "recipient", change)["targets"] == ["e", "ê", "ẹ", "ễ", "ệ"]
    assert revised.read_bytes() == reopened.read_bytes()
    run("apply", "recipient", edit, reject=True)

    for font in (mapped, revised):
        with TTFont(font) as tt:
            cmap = tt.getBestCmap()
            assert all(ord(c) in cmap for c in "eêễệẹ\u0302\u0303\u0323")
            with TTFont(seated) as original:
                old_cmap = original.getBestCmap()
                for c in "0x\u0302\u0303\u0323":
                    before, after = old_cmap[ord(c)], cmap[ord(c)]
                    assert tt["hmtx"][after] == original["hmtx"][before]
                    assert tt["glyf"][after] == original["glyf"][before]
        report = run("inspect", font, "--samples", samples)
        assert report["complete"] and not report["different_layout"], report["different_layout"]
        for words in NAMES.values():
            assert len({tuple(shape(font, word)) for word in words}) == 1
        assert [shape(font, word) for word in CONTROLS] == [shape(seated, word) for word in CONTROLS]
    assert all(footprint(revised, w[0]) == footprint(mapped, w[0]) for w in NAMES.values())
    return {"os": platform.system(), "harfbuzz": hb.version_string(), **render({"seats": seated, "mapped": mapped, "recipient": revised}, webkit)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    parser.add_argument("--webkit", action="store_true", help="also check the installed Playwright WebKit")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    print(json.dumps(trial(root, args.webkit)))
