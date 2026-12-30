"""Restore named default-layer drawings in a UFO 3 master or a Designspace set."""
from collections import defaultdict
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from xml.parsers.expat import ExpatError

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.misc import plistlib
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader
from fontTools.ufoLib.errors import UFOLibError

from .project import digest, encode


def _checked_path(path):
    path = path.absolute()
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("Restoration paths cannot contain symbolic links")
    return path.resolve()


def _path(path):
    path = _checked_path(path)
    if path.suffix.lower() != ".ufo" or any(p.suffix.lower() == ".ufo" for p in path.parents):
        raise ValueError("Use a standalone .ufo directory")
    return path


def tree_sha256(path: Path) -> str:
    """Use the same sorted relative file hashes as a project input pin."""
    if path.is_symlink() or not path.is_dir():
        raise ValueError("Expected a UFO directory without symbolic links")
    tree = {}
    for file in path.rglob("*"):
        if file.is_symlink() or not (file.is_file() or file.is_dir()):
            raise ValueError("UFOs cannot contain symbolic links or special files")
        if file.is_file():
            tree[file.relative_to(path).as_posix()] = digest(file.read_bytes())
    return digest(encode(tree))


class _Master:
    def __init__(self, reader):
        if reader.formatVersionTuple.major != 3:
            raise ValueError("Restoration requires UFO 3")
        self.info = SimpleNamespace()
        reader.readInfo(self.info)
        if not all(getattr(self.info, key, None) for key in ("familyName", "styleName", "unitsPerEm")):
            raise ValueError("Both masters need familyName, styleName and unitsPerEm")
        self.glyphs = reader.getGlyphSet()
        files = set()
        for filename in self.glyphs.contents.values():
            if (Path(filename).name != filename or "\\" in filename or ":" in filename
                    or not filename.lower().endswith(".glif") or filename.casefold() in files):
                raise ValueError("Expected unique GLIF filenames in the default layer")
            files.add(filename.casefold())
        self.unicodes = self.glyphs.getUnicodes()
        self.names = defaultdict(list)
        for name, values in self.unicodes.items():
            for value in values:
                self.names[value].append(name)
        self.grouped = {name for members in reader.readGroups().values() for name in members}
        self.kerned = {name for pair in reader.readKerning() for name in pair}
        self.skipped = set(reader.readLib().get("public.skipExportGlyphs", []))

    def drawing(self, name):
        data = SimpleNamespace()
        pen = RecordingPointPen()
        self.glyphs.readGlyph(name, data, pen)
        if getattr(data, "name", None) != name:
            raise ValueError("GLIF name does not match contents.plist")
        return data, pen.value


def _drawing_problem(name, source, reference, selected, ancestors=()):
    """Every base must be explicit in this request or already identical."""
    if name in ancestors:
        return {"code": "COMPONENT_CYCLE", "glyph": name}
    if name == ".notdef":
        return {"code": "GLYPH_CONFLICT", "glyph": name}
    if name not in reference.glyphs:
        return {"code": "REFERENCE_COMPONENT_MISSING", "glyph": name}
    data, commands = reference.drawing(name)
    if getattr(data, "image", None):
        return {"code": "IMAGE_REFERENCE", "glyph": name}
    if name not in selected:
        if name not in source.glyphs:
            return {"code": "COMPONENT_MISSING", "glyph": name}
        if source.drawing(name) != (data, commands):
            return {"code": "COMPONENT_CHANGED", "glyph": name}
    for operation, args, _ in commands:
        if operation == "addComponent":
            issue = _drawing_problem(args[0], source, reference, selected, ancestors + (name,))
            if issue:
                return issue
    if not ancestors:
        pen = AreaPen(reference.glyphs)
        pen.skipMissingComponents = False
        reference.glyphs[name].draw(pen)
        if not pen.value:
            return {"code": "BLANK_GLYPH", "glyph": name}
    return None


def _plan(source, reference, chars, folder):
    missing, blockers, additions = [], [], {}
    for field in ("familyName", "styleName", "unitsPerEm", "openTypeOS2WeightClass",
                  "openTypeOS2WidthClass", "italicAngle"):
        if getattr(source.info, field, None) != getattr(reference.info, field, None):
            blockers.append({"code": "MASTER_MISMATCH", "field": field})

    filenames = {f.name.casefold() for f in folder.iterdir()}
    for char in chars:
        value = ord(char)
        codepoint = f"U+{value:04X}"
        if value in source.names:
            blockers.append({"code": "UNICODE_CONFLICT", "codepoint": codepoint})
            continue
        names = reference.names[value]
        name = names[0] if len(names) == 1 else None
        missing.append({"character": char, "codepoint": codepoint, "glyph": name})
        if name is None:
            code = "REFERENCE_AMBIGUOUS" if names else "REFERENCE_MISSING"
            blockers.append({"code": code, "codepoint": codepoint})
            continue
        filename = reference.glyphs.contents[name]
        if not name or name == ".notdef" or name in source.glyphs:
            code = "GLYPH_CONFLICT"
        elif len(reference.unicodes[name]) != 1:
            code = "MULTIPLE_UNICODES"
        elif filename.casefold() in filenames:
            code = "FILENAME_CONFLICT"
        elif name in source.grouped or name in reference.grouped:
            code = "GROUP_REVIEW"
        elif name in source.kerned or name in reference.kerned:
            code = "KERNING_REVIEW"
        elif name in source.skipped or name in reference.skipped:
            code = "EXPORT_DISABLED"
        else:
            additions[name] = filename
            continue
        blockers.append({"code": code, "glyph": name})
    for name in additions:
        issue = _drawing_problem(name, source, reference, additions)
        if issue:
            blockers.append({"requested": name, **issue})
    # A lost base may also be referenced by surviving drawings. Never leave
    # those references dangling in what looks like a successful repair.
    if not blockers:
        for name, bases in source.glyphs.getComponentReferences().items():
            for base in bases:
                if base not in source.glyphs and base not in additions:
                    blockers.append({"code": "COMPONENT_MISSING", "glyph": base, "used_by": name})
    return missing, blockers, additions


def _write(out, source, reference, additions, contents, report):
    # Reserve the new sibling exclusively. Only the new copy is ever edited.
    out.mkdir(mode=0o700)
    try:
        shutil.copytree(source, out, symlinks=True, dirs_exist_ok=True)
        if tree_sha256(out) != report["source_sha256"]:
            raise ValueError("Source changed during restoration")
        for file in additions.values():
            with (out / "glyphs" / file).open("xb") as target:
                target.write((reference / "glyphs" / file).read_bytes())
        (out / "glyphs" / "contents.plist").write_bytes(plistlib.dumps({**contents, **additions}))
        if tree_sha256(reference) != report["reference_sha256"]:
            raise ValueError("Reference changed during restoration")
        report.update(changed=list(additions), out=str(out), output_sha256=tree_sha256(out))
    except BaseException:
        shutil.rmtree(out)
        raise


def restore(source: Path, reference: Path, chars: str, out: Path | None = None) -> dict:
    """Plan a repair. Write a fresh copy only when every requested change is safe."""
    if (not isinstance(chars, str) or not chars or len(set(chars)) != len(chars)
            or any(not char.isprintable() or char.isspace() for char in chars)):
        raise ValueError("Provide distinct, visible Unicode characters")
    try:
        source, reference = Path(source), Path(reference)
        out = Path(out) if out is not None else None
    except TypeError as exc:
        raise ValueError("Expected source, reference and optional destination paths") from exc
    try:
        if source.suffix.lower() == ".designspace":
            return _designspace(source, reference, chars, out)
        return _one(source, reference, chars, out)
    except OSError as exc:
        raise ValueError(f"Cannot complete restoration: {exc}") from exc


def _one(source, reference, chars, out, *, staged=False):
    source, reference = _path(source), _path(reference)
    if source == reference:
        raise ValueError("Use a separate reference UFO")
    if out is not None:
        out = _path(out)
        if (not staged and out.parent != source.parent) or out.exists():
            raise ValueError("Output must be a new sibling .ufo directory")
    try:
        report = {"source_sha256": tree_sha256(source), "reference_sha256": tree_sha256(reference),
                  "changed": [], "out": None, "output_sha256": None}
        with UFOReader(source) as current, UFOReader(reference) as earlier:
            master = _Master(current)
            missing, blockers, additions = _plan(master, _Master(earlier), chars, source / "glyphs")
            report.update(missing=missing, blockers=blockers)
            if out is not None and not blockers:
                _write(out, source, reference, additions, master.glyphs.contents, report)
        return report
    except (OSError, UFOLibError, ExpatError, KeyError, TypeError, NotImplementedError,
            AssertionError, IndexError, RecursionError) as exc:
        raise ValueError(f"Cannot restore UFO drawings: {exc}") from exc


def _designspace(source, reference, chars, out):
    """Recover the same missing set in every master or leave the destination absent."""
    source, reference = _checked_path(source), _checked_path(reference)
    if not source.is_file() or not reference.is_dir():
        raise ValueError("Use a Designspace file with a trusted master directory")
    if out is not None:
        destination = _checked_path(out)
        if (destination.exists() or not out.parent.is_dir()
                or any(p.suffix.lower() == ".ufo" for p in (destination, *destination.parents))
                or destination.is_relative_to(source.parent) or destination.is_relative_to(reference)):
            raise ValueError("Choose a fresh directory outside the source and reference "
                             "trees, under an existing parent")
    xml = source.read_bytes()
    try:
        document = DesignSpaceDocument.fromstring(xml)
    except Exception as exc:
        raise ValueError("Cannot parse Designspace") from exc
    skipped = document.lib.get("public.skipExportGlyphs", [])
    if not isinstance(skipped, list) or any(not isinstance(name, str) for name in skipped):
        raise ValueError("Expected a list of glyph names in public.skipExportGlyphs")
    names, seen = [], set()
    for master in document.sources:
        name = master.filename
        if (not name or not name.endswith(".ufo") or "\\" in name or ":" in name
                or any(part in ("", ".", "..") for part in name.split("/")) or master.layerName
                or name.casefold() in seen):
            raise ValueError("Expected distinct project-relative default-layer UFO masters")
        names.append(name)
        seen.add(name.casefold())
    if not names:
        raise ValueError("Designspace contains no masters")
    masters = {name: _one(source.parent / name, reference / name, chars, None) for name in names}
    for master in document.sources:
        plan = masters[master.filename]
        disabled = set(skipped).union(master.mutedGlyphNames)
        for item in plan["missing"]:
            if item["glyph"] in disabled:
                plan["blockers"].append({"code": "EXPORT_DISABLED", "glyph": item["glyph"]})
    blockers = [{**issue, "master": name} for name in names for issue in masters[name]["blockers"]]
    if not blockers and any(masters[n]["missing"] != masters[names[0]]["missing"] for n in names):
        blockers.append({"code": "GLYPH_NAMES_DIFFER"})
    report = {"masters": masters, "blockers": blockers, "designspace_sha256": digest(xml),
              "changed": [], "out": None}
    if blockers or out is None:
        return report
    with TemporaryDirectory(dir=out.parent, prefix=".beck-") as temp:
        stage = Path(temp) / "sources"
        stage.mkdir()
        (stage / source.name).write_bytes(xml)
        for name in names:
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            result = _one(source.parent / name, reference / name, chars, target, staged=True)
            if result["blockers"] or any(result[k] != masters[name][k]
                                         for k in ("source_sha256", "reference_sha256", "missing")):
                raise ValueError("Master changed during restoration")
            masters[name] = {**result, "out": str(out / name)}
        # An early master could change while later ones are staged.
        for name, result in masters.items():
            if (tree_sha256(_path(source.parent / name)) != result["source_sha256"]
                    or tree_sha256(_path(reference / name)) != result["reference_sha256"]):
                raise ValueError("Master changed during restoration")
        if source.read_bytes() != xml or out.exists() or out.is_symlink():
            raise ValueError("Designspace or destination changed during restoration")
        stage.rename(out)
    report.update(changed=names, out=str(out / source.name))
    return report
