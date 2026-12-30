"""Strict project data. Loading a plan never imports a downstream repository."""
import hashlib
import json
from pathlib import Path
import re

from .repertoire import PROFILES
from .shaping import validate_case

BINARIES = {".ttf", ".otf", ".woff", ".woff2"}
SOURCES = {".glyphs": "-g", ".designspace": "-m", ".ufo": "-u"}
DEFAULT_EPOCH = 1577836800
VERSION = 1


class Problem(Exception):
    def __init__(self, code, **details):
        super().__init__(code)
        self.error = {"code": code, **details}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def decode(raw):
    def object_pairs(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Duplicate key")
        return dict(pairs)

    def invalid(value):
        raise ValueError("Invalid number")

    try:
        return json.loads(raw.decode("utf8"), object_pairs_hook=object_pairs, parse_constant=invalid)
    except (ValueError, RecursionError) as exc:
        raise Problem("JSON_INVALID", reason=str(exc)) from exc


def require(condition, field, rule):
    if not condition:
        raise Problem("PROJECT_INVALID", field=field, reason=rule)


def fields(value, path, allowed, required=()):
    require(isinstance(value, dict), path, "Expected an object")
    for key in sorted(set(value) - set(allowed)):
        require(False, f"{path}.{key}", "Unknown field")
    for key in required:
        require(key in value, f"{path}.{key}", "Required field")


def line(value):
    return isinstance(value, str) and value.strip() and value.isprintable()


def relative(value, field):
    require(line(value) and "\\" not in value and ":" not in value
            and all(x not in ("", ".", "..") for x in value.split("/")), field, "Use a project-relative path")


def local(root, name):
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise Problem("PATH_ESCAPE", path=name)
    return path


def basename(value, field):
    relative(value, field)
    require("/" not in value and not re.search(r'[<>"|?*]', value)
            and not value.endswith((" ", ".")) and not re.match(
                r"(?i)^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)", value),
            field, "Use a portable filename")


def unique(items, path, predicate):
    require(isinstance(items, list) and all(predicate(x) for x in items)
            and len(set(items)) == len(items), path, "Expected a list of distinct valid values")


def tests(options, path):
    fields(options, path, ("languages", "normalization", "widths", "features", "cases", "upem", "weight", "fixed_pitch"))
    for key in ("languages", "normalization"):
        unique(options.get(key, []), path + "." + key, lambda x: isinstance(x, str) and x in PROFILES)
    unique(options.get("features", []), path + ".features",
           lambda x: line(x) and re.fullmatch(r"[a-zA-Z0-9]{4}", x))
    if "widths" in options:
        unique(options["widths"], path + ".widths", lambda x: type(x) is int and 0 <= x <= 65535)
        require(options["widths"], path + ".widths", "Provide all permitted advances including zero")
    for key, lower, upper in (("upem", 16, 16384), ("weight", 1, 1000)):
        if key in options:
            require(type(options[key]) is int and lower <= options[key] <= upper, path + "." + key,
                    f"Expected an integer in {lower}..{upper}")
    require(type(options.get("fixed_pitch", False)) is bool, path + ".fixed_pitch", "Expected boolean")
    cases = options.get("cases", [])
    require(isinstance(cases, list), path + ".cases", "Expected an array")
    for i, case in enumerate(cases):
        try:
            validate_case(case)
        except ValueError as exc:
            raise Problem("PROJECT_INVALID", field=f"{path}.cases[{i}]", reason=str(exc)) from exc


def merged(project, target):
    """Per-target checks can add cases, never silently turn off global cases."""
    common, extra = project.get("checks", {}), target.get("checks", {})
    checks = {**common, **extra}
    for key in ("cases", "languages", "normalization", "features"):
        checks[key] = common.get(key, []) + extra.get(key, [])
    return checks


def filenames(target):
    path = Path(target["file"])
    return [path.name, *(path.with_suffix("." + ext).name for ext in target.get("web", []))]


def validate(project):
    fields(project, "project", ("version", "family", "epoch", "license", "checks", "targets", "glyphs", "pins"),
           ("version", "targets"))
    require(type(project["version"]) is int and project["version"] == VERSION, "version", "Expected 1")
    if "family" in project:
        require(line(project["family"]), "family", "Expected family name")
    epoch = project.get("epoch", DEFAULT_EPOCH)
    require(type(epoch) is int and 0 <= epoch <= 2147483647, "epoch", "Expected a Unix timestamp in 0..2147483647")
    if "license" in project:
        relative(project["license"], "license")
    if "pins" in project:
        require(isinstance(project["pins"], dict) and project["pins"], "pins", "Provide all input digests")
        for path, sha in project["pins"].items():
            relative(path, "pins")
            require(line(sha) and re.fullmatch("[a-f0-9]{64}", sha), "pins." + path, "Expected SHA-256")
    tests(project.get("checks", {}), "checks")
    require(isinstance(project["targets"], list) and project["targets"], "targets", "Provide at least one target")
    if "glyphs" in project:
        options = project["glyphs"]
        fields(options, "glyphs", ("widths", "rename", "append", "feature"))
        require(options, "glyphs", "Provide a Glyphs source policy")
        if "widths" in options:
            tests({"widths": options["widths"]}, "glyphs")
        if "rename" in options:
            require(line(options["rename"]) and options["rename"] == project.get("family"),
                    "glyphs.rename", "Use the same name as the required output family")
        if "feature" in options:
            require(options.get("append") and line(options["feature"])
                    and re.fullmatch("[a-zA-Z0-9]{4}", options["feature"]),
                    "glyphs.feature", "Provide a four-character tag and rules to append")
        if "append" in options:
            rules = options["append"]
            require(isinstance(rules, list) and rules and "rename" in options, "glyphs.append",
                    "Use a distinct family name and a nonempty list of feature inputs")
            paths = set()
            for i, rule in enumerate(rules):
                field = f"glyphs.append[{i}]"
                fields(rule, field, ("path", "sha256"), ("path", "sha256"))
                relative(rule["path"], field + ".path")
                require(rule["path"].endswith(".fea") and rule["path"] not in paths,
                        field + ".path", "Use distinct .fea files")
                paths.add(rule["path"])
                require(line(rule["sha256"]) and re.fullmatch("[a-f0-9]{64}", rule["sha256"]),
                        field + ".sha256", "Expected a lowercase SHA-256 digest")
    outputs = set()
    for i, t in enumerate(project["targets"]):
        key = f"targets[{i}]"
        fields(t, key, ("source", "sha256", "file", "web", "variable", "instance", "hint",
                        "keep_overlaps", "exclude_instances", "checks"), ("source", "file"))
        relative(t["source"], key + ".source")
        basename(t["file"], key + ".file")
        src = Path(t["source"]).suffix.lower()
        suffix = Path(t["file"]).suffix.lower()
        require(src in BINARIES | SOURCES.keys(), key + ".source", "Unknown font format")
        require(suffix in BINARIES and suffix == Path(t["file"]).suffix, key + ".file", "Use a lowercase font extension")
        if "sha256" in t:
            require(line(t["sha256"]) and re.fullmatch("[a-f0-9]{64}", t["sha256"]), key + ".sha256",
                    "Expected a lowercase SHA-256 digest")
        unique(t.get("web", []), key + ".web", lambda x: x in ("woff", "woff2"))
        if "glyphs" in project:
            require(src == ".glyphs", key + ".source", "Glyphs policies require only .glyphs sources")
        if src in BINARIES:
            require(src == suffix, key + ".file", "An existing font keeps its format")
            require(not any(opt in t for opt in ("instance", "variable", "exclude_instances", "hint", "keep_overlaps")),
                    key, "Compilation options need editable sources")
            require(not t.get("web") or src in (".ttf", ".otf"), key + ".web", "Generate web formats from desktop fonts")
        else:
            require(suffix in (".ttf", ".otf"), key + ".file", "Compile a desktop font and use web for web formats")
            variable = t.get("variable", False)
            require(type(variable) is bool and not (variable and (src == ".ufo" or suffix != ".ttf")),
                    key + ".variable", "Variable builds need Glyphs or Designspace input and TTF output")
            require(type(t.get("keep_overlaps", False)) is bool, key + ".keep_overlaps", "Expected boolean")
            static_instance = src != ".ufo" and not variable
            require(("instance" in t) == static_instance and (not static_instance or line(t["instance"])),
                    key + ".instance", "Only static Glyphs and Designspace builds need the full instance name")
            unique(t.get("exclude_instances", []), key + ".exclude_instances", line)
            require(not t.get("exclude_instances") or (variable and src == ".glyphs"),
                    key + ".exclude_instances", "Only supported for Glyphs variable builds")
            if "hint" in t:
                require(suffix == ".ttf" and t["hint"] == ("nonhinting" if variable else "ttfautohint"),
                        key + ".hint", "Use ttfautohint on a static TTF or nonhinting on a variable TTF")
        tests(t.get("checks", {}), key + ".checks")
        checks = merged(project, t)
        for field in ("features", "languages", "normalization", "cases"):
            values = [c["id"] for c in checks[field]] if field == "cases" else checks[field]
            require(len(values) == len(set(values)), key + ".checks." + field, "Duplicate check")
        for name in filenames(t):
            require(name.casefold() not in outputs, key + ".file", "Output collision at " + name)
            outputs.add(name.casefold())
    return project


def load(path):
    raw = path.read_bytes()
    return validate(decode(raw)), digest(raw)


def inputs(root, project):
    """Fingerprint the declared inputs and Designspace masters, including UFO files."""
    result = {}

    def add(name):
        if name in result:
            return
        path = local(root, name)
        if path.suffix.lower() == ".ufo" and not path.is_dir():
            raise Problem("UFO_INVALID", path=name)
        if path.suffix.lower() == ".ufo":
            tree = {}
            for file in sorted(path.rglob("*")):
                if file.is_symlink():
                    raise Problem("PATH_SYMLINK", path=str(file.relative_to(root)))
                if not file.is_file() and not file.is_dir():
                    raise Problem("INPUT_NOT_REGULAR", path=str(file.relative_to(root)))
                if file.is_file():
                    tree[file.relative_to(path).as_posix()] = digest(file.read_bytes())
            if not tree or "metainfo.plist" not in tree:
                raise Problem("UFO_INVALID", path=name)
            result[name] = digest(encode(tree))
        elif not path.is_file():
            raise Problem("INPUT_MISSING", path=name)
        else:
            result[name] = digest(path.read_bytes())
        if path.suffix.lower() == ".designspace":
            from fontTools.designspaceLib import DesignSpaceDocument

            try:
                design = DesignSpaceDocument.fromfile(path)
            except Exception as exc:
                raise Problem("DESIGNSPACE_INVALID", path=name) from exc
            if not design.sources:
                raise Problem("DESIGNSPACE_MASTER", path=name)
            for master in design.sources:
                if (not master.path or not master.filename or Path(master.filename).is_absolute()
                        or Path(master.path).suffix.lower() != ".ufo"):
                    raise Problem("DESIGNSPACE_MASTER", path=name)
                file = Path(master.path).resolve()
                if not file.is_relative_to(root.resolve()):
                    raise Problem("PATH_ESCAPE", path=name)
                add(file.relative_to(root.resolve()).as_posix())

    for target in project["targets"]:
        name = target["source"]
        add(name)
        if "sha256" in target and target["sha256"] != result[name]:
            raise Problem("SOURCE_CHANGED", path=name, expected=target["sha256"], actual=result[name])
    for rule in project.get("glyphs", {}).get("append", []):
        name = rule["path"]
        add(name)
        if rule["sha256"] != result[name]:
            raise Problem("SOURCE_CHANGED", path=name, expected=rule["sha256"], actual=result[name])
    if "license" in project:
        add(project["license"])
    if "pins" in project:
        pins = project["pins"]
        if pins.keys() != result.keys():
            raise Problem("INPUT_SET_CHANGED", missing=sorted(pins.keys() - result.keys()),
                          unpinned=sorted(result.keys() - pins.keys()))
        for name, expected in sorted(pins.items()):
            if result[name] != expected:
                raise Problem("SOURCE_CHANGED", path=name, expected=expected, actual=result[name])
    return result
