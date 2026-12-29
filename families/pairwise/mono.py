"""Pairwise M. Fit selected Wayline and Signal features to a single Plex source."""
from itertools import product
import json
from pathlib import Path
import re

import uharfbuzz as hb

from families import wayline, signal
from families.requirements import select
from families.signal import marks
from families.wayline import arrows
from toolkit.fonts import Fault, ROOT, as_bytes, pinned, read_font, rename_static, shape, woff2
from toolkit.mixer import Mixer, Package

CAT = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))
LINES = CAT["lines"]
SOURCE = wayline.project
STYLES = SOURCE.styles
VERSION = "0.100"
MIXER = Mixer(
    Package(1, select("wayline.arrows"), lambda font, ids: arrows.add_arrows(font)),
    Package(1, signal.project.probes, lambda font, ids: marks.install(font, signal_keys(ids))),
    cell=arrows.CELL,
)
IDS = tuple(MIXER.probes)


def signal_keys(ids):
    return tuple(key.split(".")[1] for key in ids if key.startswith("signal."))


def schema():
    return {
        "type": "object", "additionalProperties": False,
        "required": ["version", "base", "style", "features"],
        "properties": {
            "version": {"type": "integer", "const": 2},
            "base": {"const": CAT["base"]}, "style": {"enum": list(STYLES)},
            "features": {"type": "array", "uniqueItems": True, "items": {"enum": list(IDS)}},
        },
    }


def recipe(style, features):
    return {"version": 2, "base": CAT["base"], "style": style, "features": list(features)}


def plan(profile):
    if not isinstance(profile, dict) or set(profile) != set(schema()["required"]):
        raise Fault("PROFILE_SHAPE", required=schema()["required"])
    if type(profile["version"]) is not int or profile["version"] != 2:
        raise Fault("PROFILE_VERSION", expected=2)
    if profile["base"] != CAT["base"]:
        raise Fault("FEATURE_BASE", supported=[CAT["base"]],
                    reason="These drawings require the 600-unit cells of IBM Plex Mono.")
    style = profile["style"]
    if not isinstance(style, str) or style not in STYLES:
        raise Fault("STYLES", supported=list(STYLES))
    selected = MIXER.resolve(profile["features"])
    bits = "".join(str(int(k in selected)) for k in IDS)
    name = "Beck Pairwise " + CAT["series"] + bits
    return {"profile": recipe(style, selected), "id": bits, "family": name,
            "stem": name.replace(" ", "") + "-" + style,
            "source_sha256": STYLES[style]["sha256"],
            "contracts": {key: MIXER.versions[key] for key in selected},
            "defaults": ["calt"] if selected else [],
            "tags": {key: probe[0] for key, probe in selected.items()}}


def license_data():
    spec = SOURCE.catalog["license"]
    return pinned(SOURCE.vendor / spec["file"], spec["sha256"])


def substitutions(font, text, selected):
    expected = {}
    if "wayline.arrows" in selected:
        for run in re.finditer(r"[<>=!\-]+", text):
            for i, name in enumerate(arrows.RULES.get(run.group(), ()), run.start()):
                expected[i] = font.getGlyphID(name)
    for key in signal_keys(selected):
        for run in signal.PATTERNS[key].finditer(text):
            for i, name in enumerate(marks.glyphs_for(run.group()), run.start()):
                if i in expected:
                    raise Fault("OVERLAPPING_TOKENS", text=text, index=i)
                expected[i] = font.getGlyphID(name)
    return expected


def verify(data, source, info):
    font = read_font(data)
    before = read_font(source)
    style = info["profile"]["style"]
    selected = info["tags"]
    if (font["name"].getBestFamilyName() != info["family"] or font["name"].getBestSubFamilyName() != style
            or font["OS/2"].usWeightClass != STYLES[style]["weight"]
            or font["post"].isFixedPitch != before["post"].isFixedPitch):
        raise Fault("STYLE_METADATA", family=info["family"], style=style)
    if font.getBestCmap() != before.getBestCmap():
        raise Fault("DEFAULT_CMAP", family=info["family"])
    if "wayline.arrows" in selected:
        arrows.check_joins(font)
    if signal_keys(selected):
        marks.verify(font, signal_keys(selected))
    reference = hb.Font(hb.Face(source))
    result = hb.Font(hb.Face(data))
    cases = [*LINES, *[entry["sample"] for entry in CAT["features"].values()]]
    for line in cases:
        original = shape(reference, line)
        if (len(original) != len(line) or any(not g[0] or g[1:] != (i, MIXER.cell, 0, 0, 0)
                                             for i, g in enumerate(original))):
            raise Fault("MIX_SOURCE", text=line)
        wanted = list(original)
        for i, gid in substitutions(font, line, selected).items():
            wanted[i] = (gid, *original[i][1:])
        if shape(result, line) != wanted or shape(result, line, {"calt": False}) != original:
            raise Fault("MIX_DEFAULT", text=line, features=list(selected), style=style)
        if shape(result, line, {"calt": False, **dict.fromkeys(selected.values(), True)}) != wanted:
            raise Fault("MIX_TAGS", text=line, features=list(selected), style=style)
    for tag, control in {"ss01": "a à", "ss02": "g", "ss03": "0", "ss04": "0", "ss05": "ß", "zero": "0"}.items():
        if shape(result, control, {tag: True}) != shape(reference, control, {tag: True}):
            raise Fault("UPSTREAM_FEATURE", tag=tag, style=style)
    return len(cases)


def compile_mix(info, source):
    font = MIXER.compose(source, info["profile"]["features"], defaults=True)
    if "DSIG" in font:
        del font["DSIG"]
    rename_static(font, family=info["family"], style=info["profile"]["style"], version=VERSION,
                  description="Based on IBM Plex Mono 2.3. Pairwise features via contextual alternates.",
                  license_text=license_data().decode().replace("\r\n", "\n"))
    return as_bytes(font)


def build(profile, out):
    info = plan(profile)
    source = SOURCE.source_bytes(info["profile"]["style"])
    raw = compile_mix(info, source)
    count = verify(raw, source, info)
    web = woff2(raw, lambda data: verify(data, source, info))
    stem = info["stem"]
    files = {stem + ".ttf": raw, stem + ".woff2": web, stem + ".json": json.dumps(
        info["profile"], indent=2).encode(), "plexmono-OFL.txt": license_data()}
    return {**info, "checks_per_format": count,
            "files": [out.add(name, data) for name, data in files.items()]}


def inspect():
    return {**CAT, "styles": list(STYLES), "tags": {k: p[0] for k, p in MIXER.probes.items()},
            "contracts": MIXER.versions, "defaults": "calt"}


def matrix(page):
    if tuple(CAT["features"]) != IDS or CAT["version"] != 1:
        raise Fault("MIX_CATALOG", expected=list(IDS))
    bank = {}
    count = cases = 0
    for style in STYLES:
        source = SOURCE.source_bytes(style)
        bank[style] = {}
        for flags in product((False, True), repeat=len(IDS)):
            chosen = [k for k, active in zip(IDS, flags) if active]
            info = plan(recipe(style, chosen))
            data = compile_mix(info, source)
            cases += verify(data, source, info)
            count += 1
            if page:
                bits = info["id"]
                bank[style][bits] = page.asset(f"fonts/plexmono-{style}-{bits}.ttf", data)
    default = json.loads((ROOT / "examples/mixer.json").read_bytes())
    return {"fonts": count, "cases": cases}, {"catalog": inspect(), "bank": bank, "defaults": plan(default)["profile"]}
