"""Generate specimens, collection rows and discovery links from the staged kits."""
from html import escape
import json
from pathlib import Path
from string import Template

from fontTools.pens.svgPathPen import SVGPathPen

from toolkit.fonts import read_font, sha256


HERE = Path(__file__).parent
EDITIONS = {
    "survey-pike": ("Survey", "Field mono", "1l05g.", "Station O0-l15   Log 05", "Pike Lake   0.51 m"),
    "saltmarsh-ledger": ("Ledger", "Ledger mono", "0", "O00-100   100.00", "Room 007   09:00"),
}


def artwork(font, order):
    """Trace the actual exported outlines. Layer successive impressions like the cover."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    defs, controls = [], []
    for i, char in enumerate(order):
        glyph = glyphs[cmap[ord(char)]]
        pen = SVGPathPen(glyphs)
        glyph.draw(pen)
        outline = font["glyf"][cmap[ord(char)]]
        # A punctuation mark is allowed to fill its own plate.
        factor = min(570 / (outline.xMax - outline.xMin), 685 / (outline.yMax - outline.yMin))
        x = (outline.xMin + outline.xMax) / 2
        y = (outline.yMin + outline.yMax) / 2
        defs.append(f'<path id="cut-{i}" d="{pen.getCommands()}" '
                    f'transform="translate(390 505) scale({factor:.6f} -{factor:.6f}) translate({-x} {-y})"/>')
        if len(order) > 1:
            controls.append(f'<button data-cut="{i}" aria-pressed="{str(i == 0).lower()}" '
                            f'aria-label="Show {escape(char)}">{escape(char)}</button>')
    layers = [f'<use href="#cut-0" transform="translate({9*n} {-6*n})"/>' for n in range(19, -1, -1)]
    return ''.join(defs), ''.join(layers), ''.join(controls)


def render(out, catalog):
    rows = []
    for slug, (face, role, order, example, reading) in EDITIONS.items():
        data = catalog["fonts"][slug]
        name = data["name"]
        files = data["files"]
        other = next(key for key in EDITIONS if key != slug)
        with read_font(out.files[Path("site") / files["ttf"]["url"]]) as font:
            assert set(order) == set(data["edited"])
            cuts, layers, choices = artwork(font, order)
        def filename(key):
            return Path(files[key]["url"]).name

        page = Template((HERE / "field.html").read_text(encoding="utf8")).substitute(
            slug=slug, name=name, role=role, cuts=cuts, layers=layers, choices=choices,
            number="01" if face == "Survey" else "02", other=other, other_name=catalog["fonts"][other]["name"],
            description=escape(data["description"]), sample=escape(data["sample"]), example=escape(example),
            reading=escape(reading), customize=data["customize"],
            changes=("Look for changes to <strong>1 l 0 5 g</strong> and the decimal point."
                     if len(order) > 1 else "Only the zero changes."),
            ttf=filename("ttf"), woff=filename("woff2"), kit=filename("kit"), project=filename("project"),
            mark=(HERE / "monogram.html").read_text(encoding="utf8"),
            css=(HERE / "field.css").read_text(encoding="utf8"), js=(HERE / "field.js").read_text(encoding="utf8"))
        out.add(f"site/{slug}/index.html", page.encode())
        rows.append(f'''<div class="field-row {slug}">
      <a class="field-name" href="{slug}/"><span class="preview">{name}</span>
        <span class="role">{role}</span></a>
      <div class="field-actions">
        <a href="{slug}/" aria-label="Try {name}">Try</a>
        <a href="{data['customize']}" aria-label="Customize {name}">Customize</a>
        <a href="{files['kit']['url']}" aria-label="Download {name} ZIP" download>ZIP ↓</a>
      </div>
    </div>''')
    return "\n".join(rows)


def discover(out, catalog):
    # List only this build's assets. The Pages tree can retain old cached fonts.
    catalog["challenge"] = {"brief": "challenge/", "editor": "workbench/?challenge=tide",
                            "followUp": "challenge/#follow-up"}
    catalog["families"] = {}
    for slug in ("pairwise", "wayline", "wayline-narrow", "signal"):
        entry = {"specimen": slug + "/"}
        for path, data in out.files.items():
            if path.parent == Path("site") / slug and path.suffix == ".zip":
                entry["kit"] = {"url": path.relative_to("site").as_posix(),
                                "bytes": len(data), "sha256": sha256(data)}
        catalog["families"][slug] = entry
    out.add("site/fonts.json", (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode())
    out.add("site/llms.txt", b"""# Beck Type

> Make and compare fonts locally. Use the skill for setup, editing and delivery.

- [Agent skill](https://type.rmbk.me/skill.md)
- [Font downloads and SHA-256 digests](https://type.rmbk.me/fonts.json)
- [Browser workbench](https://type.rmbk.me/workbench/)
- [15-minute font challenge](https://type.rmbk.me/challenge/)
- [Survey Pike](https://type.rmbk.me/survey-pike/)
- [Saltmarsh Ledger](https://type.rmbk.me/saltmarsh-ledger/)
- [Pairwise](https://type.rmbk.me/pairwise/)
- [Wayline](https://type.rmbk.me/wayline/)
- [Wayline Narrow](https://type.rmbk.me/wayline-narrow/)
- [Signal](https://type.rmbk.me/signal/)
- [Repository](https://github.com/uburuntu/beck-type)
""")
