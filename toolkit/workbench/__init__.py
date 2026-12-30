"""Assemble the same portable editor for a local file or the collection site."""
import json
from pathlib import Path

from ..fonts import ROOT, Fault
from ..outlines import outline_source
from ..webfont import encoder_script


HERE = Path(__file__).parent


def build(out, *, site=False):
    source = outline_source()
    slots = {
        "<!--mark-->": (ROOT / "families/cover/monogram.html").read_text(encoding="utf8"),
        "<!--identity-->": ('<a href="../">Beck Type</a>' if site else "Beck Type"),
        "/*style*/": (HERE / "workbench.css").read_text(encoding="utf8"),
        "/*source*/null": json.dumps(source, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c"),
        "/*encoder*/": encoder_script(),
    }
    for path in ("outlines.js", "design-kit.js", "workbench/geometry.js", "workbench/editor.js"):
        slots["/*" + path + "*/"] = (HERE.parent / path).read_text(encoding="utf8")
    html = (HERE / "index.html").read_text(encoding="utf8")
    for key, content in slots.items():
        if html.count(key) != 1:
            raise Fault("TEMPLATE_SLOT", slot=key)
        html = html.replace(key, content)
    return out.add("site/workbench/index.html" if site else "workbench.html", html.encode())
