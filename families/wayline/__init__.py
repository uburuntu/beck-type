"""Wayline adds opt-in directional arrows to fixed-pitch text."""
import re

from families.cover import IDENTITY
from toolkit.fonts import Fault, check_substitution, shape
from toolkit.static import StaticFamily
from . import arrows, extended

TAG = arrows.FEATURE
CONNECTIONS = {"wayline.connections": (TAG, tuple(extended.RULES), extended.BLOCKERS)}


def features(design):
    return {"tag": TAG, "default": False, "tokens": list(extended.RULES),
            "length": [extended.MIN, extended.MAX],
            "blocked_neighbors": extended.BLOCKERS, "cell": design.cell}


def fixtures(catalog, neighbors):
    left, right = neighbors
    cases = list(catalog["controls"])
    for token in extended.RULES:
        cases.extend([token, f"a{token}b", f"{left}{token}{right}", f"({token}),", f"[{token}]", f"{token} {token}"])
        for char in extended.BLOCKERS:
            cases.extend([char + token, token + char])
    cases.extend(line for sample in catalog["examples"] for line in sample["text"].splitlines())
    return list(dict.fromkeys(cases))


def verify_arrows(font, result, style, source, *, design, catalog, neighbors, upstream):
    try:
        joins = extended.check_joins(font, design)
    except ValueError as exc:
        raise Fault("ARROW_JOIN", style=style, detail=str(exc)) from exc
    # Maximal operator runs provide an independent oracle for the compiled GSUB guards.
    cases = fixtures(catalog, neighbors)
    for text in cases:
        expected = {}
        for run in re.finditer(r"[<>=!.\-]+", text):
            for index, name in enumerate(extended.RULES.get(run.group(), ()), run.start()):
                expected[index] = font.getGlyphID(name)
        check_substitution(result, text, TAG, expected, case=style, cell=design.cell)
        original = shape(source, text)
        if shape(result, text) != original or shape(result, text, {TAG: False}) != original:
            raise Fault("DEFAULT_CHANGED", style=style, text=text)
    for tag, control in upstream.items():
        active = {tag: True}
        before = shape(source, control, active)
        if (before == shape(source, control) or shape(result, control, active) != before
                or shape(result, control, {tag: True, TAG: True}) != before):
            raise Fault("UPSTREAM_FEATURE", style=style, tag=tag)
    return {"cases": len(cases), "joins": joins, "cell": design.cell}


def verify(font, result, style, source):
    return verify_arrows(
        font, result, style, source, design=arrows.PLEX, catalog=project.catalog, neighbors="ЯБ",
        upstream={"ss01": "a à á", "ss02": "g", "ss03": "0", "ss04": "0", "ss05": "ß", "zero": "0"},
    )


project = StaticFamily(
    __file__, parts=IDENTITY, source="plexmono", install=extended.install, verify=verify,
    probes=CONNECTIONS,
    description=f"Based on IBM Plex Mono 2.3. Enable {TAG} for Wayline arrows.",
    feature=features(arrows.PLEX),
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
