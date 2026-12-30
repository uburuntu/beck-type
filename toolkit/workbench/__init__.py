"""Assemble the same portable editor for a local file or the collection site."""
import json
from pathlib import Path

from ..fonts import ROOT, Fault
from ..outlines import outline_source
from ..webfont import encoder_script


HERE = Path(__file__).parent


def presets():
    """Share public examples between the picker, the catalog and the headless editor."""
    result = {}
    for slug, stem, focus, sample, description in (
        ("survey-pike", "SurveyPike", "1", "Plot O0-l15   5.01 m",
         "A hooked l, a broad foot on 1 and a larger decimal point for field notes."),
        ("saltmarsh-ledger", "SaltmarshLedger", "0", "O0O-07   10.08 m",
         "A heavier slash through zero for codes and columns of figures."),
    ):
        folder = ROOT / "examples/field-notes" / slug
        project = json.loads((folder / (stem + ".beck")).read_bytes())
        if project["name"].replace(" ", "") != stem or focus not in project["edits"]:
            raise Fault("PRESET_MISMATCH", slug=slug)
        result[slug] = dict(project=project, sample=sample, focus=focus, description=description)
    return result


def runner(source=None, designs=None):
    from .agent import script
    projects = {slug: preset["project"] for slug, preset in (designs or presets()).items()}
    return script(source or outline_source(), projects)


def inline(data):
    return json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")


def build(out, *, site=False, source=None, designs=None, path=None):
    source = source or outline_source()
    slots = {
        "<!--mark-->": (ROOT / "families/cover/monogram.html").read_text(encoding="utf8"),
        "<!--identity-->": ('<a href="../">Beck Type</a>' if site else "Beck Type"),
        "/*style*/": (HERE / "workbench.css").read_text(encoding="utf8"),
        "/*source*/null": inline(source),
        "/*presets*/null": inline(designs or presets()),
        "/*encoder*/": encoder_script(),
    }
    for part in ("outlines.js", "design-kit.js", "workbench/geometry.js", "workbench/editor.js"):
        slots["/*" + part + "*/"] = (HERE.parent / part).read_text(encoding="utf8")
    html = (HERE / "index.html").read_text(encoding="utf8")
    for key, content in slots.items():
        if html.count(key) != 1:
            raise Fault("TEMPLATE_SLOT", slot=key)
        html = html.replace(key, content)
    return out.add(path or ("site/workbench/index.html" if site else "workbench.html"), html.encode())
