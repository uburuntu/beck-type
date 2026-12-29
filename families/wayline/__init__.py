"""Wayline adds opt-in directional arrows to fixed-pitch text."""
import re

from toolkit.fonts import Fault, check_substitution, shape
from toolkit.static import StaticFamily
from . import arrows

TAG = arrows.FEATURE


def fixtures():
    cases = list(project.catalog["controls"])
    for token in arrows.RULES:
        cases.extend([token, f"a{token}b", f"Я{token}Б", f"({token}),", f"[{token}]", f"{token} {token}"])
        for char in arrows.BLOCKERS:
            cases.extend([char + token, token + char])
    cases.extend(line for sample in project.catalog["examples"] for line in sample["text"].splitlines())
    return list(dict.fromkeys(cases))


def verify(font, result, style, source):
    try:
        joins = arrows.check_joins(font)
    except ValueError as exc:
        raise Fault("ARROW_JOIN", style=style, detail=str(exc)) from exc
    # Maximal operator runs provide an independent oracle for the compiled GSUB guards.
    cases = fixtures()
    for text in cases:
        expected = {}
        for run in re.finditer(r"[<>=!\-]+", text):
            for index, name in enumerate(arrows.RULES.get(run.group(), ()), run.start()):
                expected[index] = font.getGlyphID(name)
        check_substitution(result, text, TAG, expected, case=style, cell=arrows.CELL)
        original = shape(source, text)
        if shape(result, text) != original or shape(result, text, {TAG: False}) != original:
            raise Fault("DEFAULT_CHANGED", style=style, text=text)
    for tag in ("ss01", "ss02", "ss03", "ss04", "ss05", "zero"):
        control = "a à á g 0 ß"
        if shape(result, control, {tag: True, TAG: True}) != shape(source, control, {tag: True}):
            raise Fault("UPSTREAM_FEATURE", style=style, tag=tag)
    return {"cases": len(cases), "joins": joins, "cell": arrows.CELL}


project = StaticFamily(
    __file__, source="plexmono", install=arrows.add_arrows, verify=verify,
    description=f"Based on IBM Plex Mono 2.3. Enable {TAG} for Wayline arrows.",
    feature={"tag": TAG, "default": False, "tokens": list(arrows.RULES),
             "blocked_neighbors": arrows.BLOCKERS, "cell": arrows.CELL},
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
