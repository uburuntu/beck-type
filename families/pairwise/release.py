"""Describe a checked Pairwise profile without serializing any reader text."""
from . import adapters, charts, extended, mono, studies


# The original two variable sources predate the static source.json convention.
_ROMAN = {
    "inter": ("inter", studies.INTER_OFL),
    "ss3": ("sourcesans3", "09746787287a289323b0ec3cff4d1a4a801331b82b7207c1e186f5d26619a392"),
}


def _source(base, style="Regular"):
    if base in _ROMAN:
        from . import BASES
        spec = BASES[base]
        slug, license_hash = _ROMAN[base]
        return {"name": f"{spec['label']} {spec['revision']}",
                "url": "https://github.com/google/fonts/tree/main/ofl/" + slug,
                "path": f"vendor/{base}/roman.ttf", "sha256": spec["sha256"],
                "license": f"vendor/{base}/OFL.txt", "license_sha256": license_hash}
    pins = studies.SOURCE if base == "inconsolata" else mono.SOURCE.catalog
    font, license_spec = pins["styles"][style], pins["license"]
    return {"name": pins["upstream"], "url": pins["source"],
            "path": f"vendor/{base}/{font['file']}", "sha256": font["sha256"],
            "license": f"vendor/{base}/{license_spec['file']}", "license_sha256": license_spec["sha256"]}


def _diagrams(info):
    profile = info["profile"]
    catalog = mono.inspect()
    adapter = {"version": catalog["version"], "id": catalog["base"], "style": profile["style"],
               "sha256": info["source_sha256"], "contracts": info["contracts"],
               "tags": info["tags"], "defaults": info["defaults"]}
    controls = {"wayline.arrows": "->", "signal.bars": "[---###----]",
                "signal.sparks": "[123456789]", "signal.status": "(-1)"}
    rows = []
    for key, item in catalog["features"].items():
        tag = info["tags"].get(key)
        rows.append({"id": key, "title": item["label"], "value": "Included" if tag else "Omitted",
                     "detail": f"{tag} via calt" if tag else "Plain text",
                     "sample": item["sample"], "control": controls[key],
                     "settings": {"calt": True} if tag else {}})
    return {"profile": profile, "adapter": adapter, "features": rows,
            "sources": [_source(profile["base"], profile["style"])]}


def _detail(binding, info):
    if binding["kind"] == "advance":
        return f"{info['spacing_em']:+g} em"
    tag = binding["tag"]
    if binding["kind"] == "axis":
        return f"{tag} {info['axes'][tag]}"
    return f"{tag} {'on' if info['tags'][tag] else 'off'}"


def describe(profile):
    """Keep feature order in sync with installed names, regardless of input key order."""
    from . import plan
    info = plan(profile)
    version, base = profile["version"], profile["base"]
    if version == 2:
        return _diagrams(info)

    name = next(k for k, pair in adapters.PROFILES.items() if pair == (version, base))
    adapter = adapters.checked(name).to_dict()
    choices = {key: profile["choices"][key] for key in adapter["bindings"]}
    catalog = extended.catalog()
    roman = catalog["features"]
    if version == 4:
        catalog = charts.attach(studies.metadata())[name]
    trials = {r["key"]: r for r in catalog["fitting"]["rounds"]}
    rows = []
    for key, selected in choices.items():
        item = catalog["features"][key]
        trial = trials[key]
        lines = trial["visits"][0] if version == 4 else trial["lines"]
        # Metrics affect the whole font. Use a second chart row for comparison.
        control = roman.get(key, {}).get("control")
        if control is None:
            control = {"alternate_quotes": "ok", "raised_symbols": "x + y"}.get(key, lines[1])
        rows.append({"id": key, "title": item["title"], "value": item["options"][selected],
                     "detail": _detail(adapter["bindings"][key], info),
                     "sample": item.get("sample", lines[2]), "control": control, "settings": {}})
    if "rn" in adapter["contextual"]:
        tag = adapter["contextual"]["rn"]["tag"]
        rows.append({"id": "rn", "title": "r before n", "value": "Shorter shoulder",
                     "detail": f"{tag} on by default", "sample": "modern", "control": "modem",
                     "settings": {tag: True}})
    return {"profile": {"version": version, "base": base, "choices": choices},
            "adapter": adapter, "features": rows, "sources": [_source(base)]}
