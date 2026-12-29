"""A monospaced family with an opt-in, position-preserving OpenType feature."""
import json
from pathlib import Path
import re

import uharfbuzz as hb

from toolkit.fonts import (Fault, ROOT, as_bytes, check_substitution, pinned,
                           read_font, rename_static, sha256, shape, woff2)
from toolkit.outputs import archive
from . import arrows

HERE = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor" / "plexmono"
CAT = json.loads((HERE / "catalog.json").read_text(encoding="utf8"))
STYLES = CAT["styles"]
NAME = CAT["family"]
STEM = NAME.replace(" ", "")
TAG = arrows.FEATURE


def schema():
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": NAME, "type": "object", "additionalProperties": False,
        "required": ["version", "family", "styles"],
        "properties": {
            "version": {"type": "integer", "const": 1},
            "family": {"const": "wayline"},
            "styles": {"type": "array", "items": {"enum": list(STYLES)},
                       "minItems": 1, "uniqueItems": True},
        },
    }


def inspect():
    return {**CAT, "feature": {"tag": TAG, "default": False, "tokens": list(arrows.RULES),
            "blocked_neighbors": arrows.BLOCKERS, "cell": arrows.CELL}}


def plan(profile):
    if not isinstance(profile, dict) or set(profile) != set(schema()["required"]):
        raise Fault("PROFILE_SHAPE", required=schema()["required"])
    if type(profile["version"]) is not int or profile["version"] != 1:
        raise Fault("PROFILE_VERSION", expected=1)
    if profile["family"] != "wayline":
        raise Fault("PROFILE_FAMILY", expected="wayline")
    requested = profile["styles"]
    if (not isinstance(requested, list) or not requested
            or any(not isinstance(s, str) or s not in STYLES for s in requested)
            or len(set(requested)) != len(requested)):
        raise Fault("STYLES", supported=list(STYLES))
    styles = {s: spec for s, spec in STYLES.items() if s in requested}
    return {"family": NAME, "styles": styles, "feature": inspect()["feature"],
            "outputs": [f"{STEM}-{s}.{ext}" for s in styles for ext in ("ttf", "woff2")]
                       + [STEM + "-OFL.txt", STEM + ".zip"]}


def fixtures():
    cases = list(CAT["controls"])
    for token in arrows.RULES:
        cases.extend([token, f"a{token}b", f"Я{token}Б", f"({token}),", f"[{token}]", f"{token} {token}"])
        for char in arrows.BLOCKERS:
            cases.extend([char + token, token + char])
    cases.extend(line for sample in CAT["examples"] for line in sample["text"].splitlines())
    return list(dict.fromkeys(cases))


def verify(data, style, source):
    font = read_font(data)
    if (font["name"].getBestFamilyName() != NAME or font["name"].getBestSubFamilyName() != style
            or font["OS/2"].usWeightClass != STYLES[style]["weight"] or not font["post"].isFixedPitch):
        raise Fault("STYLE_METADATA", style=style)
    try:
        joins = arrows.check_joins(font)
    except ValueError as exc:
        raise Fault("ARROW_JOIN", style=style, detail=str(exc)) from exc
    result = hb.Font(hb.Face(data))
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


def compile_styles(styles):
    license_data = pinned(VENDOR / CAT["license"]["file"], CAT["license"]["sha256"])
    files = {"OFL.txt": license_data, "USAGE.txt": (HERE / "USAGE.txt").read_bytes()}
    checks = {}
    for style in styles:
        spec = STYLES[style]
        original = pinned(VENDOR / spec["file"], spec["sha256"])
        source = hb.Font(hb.Face(original))
        font = read_font(original)
        if "DSIG" in font:
            del font["DSIG"]
        arrows.add_arrows(font)
        rename_static(font, family=NAME, style=style, version=CAT["version"],
                      description=f"Based on {CAT['upstream']}. Enable {TAG} for Wayline arrows.",
                      license_text=license_data.decode("utf8").replace("\r\n", "\n"))
        raw = as_bytes(font)
        checks[style] = verify(raw, style, source)
        files[f"{STEM}-{style}.ttf"] = raw
        files[f"{STEM}-{style}.woff2"] = woff2(raw, lambda data: verify(data, style, source))
    manifest = {"family": NAME, "version": CAT["version"], "feature": inspect()["feature"],
                "sources": {s: STYLES[s] for s in styles}, "checks_per_format": checks,
                "sha256": {k: sha256(v) for k, v in files.items()}}
    files["manifest.json"] = json.dumps(manifest, indent=2).encode()
    return files, checks


def build(profile, out):
    report = plan(profile)
    files, checks = compile_styles(report["styles"])
    artifacts = {name: data for name, data in files.items() if name.endswith((".ttf", ".woff2"))}
    artifacts[STEM + "-OFL.txt"] = files["OFL.txt"]
    artifacts[STEM + ".zip"] = archive(files)
    return {"feature": report["feature"], "checks_per_format": checks,
            "files": [out.add(name, data) for name, data in artifacts.items()]}


def matrix(page=None):
    files, checks = compile_styles(STYLES)
    report = {"fonts": len(STYLES), "feature": TAG, "checks_per_format": checks}
    if page:
        bank = {style: page.asset(f"fonts/{STEM}-{style}.ttf", files[f"{STEM}-{style}.ttf"])
                for style in STYLES}
        package = page.asset(STEM + ".zip", archive(files))
        if page.site:
            page.outputs.add(page.path.parent / "fonts" / "OFL.txt", files["OFL.txt"])
        payload = {"catalog": inspect(), "bank": bank, "package": package,
                   "license": files["OFL.txt"].decode("utf8")}
        report["specimen"] = page.render(HERE / "lab.html", payload)
    return report
