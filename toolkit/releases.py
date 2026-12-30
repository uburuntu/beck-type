"""Build a self-contained font release from declared inputs, never from dist/."""
import base64
from importlib import import_module, metadata
import json
from pathlib import Path
import tomllib

import uharfbuzz as hb

from . import integrity
from .fonts import ROOT, Fault, as_bytes, pinned, read_font, sha256, shape
from .outputs import Outputs, archive


# This is the build path, independent of the checkout, branch and working tree.
# Include the release writer itself so a recipient can regenerate the entire ZIP.
COMPILER = {"becktype.py", "pyproject.toml", "uv.lock", "toolkit/release.html", "toolkit/REBUILD.md.in"} | {
    f"toolkit/{name}.py" for name in (
        "__init__", "adapters", "cli", "compatibility", "diff", "fonts", "instances", "integrity", "mixer",
        "opentype", "outputs", "overlay", "proofs", "releases", "scaffold", "starter", "static")
}


def _json(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def _input(name):
    if not isinstance(name, str) or Path(name).is_absolute() or ".." in Path(name).parts:
        raise Fault("RELEASE_INPUT", path=name)
    path = ROOT / name
    if path.resolve() != path or not path.is_relative_to(ROOT) or not path.is_file():
        raise Fault("RELEASE_INPUT", path=name)
    return path


def _snapshot(inputs, sources):
    files = {"compiler/" + path: _input(path).read_bytes() for path in sorted(COMPILER | set(inputs))}
    for source in sources:
        for key, pin in (("path", "sha256"), ("license", "license_sha256")):
            path = source[key]
            data = pinned(_input(path), source[pin])
            files["compiler/" + path] = data
            if key == "license":
                files["fonts/" + Path(path).parent.name + "-OFL.txt"] = data
    return files


def _compiler(files):
    project = tomllib.loads(files["compiler/pyproject.toml"].decode())["project"]
    lock = tomllib.loads(files["compiler/uv.lock"].decode())
    deps = {p["name"]: p["version"] for p in lock["package"] if "registry" in p["source"]}
    for name, expected in deps.items():
        actual = metadata.version(name)
        if actual != expected:
            raise Fault("RELEASE_DEPENDENCY", package=name, expected=expected, actual=actual)
    return {"name": project["name"], "version": project["version"],
            "python": project["requires-python"], "dependencies": deps}


def _inspect(fonts, features):
    """Check every documented example against both actual formats."""
    faces = []
    names = set()
    for path, raw in sorted(fonts.items()):
        if not path.endswith(".ttf"):
            continue
        font = read_font(raw)
        web_path = path[:-4] + ".woff2"
        if web_path not in fonts:
            raise Fault("RELEASE_FILES", path=web_path)
        web = read_font(fonts[web_path])
        web.flavor = None
        formats = [hb.Font(hb.Face(data)) for data in (raw, as_bytes(web))]
        names.add((font["name"].getBestFamilyName(), font["name"].getDebugName(5).removeprefix("Version ")))
        for feature in features:
            for case in ("sample", "control"):
                text, settings = feature[case], feature["settings"]
                left, right = [shape(f, text, settings) for f in formats]
                if not left or any(g[0] == 0 for g in left) or left != right:
                    raise Fault("RELEASE_EXAMPLE", path=path, feature=feature["id"], case=case)
                if any(settings.values()):
                    off = dict.fromkeys(settings, False)
                    if (shape(formats[0], text, off) != left) != (case == "sample"):
                        raise Fault("RELEASE_SWITCH", path=path, feature=feature["id"], case=case)
        faces.append({"name": Path(path).name, "style": font["name"].getBestSubFamilyName(),
                      "sha256": sha256(raw), "data": base64.b64encode(raw).decode()})
    if len(names) != 1:
        raise Fault("RELEASE_FONTS")
    name, version = names.pop()
    return name, version, faces


def _documents(files, family, recipe, compiler, name, version, faces):
    features, adapter = recipe["features"], recipe["adapter"]
    upstream = recipe["sources"][0]["name"]
    data = {"ink": recipe.get("ink", "blue"), "family": name, "version": version, "fonts": faces, "features": features, "source": upstream,
            "adapter": adapter["id"], "compiler": compiler["version"]}
    html = files["compiler/toolkit/release.html"].decode()
    mark = files.get("compiler/families/cover/monogram.html", b"").decode()
    for token, value in (("<!--monogram.html-->", mark),
                         ("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c"))):
        if html.count(token) != 1:
            raise Fault("TEMPLATE_SLOT", slot=token)
        html = html.replace(token, value)
    files["specimen.html"] = html.encode()
    files["features.json"] = _json(features)
    lines = [f"# {name} {version}", "", f"Built from {upstream} with the {adapter['id']} adapter.",
             "", "Open specimen.html for an offline proof. Settings describe the build. The output column "
             "shows the OpenType settings to apply to these examples in the exported font.", "",
             "| Choice | Result | Build | Output | Example | Comparison |", "|---|---|---|---|---|---|"]
    for row in features:
        css = ", ".join(f'"{k}" {int(v)}' for k, v in row["settings"].items()) or "Default"
        cells = (row["title"], row["value"], row["detail"], css, row["sample"], row["control"])
        lines.append("| " + " | ".join(c.replace("|", r"\|").replace("\n", " ") for c in cells) + " |")
    files["FEATURES.md"] = ("\n".join(lines) + "\n").encode()
    readme = files["compiler/toolkit/REBUILD.md.in"].decode()
    files["README.md"] = readme.replace("@FAMILY@", family.id).replace("@NAME@", name).encode()


def assemble(family, profile, inputs):
    """Return a canonical ZIP. Only the trusted local family package executes."""
    package = import_module(family.module)
    project = getattr(package, "project", package)
    describe = getattr(project, "release_recipe", None)
    if not describe:
        raise Fault("RELEASE_UNSUPPORTED", family=family.id)
    recipe = describe(profile)
    files = _snapshot(inputs, recipe["sources"])
    compiler = _compiler(files)
    adapter = recipe["adapter"]
    files["profile.json"] = _json(recipe["profile"])
    files["adapter.json"] = _json(adapter)
    files["schema.json"] = _json(package.schema())

    # Run the family's existing build and all its checks, in memory. In particular,
    # never trust a TTF from the caller's output directory or a supplied ZIP.
    out = Outputs(".")
    package.build(recipe["profile"], out)
    fonts = {"fonts/" + path.name: data for path, data in out.files.items() if path.suffix in (".ttf", ".woff2")}
    files.update(fonts)
    name, version, faces = _inspect(fonts, recipe["features"])
    _documents(files, family, recipe, compiler, name, version, faces)
    comparison = getattr(project, "release_comparison", None)
    if comparison:
        files["comparison.html"] = comparison(recipe["profile"], out)
        files["README.md"] += (
            b"\nOpen comparison.html to try both variants offline. It starts on the released choice. "
            b"The fonts/ directory and specimen.html contain only the selected variant.\n"
        )
    index = {k: {"bytes": len(v), "sha256": sha256(v)} for k, v in sorted(files.items())}
    compiler["sha256"] = integrity.compiler_digest(index)
    files["manifest.json"] = _json({
        "format": "beck-type.release", "version": 1, "family": family.id, "name": name,
        "font_version": version, "sources": recipe["sources"], "compiler": compiler,
        "adapter": {"id": adapter["id"], "version": adapter["version"], "sha256": index["adapter.json"]["sha256"]},
        "files": index,
    })
    return archive(files, stored=True)


def _report(data, manifest):
    return {**{k: manifest[k] for k in ("family", "name", "font_version", "adapter", "compiler")},
            "sha256": sha256(data), "bytes": len(data), "entries": len(manifest["files"]) + 1,
            "fonts": {k: v for k, v in manifest["files"].items() if k.startswith("fonts/") and k.endswith((".ttf", ".woff2"))}}


def _stage(data, manifest, out):
    report = _report(data, manifest)
    digest = report["sha256"]
    name = f'{manifest["name"].replace(" ", "")}-{manifest["font_version"]}-{digest[:12]}.zip'
    report["files"] = [out.add(name, data), out.add(name + ".sha256", f"{digest}  {name}\n".encode())]
    return report


def release(family, profile, inputs, out):
    data = assemble(family, profile, inputs)
    manifest, _ = integrity.verify(data)
    return _stage(data, manifest, out)


def check(path, expected=None, *, rebuild=None, out=None):
    """Optionally reproduce from a registered compiler, comparing before writing."""
    manifest, files = integrity.read(path, expected)
    data = archive(files, stored=True)
    if rebuild is None:
        return {**_report(data, manifest), "pinned": expected is not None}
    generated = rebuild(manifest["family"], json.loads(files["profile.json"]))
    if generated != data:
        fresh, actual = integrity.verify(generated)
        mismatch = next(k for k in sorted(files.keys() | actual.keys()) if files.get(k) != actual.get(k))
        raise Fault("RELEASE_MISMATCH", path=mismatch, expected=sha256(data), actual=sha256(generated),
                    compiler_changed=manifest["compiler"] != fresh["compiler"])
    report = _report(data, manifest) if out is None else _stage(generated, manifest, out)
    return {**report, "pinned": expected is not None, "identical": True}
