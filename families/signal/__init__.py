"""Opt-in charts and status symbols with one output glyph per character."""
import re

from families.cover import IDENTITY
from toolkit.fonts import Fault, check_cell_sets
from families.requirements import select
from toolkit.static import StaticFamily
from . import marks

# Independent recognition of exact tokens in mixed text, including malformed neighbors.
PATTERNS = {
    "bars": re.compile(r"(?<!\[)\[(?=[#-]{10}\])#*-*\](?!\])"),
    "sparks": re.compile(r"(?<!\[)\[[0-9]{10}\](?!\])"),
    "status": re.compile(r"(?<!\()\([+!-]\)(?!\))"),
}


def cases():
    bars = ["[" + "#" * n + "-" * (10 - n) + "]" for n in range(11)]
    sparks = ["[0000000000]", "[9999999999]", "[0123456789]", "[9876543210]", "[0909090909]"]
    states = ["(+)", "(-)", "(!)", "(+)(-)(!)"]
    return [*bars, *sparks, *states, *project.catalog["controls"], *project.catalog["lines"],
            "[1234567890][----------](!)", "Объём [###-------] (+)"]


def verify(font, result, style, source):
    try:
        counts = marks.verify(font)
    except ValueError as exc:
        raise Fault("SIGNAL_GEOMETRY", style=style, detail=str(exc)) from exc
    lines = cases()
    for text in lines:
        selected = {}
        for key, tag in marks.FEATURES.items():
            expected = {}
            for match in PATTERNS[key].finditer(text):
                sequence = marks.glyphs_for(match.group())
                expected.update({i: font.getGlyphID(name) for i, name in enumerate(sequence, match.start())})
            selected[tag] = expected
        check_cell_sets(source, result, text, selected, case=style, cell=marks.CELL)
    return {"cases": len(lines), "combinations": 2 ** len(marks.FEATURES), **counts}


project = StaticFamily(
    __file__, parts=IDENTITY, ink="acid", source="plexmono", install=marks.install, verify=verify,
    probes=select(["signal." + key for key in marks.FEATURES]),
    description="Based on IBM Plex Mono 2.3. Enable ss07, ss08 or ss09 for Signal data marks.",
    feature={"tags": marks.FEATURES, "default": False, "cell": marks.CELL},
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
