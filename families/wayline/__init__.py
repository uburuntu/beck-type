"""Wayline adds opt-in directional arrows and labeled nodes to fixed-pitch text."""
import re

from families.cover import IDENTITY
from toolkit.fonts import Fault, check_substitution, check_cell_sets, shape
from toolkit.static import StaticFamily
from . import arrows, extended, nodes

TAG = arrows.FEATURE
CONNECTIONS = {
    "wayline.connections": (TAG, tuple(extended.RULES), extended.BLOCKERS),
    "wayline.nodes": (nodes.TAG, ("[A]", "[Build 2]", "[123456789012]"), "[] " + nodes.ALPHABET),
}


def install(font, design=arrows.PLEX):
    extended.install(font, design)
    nodes.install(font, design)


def features(design):
    return {"tag": TAG, "tags": {"arrows": TAG, "nodes": nodes.TAG}, "default": False,
            "nodes": {"alphabet": nodes.ALPHABET, "max": nodes.MAX, "internal_spaces": True},
            "tokens": list(extended.RULES),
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


def node_cases():
    yield from ("[Plan]-->[Build]-->[Ship]", "[QA 2]<....>[Test 3]", "[A][B]", "[A  B]", "x[Go]y",
                "[x]==>[42]", "[0] <--- [B]", "[]", "[ ]", "[ A]", "[A ]", "[A_1]", "[QA!]",
                "[1234567890123]", "[[A]", "[A]]", "[[A]]", "[no end", "end]", "foo[bar](baz)",
                "[A]-->[B", "[Draft]--", "[Build-2] <--> [Test 3]")
    for c in nodes.ALPHABET:
        yield f"[{c}]"
    for length in range(1, nodes.MAX + 1):
        yield "[" + "j" * length + "]"
    for i in range(len("[Build 2]")):
        yield ("[Build 2]"[:i] or " ")


def verify_nodes(font, result, style, source, design):
    # Match independently from the compiler. A bracket can touch a different, complete node.
    label = re.compile(r"(?<!\[)\[[A-Za-z0-9](?:[ A-Za-z0-9]{0,10}[A-Za-z0-9])?\](?!\])")
    cases = list(dict.fromkeys(node_cases()))
    for text in cases:
        frames = {i: font.getGlyphID(nodes.glyph(text[i]))
                  for token in label.finditer(text) for i in range(*token.span())}
        lines = {i: font.getGlyphID(name) for run in re.finditer(r"[<>=!.\-]+", text)
                 for i, name in enumerate(extended.RULES.get(run.group(), ()), run.start())}
        check_cell_sets(source, result, text, {nodes.TAG: frames, TAG: lines}, case=style, cell=design.cell)
    return len(cases)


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
    return {"cases": len(cases), "joins": joins, "cell": design.cell,
            "node_cases": verify_nodes(font, result, style, source, design), "combinations": 4}


def verify(font, result, style, source):
    return verify_arrows(
        font, result, style, source, design=arrows.PLEX, catalog=project.catalog, neighbors="ЯБ",
        upstream={"ss01": "a à á", "ss02": "g", "ss03": "0", "ss04": "0", "ss05": "ß", "zero": "0"},
    )


project = StaticFamily(
    __file__, parts=IDENTITY, ink="orange", source="plexmono", install=install, verify=verify,
    probes=CONNECTIONS,
    description=f"Based on IBM Plex Mono 2.3. Enable {TAG} for arrows and {nodes.TAG} for labels.",
    feature=features(arrows.PLEX),
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
