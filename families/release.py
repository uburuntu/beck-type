"""Reviewed, explicit compiler inputs. Never package a working tree by glob."""
import json

from toolkit.fonts import ROOT


def compiler_inputs(family):
    groups = json.loads((ROOT / "families/release.json").read_bytes())
    paths = set(groups["shared"])
    pending, included = [family], set()
    while pending:
        name = pending.pop()
        if name in included:
            continue
        included.add(name)
        pending.extend(groups["dependencies"].get(name, []))
        if name in groups["projects"]:
            paths.update(groups["projects"][name])
        else:
            paths.add("toolkit/starters.json")
            for path in ("__init__.py", "catalog.json", "family.json", "example.json"):
                paths.add(f"families/{name}/{path}")
    return paths | {"families/release.py"}
