"""Assemble the same portable editor for a local file or the collection site."""
import json
from pathlib import Path

from ..fonts import ROOT, Fault
from ..outlines import outline_source
from ..webfont import encoder_script


HERE = Path(__file__).parent
LOG = "O0-17   1.08 m"
CONTROL = "EAST 24"


def tide_brief():
    """Trusted kit content shared by the hosted editor and the pinned runner."""
    card = (HERE / "tide.svg").read_text(encoding="utf8")
    return {"log": LOG, "control": CONTROL,
            "filename": "East-Pier.svg", "card": card.replace("{{log}}", LOG).replace("{{control}}", CONTROL),
            "instructions": [
                "East Pier / Tide log", "",
                "Open proof.html to compare these lines at 16 px. Look for the zero next to O.",
                LOG, CONTROL, "",
                "If you can install fonts, try this family in a document you can save.",
                "Use the two lines above or edit East-Pier.svg. Save and reopen the document.",
                "Check the selected family and compare both lines against the proof.",
                "For a revision, open the .beck file at https://type.rmbk.me/workbench/?challenge=tide",
                "and use a new name before exporting so both versions remain available.",
                "After a week, did either of you choose it for another task? One reply per pair is enough.",
                "Optional feedback at https://type.rmbk.me/challenge/#follow-up", "",
            ]}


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
    return script(source or outline_source(), projects, {"tide": tide_brief()})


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
    # Keep the standalone editor independent of the collection and its routes.
    hosted = ["<!--field-bar-->", "<!--handoff-->", "<!--share-export-->", "/*sharing*/"]
    if site:
        bar, dialog = (HERE / "handoff.html").read_text(encoding="utf8").split("<!--dialog-->")
        slots["/*style*/"] += (HERE / "handoff.css").read_text(encoding="utf8")
        parts = [HERE / "links.js", ROOT / "families/cover/return.js", HERE / "handoff.js"]
        sharing = "\n".join(part.read_text(encoding="utf8") for part in parts)
        sharing += "\nconst fieldExamples = " + inline(tide_brief()) + ";"
        button = '<button id="share-export" hidden>Share font →</button>'
        slots.update(zip(hosted, [bar, dialog, button, sharing], strict=True))
    else:
        slots.update(dict.fromkeys(hosted, ""))
    html = (HERE / "index.html").read_text(encoding="utf8")
    for key, content in slots.items():
        if html.count(key) != 1:
            raise Fault("TEMPLATE_SLOT", slot=key)
        html = html.replace(key, content)
    return out.add(path or ("site/workbench/index.html" if site else "workbench.html"), html.encode())
