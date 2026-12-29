"""Small proof of a portable, testable font profile. See SCOPE.md for the proposed framework."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb
import pairwise_rn
from toolkit.proofs import FittingError, validate_fitting, verify_pairs

ROOT = Path(__file__).resolve().parent
CAT = json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))
FORMS = CAT["features"]
BASES = CAT["bases"]
CASES = CAT["passages"] + CAT["controls"] + [
    item[k] for item in FORMS.values() for k in ("sample", "positive", "control")
]


class Fault(Exception):
    def __init__(self, code, **details):
        self.detail = {"code": code, **details}
        super().__init__(code)


def schema():
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Pairwise pilot profile", "type": "object",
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


def validate(profile):
    if not isinstance(profile, dict) or set(profile) != {"version", "base", "choices"}:
        raise Fault("PROFILE_SHAPE", required=schema()["required"])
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
    adapter = BASES[base]["forms"]
    return {adapter[k][0]: choices[k] == adapter[k][1] for k in FORMS}


def code(choices):
    return "".join(str(int(choices[k])) for k in FORMS)


def label_for(base, bits):
    return f"Beck Pairwise {BASES[base]['series']}{bits}"


def as_bytes(font):
    stream = io.BytesIO()
    font.save(stream)
    return stream.getvalue()


def read_font(data):
    return TTFont(io.BytesIO(data), recalcTimestamp=False)


def shape(font, text, settings=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, settings or {})
    return [(g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def vendor(base):
    return ROOT / "vendor" / base


def license_text(base):
    return (vendor(base) / "OFL.txt").read_text(encoding="utf8")


def prepare(base):
    spec = BASES[base]
    original = (vendor(base) / "roman.ttf").read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    if digest != spec["sha256"]:
        raise Fault("SOURCE_CHANGED", base=base, actual=digest, expected=spec["sha256"])
    font = read_font(original)
    # Limit this pilot to Latin text. Keep all four features, layout closure and original glyph names.
    opt = subset.Options()
    opt.name_IDs = ["*"]
    opt.glyph_names = True
    opt.notdef_outline = True
    opt.layout_features += [v[0] for v in spec["forms"].values()]
    subsetter = subset.Subsetter(options=opt)
    subsetter.populate(unicodes=[*range(32, 127), *range(160, 384), *range(768, 880),
                                *range(8192, 8304), 8364, 8482])
    subsetter.subset(font)
    instantiateVariableFont(font, spec["axes"], inplace=True)
    for table in ("STAT", "DSIG"):
        if table in font:
            del font[table]
    pairwise_rn.install(font, base)
    raw = as_bytes(font)
    reference = hb.Font(hb.Face(raw))
    maps = {}
    gsub = font["GSUB"].table
    for key, (tag, _, expected) in spec["forms"].items():
        case = FORMS[key]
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


def rename(font, base, bits):
    name = font["name"]
    label = label_for(base, bits)
    ps = label.replace(" ", "") + "-Regular"
    fields = {1: label, 2: "Regular", 3: f"0.200;NONE;{ps}", 4: label + " Regular",
              5: "Version 0.200", 6: ps, 8: "Beck Type",
              10: f"Latin subset of {BASES[base]['label']} {BASES[base]['revision']} with a contextual r before n.",
              13: license_text(base), 14: "https://openfontlicense.org/"}
    name.names = [n for n in name.names if n.nameID not in {*fields, 16, 17, 18, 20, 21, 22, 25}]
    for n, value in fields.items():
        name.setName(value, n, 3, 1, 0x409)
    font["head"].fontRevision = 0.2
    font["OS/2"].achVendID = "NONE"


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
    rename(font, base, code(choices))
    data = as_bytes(font)
    verify(data, reference, settings, base)
    return data


def verify(data, reference, settings, base):
    result = hb.Font(hb.Face(data))
    # Compare to the original letter, independently of the adapted reference.
    # Only the r should change. Cell positions must stay identical.
    on, off = shape(result, "modern"), shape(result, "modern", {"calt": False})
    if (len(on) != 6 or len(off) != 6 or on[4][0] == off[4][0] or
            on[:4] != off[:4] or on[4][1:] != off[4][1:] or on[5] != off[5]):
        raise Fault("PAIR_CONTEXT", base=base, text="modern", enabled=on, disabled=off)
    for control in ("modem", "river", "r n"):
        if shape(result, control) != shape(result, control, {"calt": False}):
            raise Fault("PAIR_CONTROL", base=base, text=control)
    for line in CASES:
        wanted = shape(reference, line, settings)
        got = shape(result, line)
        if any(item[0] == 0 for item in wanted):
            raise Fault("COVERAGE", text=line, base=base)
        if wanted != got:
            at = next(k for k, (a, b) in enumerate(itertools.zip_longest(wanted, got)) if a != b)
            raise Fault("SHAPE_MISMATCH", base=base, tags=settings, text=line, index=at,
                        expected=wanted[at:at+1], actual=got[at:at+1])


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def build(profile, folder):
    base, choices = validate(profile)
    settings = resolve(base, choices)
    prepared = prepare(base)
    data = compile_profile(base, choices, prepared)
    web = read_font(data)
    web.flavor = "woff2"
    compressed = as_bytes(web)
    decoded = read_font(compressed)
    decoded.flavor = None
    verify(as_bytes(decoded), prepared[1], settings, base)
    stem = label_for(base, code(choices)).replace(" ", "")
    outputs = {stem + ".ttf": data, stem + ".woff2": compressed,
               base + "-OFL.txt": license_text(base).encode(), stem + ".json": json.dumps(profile, indent=2).encode()}
    return {"tags": settings, "checks": len(CASES) * 2,
            "files": [write(folder / name, content) for name, content in outputs.items()]}


def matrix(page=None, *, site=False):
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
                if site:
                    path = f"fonts/{base}-{bits}-{hashlib.sha256(data).hexdigest()[:12]}.ttf"
                    write(page.parent / path, data)
                    bank[base][bits] = path
                else:
                    bank[base][bits] = base64.b64encode(data).decode()
    report = {"fonts": count, "cases_per_font": len(CASES), "shape_comparisons": count * len(CASES),
              "fitting_pairs": pairs}
    if page:
        defaults = json.loads((ROOT / "examples" / "reader.json").read_text(encoding="utf8"))
        validate(defaults)
        payload = {"catalog": CAT, "bank": bank, "site": site, "defaults": defaults,
                   "licenses": {b: license_text(b) for b in BASES}}
        if site:
            write(page.parent / ".nojekyll", b"")
            for base, text in payload["licenses"].items():
                write(page.parent / "fonts" / f"{base}-OFL.txt", text.encode())
        template = (ROOT / "lab.html").read_text(encoding="utf8")
        for filename in ("calibration.js", "fitting.css", "fitting.html", "fitting.js"):
            token = f"/*{filename}*/" if not filename.endswith(".html") else f"<!--{filename}-->"
            if template.count(token) != 1:
                raise Fault("TEMPLATE_SLOT", slot=token)
            template = template.replace(token, (ROOT / "toolkit" / filename).read_text(encoding="utf8"))
        page_data = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
        report["specimen"] = write(page, template.replace("/*DATA*/null", page_data).encode())
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["schema", "inspect", "plan", "build", "check", "proof", "site"])
    cli.add_argument("--profile", type=Path, default=ROOT / "examples" / "reader.json")
    cli.add_argument("--out", type=Path, default=Path("dist"))
    args = cli.parse_args()
    if args.command == "schema":
        print(json.dumps(schema(), indent=2))
        return
    try:
        if args.command == "inspect":
            report = {"features": FORMS, "bases": BASES, "fitting": CAT["fitting"]}
        elif args.command in ("plan", "build"):
            profile = json.loads(args.profile.read_text(encoding="utf8"))
            base, choices = validate(profile)
            report = ({"base": base, "id": code(choices), "tags": resolve(base, choices)}
                      if args.command == "plan" else build(profile, args.out))
        elif args.command == "site":
            report = matrix(args.out / "site" / "index.html", site=True)
        else:
            report = matrix(args.out / "pairwise.html" if args.command == "proof" else None)
        print(json.dumps({"ok": True, **report}))
    except (Fault, OSError, ValueError) as err:
        reason = err.detail if isinstance(err, (Fault, FittingError)) else {"code": type(err).__name__, "detail": str(err)}
        print(json.dumps({"ok": False, "error": reason}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
