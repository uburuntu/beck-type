"""A staged, reproducible build. Compiler options come from the project schema."""
from importlib.metadata import version, PackageNotFoundError
from io import BytesIO
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

from . import VERSION
from .project import DEFAULT_EPOCH, Problem, SOURCES, digest, encode, filenames, inputs
from .validation import check, read


def tools(editable):
    names = ["fonttools", "uharfbuzz", "brotli"]
    if editable:
        names += ["fontmake", "glyphsLib", "ufo2ft", "ttfautohint-py"]
    try:
        return {"beck": VERSION, **{name: version(name) for name in names}}
    except PackageNotFoundError as exc:
        raise Problem("BUILD_TOOLS_MISSING", hint="Install the build extra from toolkit[build]") from exc


def invoke(work, epoch, name, tool, *args):
    env = {**os.environ, "SOURCE_DATE_EPOCH": str(epoch), "TZ": "UTC", "PYTHONHASHSEED": "0"}
    # Use the same interpreter and do not load modules from the caller's checkout.
    result = subprocess.run([sys.executable, "-I", "-m", tool, *args], cwd=work,
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise Problem("COMPILER_FAILED", file=name, tool=tool, status=result.returncode,
                      log=result.stdout[-1800:].decode("utf8", errors="replace").strip())


def exclude(source, work, names):
    import openstep_plist as plist

    data = plist.loads(source.read_text(encoding="utf8"), use_numbers=True)
    for name in names:
        matches = [i for i in data.get("instances", []) if i.get("name") == name]
        if len(matches) != 1:
            raise Problem("INSTANCE_UNKNOWN", name=name, matches=len(matches))
        matches[0]["exports"] = 0
    scratch = work / source.name
    scratch.write_text(plist.dumps(data), encoding="utf8")
    return scratch


def nonhinting(path):
    # GASP smoothing and symmetric grid fitting at every ppem. This sets
    # scan conversion defaults only. Never overwrite an existing hint program.
    font = TTFont(BytesIO(path.read_bytes()), recalcTimestamp=False)
    if any(key in font for key in ("fpgm", "prep", "cvt ")):
        raise Problem("HINT_CONFLICT", file=path.name)
    font["gasp"] = newTable("gasp")
    font["gasp"].gaspRange = {65535: 15}
    font["prep"] = newTable("prep")
    font["prep"].program = Program()
    font["prep"].program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
    font.save(path)


def compile_target(source, target, output, work, epoch):
    fmt = "variable" if target.get("variable") else output.suffix[1:]
    if target.get("exclude_instances"):
        source = exclude(source, work, target["exclude_instances"])
    options = [SOURCES[source.suffix.lower()], source, "-o", fmt, "--output-path", output]
    if "instance" in target:
        options += ["-i", "^" + re.escape(target["instance"]) + "$"]
    if target.get("keep_overlaps"):
        options.append("--keep-overlaps")
    if target.get("hint") == "ttfautohint":
        options.append("--no-autohint")
    # Multi-format invocations can decompose the TTF's components when making CFF.
    invoke(work, epoch, output.name, "fontmake", *options)
    if not output.is_file():
        raise Problem("OUTPUT_MISSING", file=output.name, instance=target.get("instance"))
    if target.get("hint") == "ttfautohint":
        hinted = work / "hinted.ttf"
        invoke(work, epoch, output.name, "ttfautohint", "--no-info", output, hinted)
        hinted.replace(output)
    if target.get("hint") == "nonhinting":
        nonhinting(output)


def package(stage, metadata):
    members = {f.name: digest(f.read_bytes()) for f in stage.iterdir()}
    (stage / "build.json").write_bytes(encode({**metadata, "members": members}))
    archive = stage / "fonts.zip"
    with ZipFile(archive, "w") as output:
        for name in sorted([*members, "build.json"]):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, (stage / name).read_bytes())
    return digest(archive.read_bytes())


def build(root, project, project_sha, fingerprints, out, baseline=None):
    if "license" not in project or not (root / project["license"]).is_file():
        raise Problem("LICENSE_REQUIRED", hint="Set license to the project-relative redistribution terms")
    if not (root / project["license"]).read_bytes().strip():
        raise Problem("LICENSE_EMPTY")
    if out.exists() or out.is_symlink():
        raise Problem("OUTPUT_EXISTS", path=str(out))
    for path in fingerprints:
        if out.resolve().is_relative_to((root / path).resolve()):
            raise Problem("OUTPUT_IN_SOURCE", path=path)
    editable = any(Path(t["source"]).suffix.lower() in SOURCES for t in project["targets"])
    versions = tools(editable)
    epoch = project.get("epoch", DEFAULT_EPOCH)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".beck-") as tmp:
        work = Path(tmp).resolve()
        src, stage = work / "source", work / "output"
        stage.mkdir()
        for name in fingerprints:
            orig, copy = root / name, src / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            if orig.is_dir():
                shutil.copytree(orig, copy)
            else:
                shutil.copyfile(orig, copy)
        if inputs(src, project) != fingerprints:
            raise Problem("INPUTS_CHANGED")
        shutil.copyfile(src / project["license"], stage / "LICENSE.txt")
        for i, target in enumerate(project["targets"]):
            source = src / target["source"]
            output = stage / target["file"]
            if source.suffix.lower() in SOURCES:
                temp = work / str(i)
                temp.mkdir()
                compile_target(source, target, output, temp, epoch)
            else:
                shutil.copyfile(source, output)
            for web in filenames(target)[1:]:
                font, _ = read(output)
                font.flavor = Path(web).suffix[1:]
                font.save(stage / web)
        report = check(root, project, stage, baseline)
        if not report["ok"]:
            return report
        if inputs(root, project) != fingerprints:
            raise Problem("INPUTS_CHANGED")
        sha = package(stage, {"version": 1, "tools": versions, "epoch": epoch, "inputs": fingerprints,
                              "project_sha256": project_sha, "fonts": report["fonts"]})
        if out.exists() or out.is_symlink():
            raise Problem("OUTPUT_EXISTS", path=str(out))
        stage.rename(out)
    return {**report, "out": str(out), "archive_sha256": sha, "tools": versions}
