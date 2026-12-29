"""Independent checks for shipped TTFs. Run from the repository after building the site."""
import argparse
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from families import collection, pairwise
from toolkit.fonts import sha256
from toolkit.static import StaticFamily


def failures(report):
    """Match by subject, check, code and full evidence, including repeated messages."""
    found = Counter()
    checks = 0
    for subject, groups in report["results"].items():
        for rows in groups.values():
            for row in rows:
                checks += 1
                for item in row["subresults"]:
                    status = item["severity"]
                    if status in ("ERROR", "FATAL"):
                        raise RuntimeError(f'{subject}: {row["check_id"]}: {item}')
                    if status == "FAIL":
                        # Fontspector may iterate sets of glyphs in a different order.
                        message = "\n".join(sorted(item["message"].splitlines()))
                        found[subject, row["check_id"], item.get("code"), message] += 1
    if not checks or not report["summary"].get("PASS") or sum(found.values()) != report["summary"].get("FAIL", 0):
        raise RuntimeError("Incomplete Fontspector results")
    return found


def scan(folder, files, target):
    # Use the same filenames on both sides so a family message has stable subjects.
    for key, raw in files.items():
        (folder / key).write_bytes(raw)
    report = folder / "result.json"
    report.unlink(missing_ok=True)
    run = subprocess.run(["fontspector", "--profile", "universal", "--skip-network", "--full-lists",
                          "--json", report.name, *files], cwd=folder, capture_output=True, text=True)
    if run.returncode not in (0, 1) or not report.is_file():
        raise RuntimeError(run.stderr or run.stdout or "Fontspector produced no report")
    target.write_bytes(report.read_bytes())
    result = json.loads(target.read_bytes())
    messages = failures(result)
    if bool(run.returncode) != bool(messages):
        raise RuntimeError(f"Unexpected Fontspector status {run.returncode} for {target}")
    return messages


def compare(before, after, output):
    result = subprocess.run(["diffenator3", "--json", "--no-languages", before, after],
                            stdout=subprocess.PIPE, check=True)
    output.write_bytes(result.stdout)
    data = json.loads(result.stdout)
    if not data["locations"]:
        raise RuntimeError("Diffenator3 reported no test locations")
    return data


def assets(site, names):
    """Read only current links. Old content-addressed downloads can share this directory."""
    html = (site / "index.html").read_text(encoding="utf8")
    found = {}
    for name in names:
        links = set(re.findall(r'"fonts/(' + re.escape(name) + r'-[0-9a-f]{12}\.ttf)"', html))
        if len(links) != 1:
            raise ValueError(f"Expected exactly one active asset for {name}")
        path = site / "fonts" / links.pop()
        data = path.read_bytes()
        if not path.stem.endswith("-" + sha256(data)[:12]):
            raise ValueError(f"Asset digest mismatch for {path}")
        found[name] = data
    return found


def audit(site, out, temp):
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for base in pairwise.BASES:
        ref = pairwise.prepare(base)[0]
        source = scan(temp, {"Regular.ttf": ref}, out / f"{base}-prepared.json")
        variants = assets(site, [f"{base}-{i:04b}" for i in range(16)])
        for name, raw in variants.items():
            after = scan(temp, {"Regular.ttf": raw}, out / f"{name}.json")
            results[name] = difference(source, after)
        # This positive control catches a silent or misconfigured comparator.
        if base == "inter":
            zero = temp / "plain.ttf"
            slash = temp / "slash.ttf"
            zero.write_bytes(variants["inter-0000"])
            slash.write_bytes(variants["inter-0001"])
            control = compare(zero, slash, out / "zero-diff.json")
            if [g["unicode"] for loc in control["locations"] for g in loc.get("glyphs", [])] != ["U+0030"]:
                raise RuntimeError("Diffenator3 did not isolate the Pairwise zero")
    for family in collection():
        project = getattr(import_module(family.module), "project", None)
        if not isinstance(project, StaticFamily):
            continue
        originals = {style + ".ttf": project.source_bytes(style) for style in project.styles}
        source = scan(temp, originals, out / f"{family.id}-source.json")
        live = assets(site / family.route, [f"{project.stem}-{s}" for s in project.styles])
        files = {s + ".ttf": live[f"{project.stem}-{s}"] for s in project.styles}
        after = scan(temp, files, out / f"{family.id}.json")
        summary = results[family.id] = difference(source, after)
        for style, original in originals.items():
            reference = temp / "reference.ttf"
            reference.write_bytes(original)
            diff = compare(reference, temp / style, out / f"{family.id}-{Path(style).stem}-diff.json")
            if (diff["cmap_diff"] or any(loc.get(k) for loc in diff["locations"] for k in ("glyphs", "words"))):
                summary["new"].append([style, "default-rendering"])
    return results


def difference(source, after):
    return {"shared_messages": sum((source & after).values()), "new": list((after - source).elements())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=Path("dist/site"))
    cli.add_argument("--out", type=Path, default=Path("dist/quality"))
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        results = audit(args.site, args.out, Path(tmp))
    (args.out / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    regressions = [name for name, row in results.items() if row["new"]]
    print(json.dumps({"ok": not regressions, "regressions": regressions, "reports": str(args.out)}))
    sys.exit(bool(regressions))
