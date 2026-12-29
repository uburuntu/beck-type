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

import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from families import collection, pairwise, wayline
from toolkit.fonts import sha256, shape
from toolkit.instances import instance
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
        found[name] = read_asset(site, name, "fonts/" + links.pop())
    return found


def read_asset(site, stem, url):
    if not isinstance(url, str) or not re.fullmatch(r"fonts/" + re.escape(stem) + r"-[0-9a-f]{12}\.ttf", url):
        raise ValueError(f"Unexpected asset for {stem}: {url}")
    raw = (site / url).read_bytes()
    if not url.endswith(f"-{sha256(raw)[:12]}.ttf"):
        raise ValueError(f"Asset digest mismatch for {url}")
    return raw


STYLES = ("Regular", "Bold")
MIXES = tuple(f"{i:04b}" for i in range(16))


def mixer_assets(site):
    """Verify the actual profile-to-file mapping, including the unmodified choice."""
    page = (site / "index.html").read_text(encoding="utf8")
    payload, _ = json.JSONDecoder().raw_decode(page.partition("const data=")[2])
    bank = payload["mixer"]["bank"]
    if set(bank) != set(STYLES) or any(set(row) != set(MIXES) for row in bank.values()):
        raise ValueError("Expected all Pairwise mono profiles in both weights")
    return {code: {style: read_asset(site, f"plexmono-{style}-{code}", bank[style][code])
                   for style in STYLES} for code in MIXES}


def named_shape(font, text, settings=None):
    # The same drawing can have different glyph IDs in different subsets.
    return [(font.glyph_to_string(gid), *position) for gid, *position in shape(font, text, settings)]


def witnesses(plex, arrows, signal):
    """Measure each standalone release, independently of the mixer compiler."""
    plex, arrows, signal = (hb.Font(hb.Face(raw)) for raw in (plex, arrows, signal))
    controls = (("ss06", arrows), ("ss07", signal), ("ss08", signal), ("ss09", signal))
    for text, counts in (
        ("A-->B[#####-----][1254376589](+)", (3, 12, 12, 3)),
        ("Я <--> Б ----> C (!)(-) [----------] [0000000000]", (9, 12, 12, 6)),
        ("A--------->B [###----] [[1234567890]] ((+)) 1<2", (0, 0, 0, 0)),
    ):
        original = named_shape(plex, text)
        changes = {}
        for (tag, ref), count in zip(controls, counts, strict=True):
            active = named_shape(ref, text, {tag: True})
            if len(active) != len(original):
                raise RuntimeError(f"Standalone {tag} changed the glyph count on {text!r}")
            delta = {i: glyph for i, glyph in enumerate(active) if glyph != original[i]}
            if len(delta) != count or any(active[i][1:] != original[i][1:] for i in delta):
                raise RuntimeError(f"Standalone {tag} failed its reference case {text!r}")
            changes[tag] = delta
        yield text, original, changes


def check_mixture(raw, style, code, references):
    font = hb.Font(hb.Face(raw))
    for text, original, changes in references:
        expected = original.copy()
        checks = []
        for flag, (tag, delta) in zip(code, changes.items(), strict=True):
            alone = original.copy()
            if flag == "1":
                for i, glyph in delta.items():
                    expected[i] = alone[i] = glyph
            checks.append(({"calt": False, tag: True}, alone))
        checks.extend([({}, expected), ({"calt": True}, expected), ({"calt": False}, original)])
        for settings, wanted in checks:
            if named_shape(font, text, settings) != wanted:
                raise RuntimeError(f"Unexpected shaping for {style} {code} with {settings} on {text!r}")


def audit_mixer(site, out, temp):
    originals = {style + ".ttf": wayline.project.source_bytes(style) for style in STYLES}
    source = scan(temp, originals, out / "plexmono-source.json")
    arrows = assets(site / "wayline", ["BeckWayline-" + s for s in STYLES])
    signal = assets(site / "signal", ["BeckSignal-" + s for s in STYLES])
    refs = {s: list(witnesses(originals[s + ".ttf"], arrows["BeckWayline-" + s], signal["BeckSignal-" + s]))
            for s in STYLES}
    for code, styles in mixer_assets(site / "pairwise").items():
        name = "plexmono-" + code
        files = {style + ".ttf": raw for style, raw in styles.items()}
        after = scan(temp, files, out / f"{name}.json")
        for style, raw in styles.items():
            check_mixture(raw, style, code, refs[style])
        yield name, difference(source, after)


def audit_extended(site, out, temp):
    """Exercise the actual release template with every switch off and every switch on."""
    extra = pairwise.extended.EXTRA["features"]
    prepared = pairwise.prepare("inter", extra)[0]
    source = scan(temp, {"Regular.ttf": prepared}, out / "inter-extended-prepared.json")
    template = assets(site / "pairwise", ["inter-extended"])["inter-extended"]
    _, program, _ = pairwise.extended.prepare_template()
    for value in (False, True):
        name = "inter-extended-" + ("all" if value else "none")
        raw = instance(template, program, dict.fromkeys(program["writes"], value))
        after = scan(temp, {"Regular.ttf": raw}, out / f"{name}.json")
        yield name, difference(source, after)


def study_templates(folder):
    """Match each advertised bank slot and ordered edit program to a pinned build."""
    html = (folder / "index.html").read_text(encoding="utf8")
    payload, _ = json.JSONDecoder().raw_decode(html.partition("const data=")[2])
    published = payload["studies"]
    studies = pairwise.studies
    specs = studies.metadata()
    if published.keys() != specs.keys():
        raise ValueError("Expected both adaptive Pairwise studies")
    sources = {}
    for study, spec in specs.items():
        local = published[study]
        bank = local["bank"]
        if (set(bank) != set(studies.PREFIXES) or list(local["features"]) != spec["keys"]
                or any(local[k] != v for k, v in spec.items())):
            raise ValueError(f"Unexpected adaptive profiles for {study}")
        for prefix in sorted(studies.PREFIXES):
            stem = f"adaptive-{study}-{prefix}"
            item = bank[prefix]
            raw = read_asset(folder, stem, item["source"])
            template, program, reference = studies.prepare_template(study, prefix, sources=sources)
            # The browser uses object order for bit positions. Dict equality would
            # accept reordered writes and would conflate booleans with integers.
            if raw != template or json.dumps(item["program"]) != json.dumps(program):
                raise ValueError(f"Published template or program mismatch for {stem}")
            yield study, prefix, spec, raw, program, reference


def audit_studies(site, out, temp):
    baselines = {}
    for study, prefix, spec, template, program, reference in study_templates(site / "pairwise"):
        stem = f"adaptive-{study}-{prefix}"
        # Visit standard spacing first. Compare both Inter spacings against
        # the same untracked source so tracking regressions stay visible.
        baseline = (study, prefix[0] + "0" if study == "reading" else prefix)
        if baseline == (study, prefix):
            original = reference.face.blob.data
            baselines[baseline] = scan(temp, {"Regular.ttf": original}, out / f"{stem}-prepared.json")
        for value in (False, True):
            name = stem + ("-all" if value else "-none")
            forms = dict.fromkeys(program["writes"], value)
            metrics = dict(zip(spec["keys"][:2], (b == "1" for b in prefix), strict=True))
            profile = {"version": 4, "base": spec["base"], "choices": {**metrics, **forms}}
            raw = instance(template, program, forms)
            pairwise.studies.verify(raw, reference, pairwise.studies.plan(profile))
            after = scan(temp, {"Regular.ttf": raw}, out / f"{name}.json")
            yield name, difference(baselines[baseline], after)


def audit(site, out, temp):
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for base in pairwise.BASES:
        ref = pairwise.prepare(base)[0]
        source = scan(temp, {"Regular.ttf": ref}, out / f"{base}-prepared.json")
        variants = assets(site / "pairwise", [f"{base}-{i:04b}" for i in range(16)])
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
    results.update(audit_extended(site, out, temp))
    results.update(audit_studies(site, out, temp))
    results.update(audit_mixer(site, out, temp))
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
