"""A self-contained, unhinted Cyrillic proof. No installed fonts or browser fallback."""
from contextlib import ExitStack
from html import escape
from pathlib import Path
import unicodedata

from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

from .compare import _path, compare
from .project import Problem
from .repertoire import PROFILES, coverage
from .shaping import _face, _shape
from .validation import read


_STYLE = """
*{box-sizing:border-box}
body{margin:0 auto;padding:32px clamp(16px,5vw,76px);max-width:1260px;background:#faf9f4;color:#222826;
font:16px/1.5 system-ui,sans-serif;--rule:#cdcfc7;--accent:#116051}
header,footer{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}
header{border-top:4px solid var(--accent);padding-top:12px;color:var(--accent)}
header,h3,small{font:600 12px/1.5 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase}
h1,h2{font:normal clamp(44px,6vw,76px)/1 Georgia,serif;letter-spacing:-.04em;margin:.55em 0 .3em}
h2{font-size:clamp(34px,4vw,52px);margin-top:0}
p{max-width:76ch;margin:.4em 0 .9em;color:#4b524f}
section,footer{border-top:2px solid #263632;margin-top:32px;padding-top:24px}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(16px,4vw,60px)}
.pair>div{overflow-wrap:anywhere;min-width:0}
.identity{margin:24px 0;background:#e4efe8;padding:18px}
strong{display:block;font-size:20px}
code{font-size:12px}
small,h3{color:var(--accent)}
h3{margin:0 0 12px}
.row{border-top:1px solid var(--rule);padding:18px 0;break-inside:avoid}
.line{display:flex;flex-wrap:wrap;align-items:center;gap:.15em .4em;font-size:clamp(26px,3vw,40px)}
svg{max-width:100%;height:auto;fill:currentColor}
.letters .line{display:grid;font-size:clamp(32px,3.9vw,54px);gap:.08em;
grid-template-columns:repeat(auto-fill,minmax(1.35em,1fr));justify-items:center}
.letters .gap{padding:2px 0;text-align:center;font-size:10px}
.control .line{font-size:24px}
.gap{font:600 12px/1.5 system-ui,sans-serif;background:#f7e6db;color:#8c321c;padding:3px 6px;overflow-wrap:anywhere}
summary{cursor:pointer;font-weight:600;color:var(--accent);padding:14px 0}
details{border-top:1px solid var(--rule)}
footer{font-size:14px}
.side{display:none}.identity .side,.score .side{display:block}
@media(max-width:620px){.pair{grid-template-columns:1fr}.side{display:block}.row{padding:14px 0}}
@media print{body{background:white;padding:0}section{break-before:page}section:first-of-type{break-before:auto}}
"""


def _word(font, word, lang, gaps, local):
    # Distinguish missing direct mappings from usable canonical composition.
    missing = [f"U+{ord(c):04X}" for c in dict.fromkeys(word)
               if c in gaps or not font.get_nominal_glyph(ord(c))]
    if missing and any(c in gaps or not font.get_nominal_glyph(ord(c))
                       for c in unicodedata.normalize("NFC", word)):
        return f'<span class="gap">Missing {" · ".join(missing)}</span>'
    note = f'<small>Composed without direct {" · ".join(missing)}</small>' if missing else ""
    run = _shape(font, word, lang, "locl", local)
    if not run or any(not 0 < g["gid"] < font.face.glyph_count for g in run):
        return '<span class="gap">Missing shaped glyph</span>'
    paths = []
    x = 0
    for glyph in run:
        pen = SVGPathPen(None, ntos=lambda n: f"{n:.8g}")
        font.draw_glyph_with_pen(glyph["gid"], pen)
        dx, dy = glyph["offset"]
        drawing = pen.getCommands()
        if not drawing:
            return '<span class="gap">No visible drawing</span>'
        paths.append(f'<path transform="translate({x + dx} {dy})" d="{escape(drawing)}"/>')
        x += glyph["advance"][0]
    em = font.face.upem
    if x <= 0:
        return '<span class="gap">No visible advance</span>'
    # The shared em sets the display size. Keep accents and overhangs visible.
    return (f'<svg role="img" aria-label="{escape(word)}" viewBox="0 {-1.16*em:g} {x} {1.52*em:g}" '
            f'width="{x/em:.6g}em" overflow="visible"><g transform="scale(1 -1)">'
            + "".join(paths) + "</g></svg>" + note)


def _pair(items):
    return '<div class="pair">' + "".join(
        f'<div role="group" aria-label="{role}"><small class="side">{role}</small>{item}</div>'
        for role, item in zip(("Before", "After"), items, strict=True)
    ) + "</div>"


def _changed(fonts, missing, alphabet):
    def drawing(font, gaps, c):
        if c not in gaps:
            gid = font.get_nominal_glyph(ord(c))
            if gid:
                return _path(font, gid), font.get_glyph_h_advance(gid)

    return [c for c in alphabet if drawing(fonts[0], missing[0], c) != drawing(fonts[1], missing[1], c)]


def _language(sources, fonts, lang):
    info = [coverage(source, lang) for source in sources]
    profile = PROFILES[lang]
    if not any(item["covered"] for item in info):
        raise Problem("PROOF_EMPTY", language=lang)
    gaps = [{g["character"] for g in item["missing"] + item["review"]["optional_missing"]} for item in info]

    def row(title, words, kind="", local=True, faces=fonts):
        items = []
        for font, missing in zip(faces, gaps, strict=True):
            svg = "".join(_word(font, word, lang, missing, local) for word in words)
            items.append(f'<div class="line" lang="{lang}">{svg}</div>')
        return f'<div class="row {kind}"><h3>{title}</h3>{_pair(items)}</div>'

    def score(item):
        label = f'{item["covered"]} / {item["required"]} letters'
        if item["missing"]:
            label += ' · <span class="gap">Missing ' + " ".join(g["codepoint"] for g in item["missing"]) + "</span>"
        if item["review"]["optional_missing"]:
            codes = " · ".join(g["codepoint"] for g in item["review"]["optional_missing"])
            label += f"<br><small>Optional direct mappings · Missing {codes}</small>"
        return f"<p>{label}</p>"

    alphabet = profile["alphabet"]
    changed = _changed(fonts, gaps, alphabet)
    parts = [f'<section><h2>{profile["name"]}</h2><p>{profile["guidance"]}</p>',
             f'<div class="score">{_pair(map(score, info))}</div>']
    if changed:
        parts.append(row(f"Changed letters at default settings · {len(changed)}", changed, "letters"))
    else:
        parts.append("<p>No mapped letter or advance changes in this alphabet at default settings.</p>")
    parts.append(row("In words", profile["sample"].split()))
    parts.append(row("Control", profile["control"].split(), "control"))
    parts.append(row("Localized forms · locl on", ["бгдпт"]))
    parts.append(row("Localized forms · locl off", ["бгдпт"], local=False))
    pairs = profile["decompositions"]
    marks = [c for c in profile["optional"] if unicodedata.combining(c) and c not in "".join(pairs.values())]
    parts.append(row("Composed and decomposed forms · stress marks",
                     [a + b for a, b in pairs.items()] + ["а" + c for c in marks]))
    weights = [next((a for a in font.face.axis_infos if a.tag == "wght"), None) for font in fonts]
    if all(weights):
        low, high = max(a.min_value for a in weights), min(a.max_value for a in weights)
        for value in (low, high):
            if low < high and not all(a.default_value == value for a in weights):
                instances = [hb.Font(font.face) for font in fonts]
                for font in instances:
                    font.set_variations({"wght": value})
                parts.append(row(f"Weight {value:g}", profile["sample"].split(), faces=instances))
    parts.append("<details><summary>Full alphabet and additional characters</summary>")
    parts.append(row("Uppercase and lowercase", alphabet, "control"))
    parts.append(row("Additional characters", ["а" + c if unicodedata.combining(c) else c
                                               for c in profile["optional"]], "control"))
    parts.append("</details></section>")
    return "".join(parts)


def render(before: Path, after: Path, languages: list[str]) -> str:
    """Draw selected review samples locally. Never embed source paths or executable content."""
    if not languages or any(lang not in PROFILES for lang in languages):
        raise Problem("PROOF_LANGUAGE", available=list(PROFILES))
    with ExitStack() as stack:
        sources, labels = [], []
        try:
            for path in (before, after):
                font, sha = read(path)
                sources.append(stack.enter_context(font))
                name = escape(font["name"].getBestFullName() or "Unnamed font")
                labels.append(f'<strong>{name}</strong><code title="{sha}">SHA-256 {sha[:16]}…</code>')
            # read() validated these immutable input bytes. Only compressed
            # web fonts need conversion before HarfBuzz can draw them.
            fonts = [hb.Font(_face(font) if font.flavor else hb.Face(font.reader.file.getvalue()))
                     for font in sources]
            delta = compare(*sources)
            sections = "".join(_language(sources, fonts, lang) for lang in languages)
        except Problem:
            raise
        except Exception as exc:
            raise Problem("PROOF_INVALID", reason=type(exc).__name__) from exc
    counts = delta["counts"]
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Cyrillic review · Beck Type</title><style>{_STYLE}</style>
<body><header><span>Beck Type</span><span>Offline proof</span></header>
<main><h1>Cyrillic review</h1>
<div class="identity">{_pair(labels)}</div>
<h3>Across both fonts · Sampled locations {len(delta["locations"])}</h3>
<p>{counts["added"]} characters added · {counts["removed"]} removed · {counts["outlines"]} changed outlines
· {counts["advances"]} changed advances</p>
{sections}</main>
<footer>HarfBuzz {hb.version_string()} · Unhinted outlines, no fallback. Check spacing within each word.
Words are shaped separately. Missing labels include blank outlines and unmapped marks.</footer></body></html>"""
