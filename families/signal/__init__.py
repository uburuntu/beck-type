"""Opt-in charts and status symbols with one output glyph per character."""
from itertools import product
import re

from families.cover import IDENTITY
from toolkit.fonts import Fault, check_substitution, shape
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
        original = shape(source, text)
        if shape(result, text) != original:
            raise Fault("DEFAULT_CHANGED", style=style, text=text)
        # Compare each tag, then check the Cartesian product to catch interactions.
        selected = {}
        for key, tag in marks.FEATURES.items():
            expected = {}
            for match in PATTERNS[key].finditer(text):
                sequence = marks.glyphs_for(match.group())
                expected.update({i: font.getGlyphID(name) for i, name in enumerate(sequence, match.start())})
            check_substitution(result, text, tag, expected, case=style, cell=marks.CELL)
            selected[tag] = expected
        for flags in product((False, True), repeat=len(selected)):
            settings = dict(zip(selected, flags))
            expected = list(original)
            for tag, enabled in settings.items():
                if enabled:
                    for i, gid in selected[tag].items():
                        expected[i] = (gid, *original[i][1:])
            if shape(result, text, settings) != expected:
                raise Fault("SIGNAL_COMBINATION", style=style, tags=settings, text=text)
    return {"cases": len(lines), "combinations": 2 ** len(marks.FEATURES), **counts}


project = StaticFamily(
    __file__, parts=IDENTITY, source="plexmono", install=marks.install, verify=verify,
    probes=select(["signal." + key for key in marks.FEATURES]),
    description="Based on IBM Plex Mono 2.3. Enable ss07, ss08 or ss09 for Signal data marks.",
    feature={"tags": marks.FEATURES, "default": False, "cell": marks.CELL},
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
