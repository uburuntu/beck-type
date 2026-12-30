"""Inspect and check the actual artifact, including decoded WOFF and WOFF2."""
from collections import Counter
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont

from .compare import compare_artifacts
from .normalization import normalization
from .project import Problem, digest, filenames, local, merged
from .repertoire import coverage
from .shaping import probe_all


def read(path):
    if not path.is_file():
        raise Problem("FONT_MISSING", path=str(path))
    data = path.read_bytes()
    try:
        font = TTFont(BytesIO(data), recalcTimestamp=False, checkChecksums=2)
        if not font.getBestCmap() or not {"head", "name", "hmtx", "post", "OS/2"} <= set(font.keys()):
            raise ValueError("Expected a font with a Unicode cmap and horizontal metrics")
        if not {"CFF ", "CFF2", "glyf"}.intersection(font.keys()):
            raise ValueError("No supported outlines")
        suffix = font.flavor or ("ttf" if font.sfntVersion == "\x00\x01\x00\x00" else "otf")
        if path.suffix.lower() != "." + suffix:
            raise Problem("FORMAT_MISMATCH", path=str(path), actual=suffix)
        # Read every table now to trigger checksum failures before making a claim.
        for tag in font.reader.keys():
            font.reader[tag]
        return font, digest(data)
    except Problem:
        raise
    except Exception as exc:
        raise Problem("FONT_INVALID", path=str(path), reason=type(exc).__name__) from exc


def inventory(font):
    names = font["name"]
    return {
        "family": names.getBestFamilyName(), "style": names.getBestSubFamilyName(),
        "weight": font["OS/2"].usWeightClass, "upem": font["head"].unitsPerEm,
        "fixed_pitch": bool(font["post"].isFixedPitch),
        "glyphs": len(font.getGlyphOrder()), "mapped": len(font.getBestCmap()),
        "widths": dict(Counter(w for w, _ in font["hmtx"].metrics.values())),
        "axes": {a.axisTag: [a.minValue, a.defaultValue, a.maxValue]
                 for a in font["fvar"].axes} if "fvar" in font else {},
        "instances": [{"style": names.getDebugName(i.subfamilyNameID), "at": i.coordinates}
                      for i in font["fvar"].instances] if "fvar" in font else [],
        "features": sorted({r.FeatureTag for table in ("GSUB", "GPOS")
                            if table in font and font[table].table.FeatureList
                            for r in font[table].table.FeatureList.FeatureRecord}),
        "tables": sorted(str(tag) for tag in font.reader.keys()),
    }


def audit(path, checks, *, family=None, variable=None, baseline=None, match="mapped", survey=False):
    font, sha = read(path)
    issues = []
    try:
        info = inventory(font)
        languages = [coverage(font, lang) for lang in checks.get("languages", [])]
        spelling = normalization(font, checks.get("languages" if survey else "normalization", []))
        cases = probe_all(font, checks["cases"]) if checks.get("cases") else []
        for key in ("upem", "fixed_pitch", "weight"):
            if key in checks and info[key] != checks[key]:
                issues.append({"code": "METRIC_MISMATCH", "key": key,
                               "expected": checks[key], "actual": info[key]})
        if family and info["family"] != family:
            issues.append({"code": "FAMILY_MISMATCH", "expected": family, "actual": info["family"]})
        if variable is not None and variable != bool(info["axes"]):
            issues.append({"code": "VARIATION_MISMATCH", "expected_variable": variable})
        if "widths" in checks:
            unexpected = [{"glyph": name, "advance": width}
                          for name, (width, _) in font["hmtx"].metrics.items() if width not in checks["widths"]]
            if unexpected:
                issues.append({"code": "WIDTH_UNEXPECTED", "allowed": checks["widths"],
                               "count": len(unexpected), "examples": unexpected[:8]})
        for tag in checks.get("features", []):
            if tag not in info["features"]:
                issues.append({"code": "FEATURE_MISSING", "feature": tag})
        if not survey:
            issues.extend({"code": "LANGUAGE_INCOMPLETE", "language": item["language"]}
                          for item in languages if not item["complete"])
            issues.extend({"code": "NORMALIZATION_FAILED", "language": item["language"]}
                          for item in spelling if not item["ok"])
        issues.extend({"code": case["code"], "id": case["id"]} for case in cases if not case["ok"])
        report = {"file": path.name, "sha256": sha, **info, "languages": languages, "cases": cases}
        if spelling:
            report["normalization"] = spelling
        if baseline is not None:
            previous, previous_sha = read(baseline)
            delta = compare_artifacts(previous, font, previous_sha, sha, match=match)
            report["comparison"] = delta
            if not delta["ok"]:
                issues.append({"code": delta["code"]})
        return {**report, "ok": not issues, "issues": issues}
    except Problem:
        raise
    except Exception as exc:
        raise Problem("FONT_INVALID", path=str(path), reason=type(exc).__name__) from exc


def check(root, project, artifacts=None, baseline=None, match="mapped"):
    results = []
    for target in project["targets"]:
        editable = Path(target["source"]).suffix.lower() in (".glyphs", ".designspace", ".ufo")
        if artifacts is None and (editable or target.get("web")):
            raise Problem("ARTIFACTS_REQUIRED", hint="Check the output directory with --artifacts DIR")
        for name in filenames(target):
            path = local(artifacts, name) if artifacts is not None else local(root, target["source"])
            try:
                report = audit(path, merged(project, target), family=project.get("family"),
                               variable=target.get("variable", False) if editable else None,
                               match=match, baseline=local(baseline, name) if baseline is not None else None)
                results.append({**report, "file": name})
            except Problem as exc:
                results.append({"ok": False, "file": name, "issues": [exc.error]})
    return {"ok": all(r["ok"] for r in results), "fonts": results}
