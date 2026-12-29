"""The same bindings drive Pairwise compilation, portable documents and migrations."""
from toolkit.adapters import SourceAdapter
from toolkit.fonts import Fault
from . import extended, rn, studies

# Profile versions and adapter document versions evolve independently.
PROFILES = {"inter": (1, "inter"), "ss3": (1, "ss3"), "inter10": (3, "inter"),
            "reading": (4, "inter"), "coding": (4, "inconsolata")}


def binding(name):
    from . import BASES
    if name not in PROFILES:
        raise Fault("UNKNOWN_ADAPTER", supported=list(PROFILES))
    _, base = PROFILES[name]
    source = studies.SOURCE["styles"]["Regular"] if name == "coding" else BASES[base]
    forms = source.get("forms")
    metrics = {}
    axes = source.get("axes", {})
    if name in ("reading", "inter10"):
        forms = extended.catalog()["forms"]
    if name == "reading":
        axes = {"wght": axes["wght"]}
        metrics = {
            "display_size": {"kind": "axis", "default": False, "tag": "opsz", "values": [source["axes"]["opsz"], 24]},
            "open_spacing": {"kind": "advance", "default": False, "values": [0, .025]},
        }
    elif name == "coding":
        axes = {}
        forms = studies.CODING
        metrics = {
            "heavier": {"kind": "axis", "default": False, "tag": "wght", "values": [source["axes"]["wght"], 550]},
            "wide_cells": {"kind": "axis", "default": False, "tag": "wdth", "values": [source["axes"]["wdth"], 115]},
        }
    forms = {k: {"kind": "tag", "default": False, "tag": tag, "active": active, "glyph": glyph}
             for k, (tag, active, glyph) in forms.items()}
    return SourceAdapter.from_dict({
        "version": 1, "id": name, "sha256": source["sha256"], "axes": axes,
        "bindings": {**metrics, **forms},
        "contextual": {} if name == "coding" else {"rn": {"tag": "calt", "glyph": rn.ALT}},
    })


def checked(name):
    from . import vendor
    adapter = binding(name)
    base = PROFILES[name][1]
    file = studies.SOURCE["styles"]["Regular"]["file"] if name == "coding" else "roman.ttf"
    adapter.check_source(vendor(base) / file)
    return adapter


def source_adapters():
    return {name: checked(name) for name in PROFILES}


def migrate(profile, target):
    from . import plan
    info = plan(profile)  # Validate against the original version before mapping any settings.
    if profile["version"] == 2:
        raise Fault("MIGRATION_UNSUPPORTED", source="plexmono", target=target,
                    reason="Diagram profiles use cell features. Load this profile in Diagrams.")
    name = next(key for key, pair in PROFILES.items() if pair == (profile["version"], profile["base"]))
    src, dst = checked(name), checked(target)
    report = src.migrate(profile["choices"], dst)
    if not report["compatible"]:
        raise Fault("MIGRATION_UNSUPPORTED", **report)
    version, base = PROFILES[target]
    candidate = {"version": version, "base": base, "choices": report.pop("choices")}
    return {**report, "profile": candidate, "before": info, "after": plan(candidate)}
