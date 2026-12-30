"""Inspect Glyphs 3 layer widths and prepare a private compiler input."""
from math import isfinite
from pathlib import Path
import re

from .project import Problem, line


def _load(source):
    try:
        import openstep_plist as plist
    except ImportError as exc:
        raise Problem("BUILD_TOOLS_MISSING", hint="Install the build extra from toolkit[build]") from exc
    try:
        data = plist.loads(source.read_text(encoding="utf8"), use_numbers=True)
    except Exception as exc:
        raise Problem("GLYPHS_INVALID", file=source.name, reason=type(exc).__name__) from exc
    if not isinstance(data, dict) or data.get(".formatVersion") != 3:
        raise Problem("GLYPHS_VERSION", file=source.name, expected=3)
    return plist, data


def _records(data, key):
    records = data.get(key, [])
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise Problem("GLYPHS_INVALID", field=key)
    return records


def _exported(data):
    exported = {}
    seen = set()
    for glyph in _records(data, "glyphs"):
        name = glyph.get("glyphname")
        export = glyph.get("export", 1)
        if not line(name) or name in seen or export not in (0, 1, "0", "1"):
            raise Problem("GLYPHS_INVALID", field="glyphs")
        seen.add(name)
        if export in (1, "1"):
            exported[name] = glyph
    if not exported:
        raise Problem("GLYPHS_INVALID", reason="No exported glyphs")
    return exported


def layer_widths(source: Path, allowed: list[int]) -> dict:
    """Check every layer, including auxiliary layers, and require all masters."""
    if not isinstance(allowed, list) or not allowed or not all(type(w) is int and 0 <= w <= 65535 for w in allowed):
        raise Problem("WIDTHS_INVALID")
    _, data = _load(source)
    masters = [m.get("id") for m in _records(data, "fontMaster")]
    if not masters or not all(map(line, masters)) or len(set(masters)) != len(masters):
        raise Problem("GLYPHS_INVALID", field="fontMaster")
    glyphs = _exported(data)
    issues = []
    count = 0
    for name, glyph in glyphs.items():
        widths = {}
        for layer in _records(glyph, "layers"):
            key = layer.get("layerId")
            if not line(key) or key in widths:
                raise Problem("GLYPHS_INVALID", field="layerId", glyph=name)
            width = layer.get("width")
            if width == "0":
                width = 0
            if width is not None and (type(width) not in (int, float) or isinstance(width, float) and not isfinite(width)):
                raise Problem("GLYPHS_INVALID", field="width", glyph=name, layer=key)
            widths[key] = width
            count += 1
            if width not in allowed:
                issues.append({"code": "LAYER_WIDTH", "glyph": name, "layer": key, "width": width})
        missing = [key for key in masters if key not in widths]
        if missing:
            issues.append({"code": "LAYER_MISSING", "glyph": name, "masters": missing})
        if len(set(widths.values())) > 1:
            issues.append({"code": "LAYER_MISMATCH", "glyph": name, "widths": widths})
    return {"ok": not issues, "checked": len(glyphs), "layers": count, "masters": len(masters),
            "allowed": allowed, "issues": issues}


_NAME = r"[A-Za-z_][A-Za-z0-9_.-]*"
_SINGLE = re.compile(rf"sub[ \t]+({_NAME})[ \t]+by[ \t]+({_NAME})[ \t]*;")


def _rules(features, glyphs):
    """Accept one literal single substitution per line, with optional # comments."""
    mappings = {}
    for path in features:
        try:
            lines = path.read_text(encoding="utf8").splitlines()
        except (OSError, UnicodeError) as exc:
            raise Problem("FEATURE_UNREADABLE", file=path.name) from exc
        start = len(mappings)
        for n, raw in enumerate(lines, 1):
            rule = raw.partition("#")[0].strip()
            if not rule:
                continue
            match = _SINGLE.fullmatch(rule)
            if not match or "NULL" in match.groups():
                raise Problem("FEATURE_SYNTAX", file=path.name, line=n, expected="sub old by new;")
            old, new = match.groups()
            for name in (old, new):
                if name not in glyphs:
                    raise Problem("FEATURE_GLYPH", file=path.name, line=n, glyph=name)
            if old in mappings or old == new:
                raise Problem("FEATURE_CONFLICT", file=path.name, line=n, glyph=old)
            mappings[old] = new
        if start == len(mappings):
            raise Problem("FEATURE_EMPTY", file=path.name)
    return "\n".join(f"sub {old} by {new};" for old, new in mappings.items())


def prepare(source: Path, dest: Path, *, exclude_instances: list[str], family: str | None,
            features: list[Path], tag: str = "calt") -> None:
    """Edit only selected Glyphs records. Never replace the original source."""
    plist, data = _load(source)
    for name in exclude_instances:
        matches = [i for i in _records(data, "instances") if i.get("name") == name]
        if len(matches) != 1:
            raise Problem("INSTANCE_UNKNOWN", name=name, matches=len(matches))
        matches[0]["exports"] = 0
    if family is not None:
        if not line(family) or not line(data.get("familyName")):
            raise Problem("GLYPHS_INVALID", field="familyName")
        data["familyName"] = family
    if features:
        targets = [f for f in _records(data, "features") if f.get("tag") == tag]
        if (not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z0-9]{4}", tag) or len(targets) != 1
                or any(targets[0].get(key, 0) not in (0, "0") for key in ("disabled", "automatic"))
                or not isinstance(targets[0].get("code", ""), str)):
            raise Problem("FEATURE_TARGET", tag=tag, matches=len(targets))
        code = targets[0].get("code", "")
        targets[0]["code"] = code + "\n" + _rules(features, _exported(data))
    try:
        text = plist.dumps(data, sort_keys=False, float_precision=17)
        with dest.open("x", encoding="utf8") as file:
            file.write(text)
    except FileExistsError as exc:
        raise Problem("OUTPUT_EXISTS", file=dest.name) from exc
    except (ValueError, TypeError, OSError) as exc:
        raise Problem("GLYPHS_WRITE", file=dest.name, reason=type(exc).__name__) from exc
