"""Compile the public examples with the same standalone tool an agent downloads."""
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from ..fonts import Fault, ROOT, read_font, sha256
from ..outlines import outline_source
from ..starter import source_files, source_spec
from . import build, presets, runner


def _check(data, project, original):
    def outline(font, char):
        glyph = font.getBestCmap()[ord(char)]
        return font["glyf"][glyph].getCoordinates(font["glyf"])

    with read_font(data) as font:
        if (font["name"].getBestFamilyName() != project["name"] or
                font.getBestCmap().keys() != original.getBestCmap().keys()):
            raise Fault("PRESET_FONT", family=project["name"])
        for codepoint, glyph in font.getBestCmap().items():
            char = chr(codepoint)
            edit = project["edits"].get(char)
            if edit:
                match = list(map(list, outline(font, char)[0])) == edit["points"]
            else:
                match = outline(font, char) == outline(original, char)
            if not match or font["hmtx"][glyph][0] != original["hmtx"][original.getBestCmap()[codepoint]][0]:
                raise Fault("PRESET_GLYPH", family=project["name"], codepoint=codepoint)


def _files(node, script, slug, project, original, license_data):
    target = script.parent / slug
    result = subprocess.run([node, script, "build", "--from", slug, "--out", target],
                            capture_output=True, text=True)
    if result.returncode:
        raise Fault("PRESET_BUILD", slug=slug, reason=(result.stdout or result.stderr)[:500])
    stem = project["name"].replace(" ", "")
    names = {"kit": stem + ".zip", "project": stem + ".beck", "ttf": stem + "-Regular.ttf",
             "woff2": stem + "-Regular.woff2", "proof": "proof.html", "license": "OFL.txt",
             "readme": "README.txt"}
    files = {k: (target / filename).read_bytes() for k, filename in names.items()}
    sample = ROOT / "examples/field-notes" / slug
    with ZipFile(BytesIO(files["kit"])) as kit:
        members = [name for key, name in names.items() if key != "kit"]
        if (sorted(kit.namelist()) != sorted(members) or
                any(kit.read(names[k]) != data for k, data in files.items() if k != "kit") or
                files["project"] != (sample / names["project"]).read_bytes() or
                files["license"] != license_data or files["license"] != (sample / "OFL.txt").read_bytes()):
            raise Fault("PRESET_KIT", slug=slug)
    for kind in ("ttf", "woff2"):
        _check(files[kind], project, original)
    return {key: (names[key], data) for key, data in files.items()}


def _asset(out, path, data):
    report = out.add("site/" + path, data)
    return {"url": path, "sha256": report["sha256"], "bytes": report["bytes"]}


def stage(out):
    """Publish only through Outputs, after the skill pin and both kits have passed."""
    node = shutil.which("node")
    if not node:
        raise Fault("NODE_REQUIRED", reason="Install Node.js 18+ to build the full collection site.")
    source, designs = outline_source(), presets()
    code = runner(source, designs)
    digest = sha256(code)
    skill = (ROOT / "SKILL.md").read_bytes()
    if f"BECK_SHA256={digest}\n".encode() not in skill:
        raise Fault("SKILL_STALE", expected=digest, hint="Review ./beck agent and update the pin in SKILL.md.")
    out.add("site/skill.md", skill)
    build(out, site=True, source=source, designs=designs)
    portable = build(out, source=source, designs=designs, path="site/workbench/workbench.html")
    original, license_data = source_files(ROOT, source_spec(ROOT))
    out.add("site/workbench/source/IBMPlexMono-Regular.ttf", original)
    out.add("site/workbench/source/OFL.txt", license_data)
    catalog = {"version": 1, "skill": "skill.md", "workbench": "workbench/",
               "offline": {"url": "workbench/workbench.html", "bytes": portable["bytes"], "sha256": portable["sha256"]},
               "agent": _asset(out, f"workbench/beck-{digest}.cjs", code), "fonts": {}}
    with TemporaryDirectory() as folder, read_font(original) as donor:
        script = Path(folder) / "beck.cjs"
        script.write_bytes(code)
        for slug, design in designs.items():
            project = design["project"]
            files = _files(node, script, slug, project, donor, license_data)
            catalog["fonts"][slug] = {
                "name": project["name"], "specimen": slug + "/", "customize": "workbench/?font=" + slug,
                "description": design["description"], "sample": design["sample"],
                "edited": sorted(project["edits"]), "source": project["source"],
                "files": {key: _asset(out, f"{slug}/{name}", data) for key, (name, data) in files.items()},
            }
    return catalog
