"""Restore explicitly requested default-layer drawings from a trusted UFO 3 master."""
from collections import defaultdict
from pathlib import Path
import shutil
from types import SimpleNamespace
from xml.parsers.expat import ExpatError

from fontTools.misc import plistlib
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader
from fontTools.ufoLib.errors import UFOLibError

from .project import digest, encode


def _path(path):
    if not isinstance(path, (str, Path)):
        raise ValueError("Expected a path to a UFO directory")
    path = Path(path).absolute()
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("UFO paths cannot contain symbolic links")
    path = path.resolve()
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
    """Plan a repair, writing a new UFO only if explicitly requested and unblocked."""
    if (not isinstance(chars, str) or not chars or len(set(chars)) != len(chars)
            or any(not char.isprintable() or char.isspace() for char in chars)):
        raise ValueError("Provide distinct, visible Unicode characters")
    source, reference = _path(source), _path(reference)
    if source == reference:
        raise ValueError("Use a separate reference UFO")
    if out is not None:
        out = _path(out)
        if out.parent != source.parent or out.exists():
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
