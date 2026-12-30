"""Beck Pairwise. Build a reader profile and a blind comparison matrix."""
import itertools
import json
from pathlib import Path

import uharfbuzz as hb
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont

from families.cover import IDENTITY
from toolkit.fonts import (Fault, ROOT, as_bytes, check_substitution, pinned,
                           read_font, rename_static, shape, woff2)
from toolkit.proofs import validate_fitting, verify_pairs
from . import charts, extended, mono, rn, studies
from .adapters import binding, migrate, source_adapters

HERE = Path(__file__).resolve().parent
CAT = json.loads((HERE / "catalog.json").read_text(encoding="utf8"))
FORMS = CAT["features"]
BASES = CAT["bases"]
CASES = CAT["passages"] + CAT["controls"] + [
    item[k] for item in FORMS.values() for k in ("sample", "positive", "control")
]


def reader_schema():
    return {
        "title": "Pairwise reading profile", "type": "object",
        "required": ["version", "base", "choices"], "additionalProperties": False,
        "properties": {
            "version": {"type": "integer", "const": 1},
            "base": {"enum": list(BASES)},
            "choices": {
                "type": "object", "additionalProperties": False, "required": list(FORMS),
                "properties": {key: {"type": "boolean", "title": f["label"]} for key, f in FORMS.items()}
            }
        }
    }


def schema():
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "Beck Pairwise", "oneOf": [reader_schema(), mono.schema(), extended.schema(),
                                                 *studies.schema()["oneOf"]]}


def adapter(profile):
    if isinstance(profile, dict):
        if profile.get("version") == 2:
            return mono
        if profile.get("version") == 3:
            return extended
        if profile.get("version") == 4:
            return studies
    return None


def validate(profile):
    if not isinstance(profile, dict) or set(profile) != {"version", "base", "choices"}:
        raise Fault("PROFILE_SHAPE", required=reader_schema()["required"])
    if type(profile["version"]) is not int or profile["version"] != 1:
        raise Fault("PROFILE_VERSION", expected=1)
    key, choices = profile["base"], profile["choices"]
    if not isinstance(key, str) or key not in BASES:
        raise Fault("UNKNOWN_BASE", supported=list(BASES))
    if not isinstance(choices, dict) or set(choices) != set(FORMS):
        raise Fault("CHOICES", expected=list(FORMS))
    for name in FORMS:
        if type(choices[name]) is not bool:
            raise Fault("EXPECTED_BOOLEAN", path="choices." + name)
    return key, choices


def resolve(base, choices):
    return binding(base).resolve(choices)


def code(choices):
    return "".join(str(int(choices[k])) for k in FORMS)


def label_for(base, bits):
    return f"Beck Pairwise {BASES[base]['series']}{bits}"


def vendor(base):
    return ROOT / "vendor" / base


def license_text(base):
    return (vendor(base) / "OFL.txt").read_text(encoding="utf8")


def prepare(base, extra=None, *, axes=None):
    spec = BASES[base]
    forms = {**FORMS, **(extra or {})}
    adapters = {**spec["forms"], **{k: v["adapter"] for k, v in (extra or {}).items()}}
    original = pinned(vendor(base) / "roman.ttf", spec["sha256"])
    font = read_font(original)
    # Limit this pilot to Latin text. Keep all four features, layout closure and original glyph names.
    opt = subset.Options()
    opt.name_IDs = ["*"]
    opt.glyph_names = True
    opt.notdef_outline = True
    opt.layout_features += [v[0] for v in adapters.values()]
    subsetter = subset.Subsetter(options=opt)
    subsetter.populate(unicodes=[*range(32, 127), *range(160, 384), *range(768, 880),
                                *range(8192, 8304), 8364, 8482])
    subsetter.subset(font)
    instantiateVariableFont(font, spec["axes"] if axes is None else axes, inplace=True)
    for table in ("STAT", "DSIG"):
        if table in font:
            del font[table]
    rn.install(font, base)
    raw = as_bytes(font)
    reference = hb.Font(hb.Face(raw))
    maps = {}
    gsub = font["GSUB"].table
    for key, (tag, _, expected) in adapters.items():
        case = forms[key]
        active = {tag: True}
        glyphs = shape(reference, case["glyph"], active)
        if len(glyphs) != 1 or font.getGlyphName(glyphs[0][0]) != expected:
            raise Fault("UNEXPECTED_GLYPH", base=base, feature=key, tag=tag, expected=expected)
        for kind in ("positive", "control"):
            line = case[kind]
            delta = shape(reference, line) != shape(reference, line, active)
            if delta != (kind == "positive"):
                raise Fault("FEATURE_FIXTURE", base=base, feature=key, case=kind, text=line)
        # These two pinned fonts have one-to-one substitutions for the pilot character set.
        # General shaping rules must go through a different compiler.
        lookups = [idx for f in gsub.FeatureList.FeatureRecord if f.FeatureTag == tag
                   for idx in f.Feature.LookupListIndex]
        single = {}
        for index in lookups:
            lookup = gsub.LookupList.Lookup[index]
            for subtable in lookup.SubTable:
                if lookup.LookupType == 1:
                    single.update(subtable.mapping)
        if single.get(font.getBestCmap()[ord(case["glyph"])]) != expected:
            raise Fault("UNSUPPORTED_SUBSTITUTION", base=base, feature=key)
        maps[tag] = single
    return raw, reference, maps


def compile_profile(base, choices, prepared):
    raw, reference, maps = prepared
    settings = resolve(base, choices)
    font = read_font(raw)
    for table in font["cmap"].tables:
        if table.isUnicode():
            for tag, enabled in settings.items():
                if enabled:
                    mapping = maps[tag]
                    table.cmap = {cp: mapping.get(n, n) for cp, n in table.cmap.items()}
    spec = BASES[base]
    rename_static(font, family=label_for(base, code(choices)), style="Regular", version="0.201",
                  description=f"Latin subset of {spec['label']} {spec['revision']} with a contextual r before n.",
                  license_text=license_text(base))
    data = as_bytes(font)
    verify(data, reference, settings, base)
    return data


def verify(data, reference, settings, base):
    result = hb.Font(hb.Face(data))
    alternate = read_font(data).getGlyphID(rn.ALT)
    check_substitution(result, "modern", "calt", {4: alternate}, case=base)
    for control in ("modem", "river", "r n"):
        check_substitution(result, control, "calt", {}, case=base)
    for line in CASES:
        wanted = shape(reference, line, settings)
        got = shape(result, line)
        if any(item[0] == 0 for item in wanted):
            raise Fault("COVERAGE", text=line, base=base)
        if wanted != got:
            at = next(k for k, (a, b) in enumerate(itertools.zip_longest(wanted, got)) if a != b)
            raise Fault("SHAPE_MISMATCH", base=base, tags=settings, text=line, index=at,
                        expected=wanted[at:at+1], actual=got[at:at+1])


def inspect():
    return {"features": FORMS, "bases": BASES, "fitting": CAT["fitting"],
            "mixer": mono.inspect(), "extended": extended.catalog(), "studies": charts.attach(studies.metadata())}


def plan(profile):
    if package := adapter(profile):
        return package.plan(profile)
    base, choices = validate(profile)
    return {"base": base, "id": code(choices), "tags": resolve(base, choices),
            "source_sha256": BASES[base]["sha256"]}


def release_recipe(profile):
    from .release import describe
    return describe(profile)


def build(profile, out):
    if package := adapter(profile):
        return package.build(profile, out)
    base, choices = validate(profile)
    settings = resolve(base, choices)
    prepared = prepare(base)
    data = compile_profile(base, choices, prepared)
    compressed = woff2(data, lambda decoded: verify(decoded, prepared[1], settings, base))
    stem = label_for(base, code(choices)).replace(" ", "")
    outputs = {stem + ".ttf": data, stem + ".woff2": compressed,
               base + "-OFL.txt": license_text(base).encode(), stem + ".json": json.dumps(profile, indent=2).encode()}
    return {"tags": settings, "checks": len(CASES) * 2,
            "files": [out.add(name, content) for name, content in outputs.items()]}


def mix(features, weight, out):
    styles = {s["weight"]: name for name, s in mono.STYLES.items()}
    weight = 400 if weight is None else weight
    if weight not in styles:
        raise Fault("WEIGHT_UNAVAILABLE", supported=list(styles))
    return mono.build(mono.recipe(styles[weight], features), out)


PARTS = (*IDENTITY, "instances.js", "calibration.js", "adaptive.js", "fitting.css", "fitting.html", "fitting.js",
         "transfer.css", "transfer.html", "transfer.js", "mixer.js", "replay.css", "replay.js",
         HERE / "mono.html", HERE / "mono.css", HERE / "mono.js")


def matrix(page=None):
    validate_fitting(CAT)
    bank = {}
    count = pairs = 0
    for base in BASES:
        prepared = prepare(base)
        bank[base] = {}
        profiles = {}
        for flags in itertools.product((False, True), repeat=len(FORMS)):
            choices = dict(zip(FORMS, flags))
            data = compile_profile(base, choices, prepared)
            profiles[code(choices)] = data
            count += 1
        pairs += verify_pairs(CAT, base, profiles)
        if page:
            for bits, data in profiles.items():
                bank[base][bits] = page.asset(f"fonts/{base}-{bits}.ttf", data)
    report = {"fonts": count, "cases_per_font": len(CASES), "shape_comparisons": count * len(CASES),
              "fitting_pairs": pairs}
    report["mixer"], mixer = mono.matrix(page)
    report["extended"], local = extended.matrix(page)
    report["studies"], adaptive = studies.matrix(page)
    if page:
        defaults = json.loads((ROOT / "examples" / "reader.json").read_text(encoding="utf8"))
        validate(defaults)
        payload = {"extended": local, "mixer": mixer, "catalog": CAT, "bank": bank, "defaults": defaults,
                   "licenses": {b: license_text(b) for b in BASES}}
        payload["studies"] = charts.attach(adaptive)
        payload["adapters"] = {k: a.to_dict() for k, a in source_adapters().items()}
        payload["licenses"]["inconsolata"] = studies.license_data("inconsolata").decode()
        payload["licenses"]["plexmono"] = mono.license_data().decode()
        if page.site:
            for base, text in payload["licenses"].items():
                page.outputs.add(page.path.parent / "fonts" / f"{base}-OFL.txt", text.encode())
        report["specimen"] = page.render(HERE / "lab.html", payload, parts=PARTS)
    return report
