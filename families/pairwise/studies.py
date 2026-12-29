"""Two independent adaptive fittings. The first two choices select a static
template. Remaining choices use the same disjoint edits as Series X.
"""
import json

from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb

from toolkit.fonts import ROOT, Fault, as_bytes, pinned, read_font, rename_static, shape, woff2
from toolkit.instances import check_tables, instance, template
from . import extended

INCONSOLATA = ROOT / "vendor" / "inconsolata"
SOURCE = json.loads((INCONSOLATA / "source.json").read_text(encoding="utf8"))
INTER_OFL = "5b9321a4298cfeb6b34354164a1c3afc3db114569984c502b9b35d988fd58c57"
PREFIXES = ("00", "01", "10", "11")
# Inconsolata's unmodified zero has a slash. ss02 selects the plain shape.
CODING = {
    "slashed_zero": ["ss02", False, "zero.ss02"],
    "alternate_quotes": ["ss03", True, "quotesingle.ss03"],
    "raised_symbols": ["ss01", True, "asterisk.ss01"],
}
CODE_SAMPLES = ('if (x == "0") return a * b;', "path['id'] = ~mask ^ 0x10", "0OIl1 ⁰₀ *~^ \"'", "i != l")


def metadata():
    from .adapters import binding
    reading = extended.catalog()["forms"]
    return {
        "reading": {"series": "R", "base": "inter", "forms": reading,
                    "keys": list(binding("reading").bindings)},
        "coding": {"series": "C", "base": "inconsolata", "forms": CODING,
                   "keys": list(binding("coding").bindings)},
    }


def schema():
    return {"oneOf": [
        {"title": "Adaptive " + study, "type": "object", "additionalProperties": False,
         "required": ["version", "base", "choices"],
         "properties": {"version": {"type": "integer", "const": 4}, "base": {"const": spec["base"]},
                        "choices": {"type": "object", "additionalProperties": False,
                                    "required": spec["keys"],
                                    "properties": {k: {"type": "boolean"} for k in spec["keys"]}}}}
        for study, spec in metadata().items()]}


def _metrics(study, prefix):
    from .adapters import binding
    if prefix not in PREFIXES:
        raise Fault("INSTANCE_PREFIX", expected=list(PREFIXES))
    specs = metadata()
    if study not in specs:
        raise Fault("UNKNOWN_STUDY", supported=list(specs))
    source = binding(study)
    choices = source.defaults
    for key, bit in zip(specs[study]["keys"], prefix):
        choices[key] = bit == "1"
    return source.settings(choices)


def plan(profile):
    from .adapters import binding
    required = ["version", "base", "choices"]
    if not isinstance(profile, dict) or set(profile) != set(required):
        raise Fault("PROFILE_SHAPE", required=required)
    if type(profile["version"]) is not int or profile["version"] != 4:
        raise Fault("PROFILE_VERSION", expected=4)
    base = profile["base"]
    studies = metadata()
    study = next((s for s, v in studies.items() if v["base"] == base), None)
    if study is None:
        raise Fault("FEATURE_BASE", supported=[v["base"] for v in studies.values()])
    spec = studies[study]
    choices = profile["choices"]
    source = binding(study)
    resolved = source.settings(choices)
    bits = "".join(str(int(choices[key])) for key in spec["keys"])
    return {"study": study, "base": base, "id": bits, "family": "Beck Pairwise " + spec["series"] + bits,
            "axes": resolved["axes"], "spacing_em": resolved["advance"],
            "tags": resolved["tags"], "source_sha256": source.sha256}


def license_data(base):
    if base == "inter":
        return pinned(ROOT / "vendor/inter/OFL.txt", INTER_OFL)
    if base == "inconsolata":
        spec = SOURCE["license"]
        return pinned(INCONSOLATA / spec["file"], spec["sha256"])
    raise Fault("UNKNOWN_BASE", supported=["inter", "inconsolata"])


def _source(study, axes):
    if study == "reading":
        from . import prepare
        raw, _, lookups = prepare("inter", extended.EXTRA["features"], axes=axes)
        return raw, lookups
    spec = SOURCE["styles"]["Regular"]
    font = read_font(pinned(INCONSOLATA / spec["file"], spec["sha256"]))
    instantiateVariableFont(font, axes, inplace=True)
    del font["STAT"]
    font["name"].removeUnusedNames(font)
    gsub = font["GSUB"].table
    lookups = {}
    for key, (tag, _, expected) in CODING.items():
        single = {}
        for rec in gsub.FeatureList.FeatureRecord:
            if rec.FeatureTag == tag:
                for index in rec.Feature.LookupListIndex:
                    lookup = gsub.LookupList.Lookup[index]
                    if lookup.LookupType != 1:
                        raise Fault("UNSUPPORTED_SUBSTITUTION", base="inconsolata", feature=key)
                    for sub in lookup.SubTable:
                        single.update(sub.mapping)
        if expected not in single.values():
            raise Fault("UNEXPECTED_GLYPH", base="inconsolata", feature=key, tag=tag, expected=expected)
        lookups[tag] = single
    return as_bytes(font), lookups


def _space(font, em):
    """Track nonzero advances once. Keep combining marks and their anchors intact."""
    step = round(font["head"].unitsPerEm * em)
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    table = font["hmtx"]
    for name, (width, bearing) in table.metrics.items():
        if width and classes.get(name) != 3:
            table[name] = width + step, bearing
    font["hhea"].recalc(font)
    font["OS/2"].recalcAvgCharWidth(font)


def prepare_template(study, prefix, *, sources=None):
    """Share prepared axis instances within a build, never across source checks."""
    settings = _metrics(study, prefix)
    axes = settings["axes"]
    key = study, tuple(axes.items())
    if sources is None:
        sources = {}
    if key not in sources:
        sources[key] = _source(study, axes)
    raw, lookup = sources[key]
    font = read_font(raw)
    spec = metadata()[study]
    if settings["advance"]:
        _space(font, settings["advance"])
        raw = as_bytes(font)
    marker = spec["series"] + prefix
    family = "Beck Pairwise " + marker + "0" * len(spec["forms"])
    description = ("Inter 4.001 Latin subset with a contextual r" if study == "reading" else SOURCE["upstream"])
    rename_static(font, family=family, style="Regular", version="0.100",
                  description=f"{description}. Adaptive {study} profile.",
                  license_text=license_data(spec["base"]).decode())
    maps = {}
    for name, (tag, active, _) in spec["forms"].items():
        single = lookup[tag]
        if not active:
            # Start with the semantic 'off' shape even when it needs an
            # upstream tag. One browser bit always means the same choice.
            for sub in font["cmap"].tables:
                sub.cmap = {cp: single.get(g, g) for cp, g in sub.cmap.items()}
            if len(set(single.values())) != len(single):
                raise Fault("INSTANCE_NONINVERTIBLE", feature=name)
            single = {b: a for a, b in single.items()}
        maps[name] = single
    data, program = template(font, maps, marker)
    return data, program, hb.Font(hb.Face(raw))


def verify(data, reference, info):
    if info["study"] == "reading":
        extended.verify(data, reference, info)
        return
    check_tables(data)
    with read_font(data) as font:
        if font["name"].getBestFamilyName() != info["family"]:
            raise Fault("INSTANCE_FAMILY", expected=info["family"])
    result = hb.Font(hb.Face(data))
    cell = 560 if info["axes"]["wdth"] == 115 else 500
    for text in CODE_SAMPLES:
        expected = shape(reference, text, info["tags"])
        if (shape(result, text) != expected or len(expected) != len(text)
                or any(not g[0] or g[1:] != (i, cell, 0, 0, 0) for i, g in enumerate(expected))):
            raise Fault("INSTANCE_SHAPE", text=text, profile=info["id"])


def build(profile, out):
    info = plan(profile)
    base = info["base"]
    data, program, reference = prepare_template(info["study"], info["id"][:2])
    choices = {key: profile["choices"][key] for key in metadata()[info["study"]]["keys"]}
    raw = instance(data, program, {k: choices[k] for k in program["writes"]})
    verify(raw, reference, info)
    web = woff2(raw, lambda decoded: verify(decoded, reference, info))
    stem = info["family"].replace(" ", "")
    saved = {"version": 4, "base": base, "choices": choices}
    files = {stem + ".ttf": raw, stem + ".woff2": web, base + "-OFL.txt": license_data(base),
             stem + ".json": json.dumps(saved, indent=2).encode()}
    return {**info, "files": [out.add(name, value) for name, value in files.items()]}


def _sample(data):
    """Capture actual outlines and advances, including differences with unchanged IDs."""
    with read_font(data) as font:
        glyf = font["glyf"]
        cmap = font.getBestCmap()
        return [(font["hmtx"][cmap[ord(c)]][0], glyf[cmap[ord(c)]].getCoordinates(glyf)[0])
                for c in "Ila013469G'*"]


def matrix(page):
    payload = metadata()
    report = {}
    sources = {}
    for study, spec in payload.items():
        bank = spec["bank"] = {}
        checks = size = 0
        originals = {}
        for prefix in PREFIXES:
            data, program, reference = prepare_template(study, prefix, sources=sources)
            size += len(data)
            original = originals[prefix] = _sample(data)
            keys = list(program["writes"])
            for selected in [[], keys, *([k] for k in keys)]:
                choices = dict(zip(spec["keys"][:2], (bit == "1" for bit in prefix)))
                toggles = {k: k in selected for k in keys}
                info = plan({"version": 4, "base": spec["base"], "choices": {**choices, **toggles}})
                raw = instance(data, program, toggles)
                verify(raw, reference, info)
                if selected and _sample(raw) == original:
                    raise Fault("INSTANCE_INVISIBLE", study=study, choices=selected, prefix=prefix)
                checks += 1
            name = f"fonts/adaptive-{study}-{prefix}.ttf"
            bank[prefix] = {"source": page.asset(name, data) if page else None, "program": program}
        for a, b in (("00", "10"), ("01", "11"), ("00", "01"), ("10", "11")):
            if originals[a] == originals[b]:
                raise Fault("INSTANCE_INVISIBLE", study=study, templates=[a, b])
        report[study] = {"templates": len(bank), "bytes": size,
                         "profiles": 2 ** len(spec["keys"]), "checked_profiles": checks}
    return report, payload
