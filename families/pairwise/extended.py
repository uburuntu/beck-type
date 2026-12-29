"""Series X fits ten Inter forms from one immutable, static Latin source."""
import json
from pathlib import Path

import uharfbuzz as hb

from toolkit.fonts import Fault, read_font, rename_static, shape, woff2
from toolkit.instances import template, instance, check_tables
from toolkit.proofs import validate_fitting


EXTRA = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))
VERSION = "0.100"


def catalog():
    from . import CAT
    features = EXTRA["features"]
    inter = CAT["bases"]["inter"]
    return {"features": {**CAT["features"], **features},
            "forms": {**inter["forms"], **{k: f["adapter"] for k, f in features.items()}},
            "series": "X", "label": "Inter · 10 pairs",
            "fitting": {"family": CAT["fitting"]["family"], "sample": EXTRA["sample"],
                        "rounds": CAT["fitting"]["rounds"] + [
                            {"key": k, "lines": f["lines"]} for k, f in features.items()]},
            "replay": EXTRA["replay"]}


def schema():
    forms = catalog()["features"]
    return {"type": "object", "title": "Ten-form Inter profile", "additionalProperties": False,
            "required": ["version", "base", "choices"],
            "properties": {"version": {"type": "integer", "const": 3}, "base": {"const": "inter"},
                           "choices": {"type": "object", "additionalProperties": False, "required": list(forms),
                                       "properties": {k: {"type": "boolean", "title": v["title"]}
                                                      for k, v in forms.items()}}}}


def plan(profile):
    from . import BASES
    if not isinstance(profile, dict) or set(profile) != {"version", "base", "choices"}:
        raise Fault("PROFILE_SHAPE", required=schema()["required"])
    if type(profile["version"]) is not int or profile["version"] != 3:
        raise Fault("PROFILE_VERSION", expected=3)
    if profile["base"] != "inter":
        raise Fault("FEATURE_BASE", supported=["inter"], reason="The extended forms use Inter's own alternates.")
    choices = profile["choices"]
    forms = catalog()["forms"]
    if not isinstance(choices, dict) or choices.keys() != forms.keys():
        raise Fault("CHOICES", expected=list(forms))
    for key in forms:
        if type(choices[key]) is not bool:
            raise Fault("EXPECTED_BOOLEAN", path="choices." + key)
    bits = "".join(str(int(choices[k])) for k in forms)
    return {"base": "inter", "id": bits, "family": "Beck Pairwise X" + bits,
            "tags": {tag: choices[k] == active for k, (tag, active, _) in forms.items()},
            "source_sha256": BASES["inter"]["sha256"]}


def prepare_template():
    from . import prepare, license_text
    cat = catalog()
    validate_fitting(cat)
    raw, reference, lookup = prepare("inter", EXTRA["features"])
    font = read_font(raw)
    rename_static(font, family="Beck Pairwise X" + "0" * len(cat["forms"]), style="Regular", version=VERSION,
                  description="Inter 4.001 Latin subset with ten fitted forms and a contextual r.",
                  license_text=license_text("inter"))
    maps = {key: lookup[tag] for key, (tag, _, _) in cat["forms"].items()}
    data, program = template(font, maps, cat["series"])
    return data, program, reference


def verify(data, reference, info):
    from . import verify as verify_reader
    check_tables(data)
    with read_font(data) as font:
        if font["name"].getBestFamilyName() != info["family"]:
            raise Fault("INSTANCE_FAMILY", expected=info["family"])
    verify_reader(data, reference, info["tags"], "inter")
    result = hb.Font(hb.Face(data))
    lines = [EXTRA["sample"], *EXTRA["replay"], *(line for entry in EXTRA["features"].values()
                                                for line in entry["lines"])]
    for text in lines:
        for line in text.splitlines():
            expected = shape(reference, line, info["tags"])
            if any(not g[0] for g in expected) or shape(result, line) != expected:
                raise Fault("INSTANCE_SHAPE", text=line, profile=info["id"])


def build(profile, out):
    from . import license_text
    info = plan(profile)
    data, program, reference = prepare_template()
    choices = {key: profile["choices"][key] for key in program["writes"]}
    raw = instance(data, program, choices)
    verify(raw, reference, info)
    web = woff2(raw, lambda decoded: verify(decoded, reference, info))
    stem = info["family"].replace(" ", "")
    files = {stem + ".ttf": raw, stem + ".woff2": web, "inter-OFL.txt": license_text("inter").encode(),
             stem + ".json": json.dumps({"version": 3, "base": "inter", "choices": choices}, indent=2).encode()}
    return {**info, "files": [out.add(name, value) for name, value in files.items()]}


def matrix(page):
    data, program, reference = prepare_template()
    keys = list(program["writes"])
    # Cover the two extremes and every switch in isolation on each site build.
    # The separate release probe traverses all combinations and one-bit neighbors.
    for selected in [[], keys, *([k] for k in keys)]:
        choices = {k: k in selected for k in keys}
        info = plan({"version": 3, "base": "inter", "choices": choices})
        verify(instance(data, program, choices), reference, info)
    report = {"templates": 1, "bytes": len(data), "profiles": 2 ** len(keys),
              "checked_profiles": len(keys) + 2}
    payload = {"source": page.asset("fonts/inter-extended.ttf", data) if page else None,
               "program": program, "catalog": catalog()}
    return report, payload
