"""Registration for trusted packages inside the Beck Type source tree."""
import json
from pathlib import Path

from toolkit.cli import Family
from toolkit.fonts import ROOT, Fault

# Keep Pairwise first as the CLI default. New packages use local manifests.
CORE = (
    Family("pairwise", "Beck Pairwise", "families.pairwise", "examples/reader.json", "pairwise"),
    Family("wayline", "Beck Wayline", "families.wayline", "examples/wayline.json", "wayline"),
)


def collection(root: Path = ROOT):
    """Read metadata only. Never accept an import path from project data."""
    from toolkit.scaffold import valid_id

    families = list(CORE)
    for path in sorted((root / "families").glob("*/family.json")):
        slug = path.parent.name
        expected = {"id": slug, "route": slug, "example": f"families/{slug}/example.json"}
        if not valid_id(slug) or path.is_symlink() or path.parent.is_symlink():
            raise Fault("FAMILY_PATH", path=str(path))
        try:
            record = json.loads(path.read_text(encoding="utf8"))
        except ValueError as exc:
            raise Fault("FAMILY_MANIFEST", path=str(path), detail=str(exc)) from exc
        if (not isinstance(record, dict) or set(record) != {*expected, "name"}
                or any(record[k] != v for k, v in expected.items())
                or not isinstance(record["name"], str) or not record["name"].strip()):
            raise Fault("FAMILY_MANIFEST", path=str(path), expected=expected)
        for name in ("example.json", "__init__.py"):
            required = path.parent / name
            if required.is_symlink() or not required.is_file():
                raise Fault("FAMILY_PATH", path=str(required))
        families.append(Family(module="families." + slug, **record))
    return tuple(families)
