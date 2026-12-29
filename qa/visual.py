"""Compare release text with reviewed, unhinted TrueType drawings and positions."""
import argparse
from html import escape
import json
from pathlib import Path
import sys

from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa.release import read_asset
from toolkit.fonts import read_font, sha256
from toolkit.outputs import Outputs

BASELINE = Path(__file__).with_name("visual-baseline.json")


def specimens():
    """Each key maps to a specific bank slot. Avoid stale files and unrelated variants."""
    for base, series in (("inter", "A"), ("ss3", "B")):
        for bits in ("0000", "1111"):
            yield f"Pairwise {series}{bits}", "pairwise", ("bank", base, bits), f"{base}-{bits}", "Ila0 rn m", {}
    for style in ("Regular", "Bold"):
        yield (f"Pairwise M1111 {style}", "pairwise", ("mixer", "bank", style, "1111"),
               f"plexmono-{style}-1111", "--> [####------] [1254376589] (+)", {})
        for route, family in (("wayline", "Wayline"), ("wayline-narrow", "Wayline Narrow")):
            yield (f"{family} {style}", route, ("bank", style), f"Beck{family.replace(' ', '')}-{style}",
                   "--> <--> ----> ->", {"ss06": True})
        yield (f"Signal {style}", "signal", ("bank", style), f"BeckSignal-{style}",
               "[####------] [9081726354] (+)(!)(-)", {"ss07": True, "ss08": True, "ss09": True})


CASES = {stem: (title, route, slot, text, settings) for title, route, slot, stem, text, settings in specimens()}


def measure(raw, text, settings):
    """Keep advances, offsets and paths in font units. Ignore names, table order and hints."""
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.language = "und"
    buffer.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(raw)), buffer, settings)
    with read_font(raw) as font:
        glyphs = font.getGlyphSet()
        run = []
        for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            if not info.codepoint:
                raise ValueError(f"Missing glyph at cluster {info.cluster} in {text!r}")
            pen = SVGPathPen(glyphs)
            glyphs[font.getGlyphName(info.codepoint)].draw(pen)
            run.append([info.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset,
                        pen.getCommands()])
        hhea = font["hhea"]
        return {"text": text, "settings": settings, "upem": font["head"].unitsPerEm,
                "line": [hhea.ascent, hhea.descent, hhea.lineGap], "run": run}


def capture(site, selected):
    pages, samples, digests = {}, {}, {}
    for stem in selected:
        _, route, slot, text, settings = CASES[stem]
        if route not in pages:
            html = (site / route / "index.html").read_text(encoding="utf8")
            pages[route], _ = json.JSONDecoder().raw_decode(html.partition("const data=")[2])
        url = pages[route]
        for key in slot:
            url = url[key]
        raw = read_asset(site / route, stem, url)
        samples[stem] = measure(raw, text, settings)
        digests[stem] = sha256(raw)
    return samples, digests


def encode(record):
    return (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()


def baseline_bytes(samples, reason):
    """Keep exactly one glyph per line for review and omit the source binaries."""
    # Compact only the runs. The outer keys and each case stay easy to find.
    lines = ['{', '  "version": 1,', '  "reason": ' + json.dumps(reason) + ',', '  "samples": {']
    for index, (key, sample) in enumerate(samples.items()):
        meta = {k: v for k, v in sample.items() if k != "run"}
        lines.append('    ' + json.dumps(key) + ': ' + json.dumps(meta)[:-1] + ', "run": [')
        lines.append(",\n".join("      " + json.dumps(glyph) for glyph in sample["run"]))
        lines.append("    ]}" + ("," if index + 1 < len(samples) else ""))
    return ("\n".join([*lines, "  }", "}", ""])).encode()


def load(path):
    record = json.loads(path.read_bytes())
    if (record["version"] != 1 or not isinstance(record["reason"], str)
            or not record["reason"].strip() or not record["samples"]):
        raise ValueError(f"Invalid visual baseline in {path}")
    return record


def changes(a, b):
    if a is None or b is None:
        return ["sample added" if a is None else "sample removed"]
    fields = [f"{key} {a[key]} → {b[key]}" for key in ("text", "settings", "upem", "line")
              if a[key] != b[key]]
    if len(a["run"]) != len(b["run"]):
        fields.append(f"glyph count {len(a['run'])} → {len(b['run'])}")
    labels = ("cluster", "x advance", "y advance", "x offset", "y offset", "outline")
    for i, (left, right) in enumerate(zip(a["run"], b["run"])):
        for key, old, new in zip(labels, left, right, strict=True):
            if old != new:
                fields.append(f"glyph {i} · {key}" + ("" if key == "outline" else f" {old} → {new}"))
    return fields


def compare(actual, expected, previous=None):
    """Separate candidate drift from a baseline edit that a reviewer should see."""
    approved = expected["samples"]
    base = (previous or expected)["samples"]
    reason = expected["reason"].strip()
    missing_reason = (previous and previous["reason"].strip() == reason and base != approved)
    rows = {}
    for key in sorted(set(base) | set(approved) | set(actual)):
        candidate = actual.get(key)
        drift = approved.get(key) != candidate
        before = approved.get(key) if drift else base.get(key)
        delta = changes(before, candidate)
        state = ("unexpected" if drift or (delta and missing_reason) else "review" if delta else "match")
        rows[key] = {"state": state, "changes": delta, "before": before, "candidate": candidate}
    return rows


def drawing(sample):
    if sample is None:
        return "", 0
    x = y = 0
    paths = []
    for _, ax, ay, dx, dy, path in sample["run"]:
        if path:
            paths.append(f'<path transform="translate({int(x + dx)} {int(y + dy)})" d="{escape(path)}"/>')
        x += ax
        y += ay
    scale = 1000 / int(sample["upem"])
    return f'<g transform="scale({scale} {-scale})">{"".join(paths)}</g>', x * scale


def proof(row):
    """Render both sides on the same em, baseline and horizontal scale."""
    (old, w1), (new, w2) = (drawing(row[key]) for key in ("before", "candidate"))
    end = max(w1, w2) + 80

    def layer(label, content):
        return f"""<figure><figcaption>{label}</figcaption>
        <svg role="img" aria-label="{label}" viewBox="-80 -940 {end+80} 1240">
        <path d="M-80 0H{end}" stroke="#c9ceca" vector-effect="non-scaling-stroke"/>
        {content}</svg></figure>"""

    block = layer("Before", old) + layer("Candidate", new)
    if row["changes"] and old and new:
        block += layer("Overlay · before in teal, candidate in vermilion",
                       f'<g fill="#00817b">{old}</g><g fill="#cb391b" style="mix-blend-mode:multiply">{new}</g>')
    return block


def html(rows, reason, digests, compare_base=False):
    counts = {status: sum(row["state"] == status for row in rows.values())
              for status in ("unexpected", "review", "match")}
    parts = []
    for key, row in sorted(rows.items(), key=lambda item: tuple(counts).index(item[1]["state"])):
        title = CASES[key][0] if key in CASES else key
        sample = row["candidate"] or row["before"]
        settings = " ".join(f"{tag}={int(flag)}" for tag, flag in sample["settings"].items())
        state = row["state"]
        repro = "uv run --locked python qa/visual.py"
        if compare_base:
            repro = ("git show HEAD^1:qa/visual-baseline.json > dist/previous.json\n"
                     + repro + " --previous dist/previous.json")
        elif key in CASES:
            repro += " --case " + key
        detail = " · ".join(row["changes"])
        parts.append(f"""<section class="{state}"><h2>{escape(title)} <small>{state}</small></h2>
        <code>{escape(sample["text"])}</code> <span>{escape(settings) or 'Default shaping'}</span>
        <div class="proof">{proof(row)}</div>
        <details {'open' if state != 'match' else ''}><summary>Evidence and reproduction</summary>
        <p>{escape(detail or "The approved drawings and positions match.")}</p>
        <p>Candidate TTF SHA-256 · {escape(digests.get(key, "absent"))}</p>
        <pre>./beck site\n{escape(repro)}</pre></details></section>""")
    template = Path(__file__).with_name("visual.html").read_text(encoding="utf8")
    if counts["unexpected"]:
        summary = f'{counts["unexpected"]} unexpected change' + ("s" if counts["unexpected"] > 1 else "")
    elif counts["review"]:
        summary = f'{counts["review"]} change' + ("s" if counts["review"] > 1 else "") + " for review"
    else:
        summary = f'All {counts["match"]} samples match' if len(rows) > 1 else "Sample matches"
    return template.replace("<!--CONTENT-->", f"<h1>{summary}</h1><p>{escape(reason)}</p>" + "".join(parts))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path("dist/site"))
    parser.add_argument("--out", type=Path, default=Path("dist/visual"))
    parser.add_argument("--previous", type=Path, help="Also compare the PR base snapshot")
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--propose", metavar="REASON", help="Stage a full proposed baseline for review")
    args = parser.parse_args(argv)
    if args.case and (args.previous or args.propose is not None):
        parser.error("Use the full set for proposals and base comparisons")
    expected = load(BASELINE)
    previous = load(args.previous) if args.previous else None
    selected = [args.case] if args.case else CASES
    if args.case:
        expected["samples"] = {k: s for k, s in expected["samples"].items() if k == args.case}
    current, digests = capture(args.site, selected)
    rows = compare(current, expected, previous)
    errors = [key for key, row in rows.items() if row["state"] == "unexpected"]
    reason = expected["reason"]
    if previous and expected["samples"] != previous["samples"] and reason.strip() == previous["reason"].strip():
        errors.append("BASELINE_REASON_REQUIRED")
    out = Outputs(args.out)
    if args.propose is not None:
        if not args.propose.strip() or args.propose.strip() == reason.strip():
            parser.error("Describe the new drawing change")
        out.add("proposal.json", baseline_bytes(current, args.propose.strip()))
    if "BASELINE_REASON_REQUIRED" in errors:
        reason = "Please explain the baseline update. The reason is unchanged from the base revision."
    out.add("index.html", html(rows, reason, digests, previous is not None).encode())
    out.add("changes.json", encode({"errors": errors, "sha256": digests, "samples": rows}))
    out.publish()
    print(json.dumps({"ok": not errors, "samples": len(rows), "errors": errors, "proof": str(args.out / 'index.html')}))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
