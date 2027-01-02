"""Render only fixed labels, code points and numbers from a local Glyphry check."""

import json
import os
import subprocess
import sys
from pathlib import Path


def code(char):
    return f"U+{ord(char):04X}"


def pair(values):
    return " → ".join("absent" if v is None else str(int(v)) for v in values)


def limited(items, render):
    excerpt = ", ".join(render(x) for x in items[:16])
    return excerpt + (f" and {len(items) - 16} more" if len(items) > 16 else "")


def single(report):
    actual = report["actual"]
    result = "matched" if report["matches"] else "needs review"
    lines = [
        f"## Font revision {result}",
        "",
        f"{int(actual['unchanged'])} unchanged mappings · {int(report['checked'])} protected samples",
        "",
    ]
    for title, changes in [
        ("Observed", actual["changes"]),
        ("Unexpected", report["unexpected"]),
        ("Missing", report["missing"]),
    ]:
        for key, name in [
            ("added", "additions"),
            ("removed", "removals"),
            ("redrawn", "redraws"),
            ("metrics", "metric changes"),
        ]:
            if chars := changes[key]:
                lines.append(f"- {title} {name} ({len(chars)}) · {limited(chars, code)}")
    if wrong := report["wrong_metrics"]:
        lines.append(f"- Wrong metric values · {limited(wrong, code)}")
    if moved := report.get("changed_ink_bounds"):
        lines.append(f"- Changed ink bounds ({len(moved)}) · {limited(list(moved), code)}")
    if "line_metrics" in actual:
        old, new = actual["line_metrics"]
        for key in ("ascent", "descent", "line_gap", "windows_ascent", "windows_descent"):
            if old[key] != new[key]:
                lines.append(f"- {key} · {pair([old[key], new[key]])}")
    for side in ("before", "after"):
        if missing := report[f"incomplete_{side}"]:
            lines.append(f"- Incomplete {side} · sample indices {limited(missing, lambda x: str(int(x)))}")
    if shifts := report["shifted"]:
        lines.append(f"- Changed placement · {len(shifts)} samples (indices start at 0)")
        for row in shifts[:16]:
            lines.append(f"  - Sample {int(row['sample']['index'])} · advance {pair(row['advances'])}")
    if metrics := actual.get("metric_details"):
        lines += ["", "| Character | Advance | Left bearing |", "|---|---|---|"]
        for char, m in list(metrics.items())[:16]:
            lines.append(f"| {code(char)} | {pair(m['advance'])} | {pair(m['left_side_bearing'])} |")
        if len(metrics) > 16:
            lines.append(f"\n{len(metrics) - 16} more changed metrics in the local report.")
    return lines


def summary(report):
    if "locations" not in report:
        lines = single(report)
    else:
        locations = report["locations"]
        failed = sum(row["matches"] is False for row in locations)
        if not 1 <= len(locations) <= 32 or bool(failed) == report["matches"]:
            raise ValueError("inconsistent locations")
        # Do not interpolate arbitrary OpenType tags into Markdown.
        tag = report["axis"]
        axis = tag if tag in ("wght", "opsz", "wdth", "slnt", "ital") else "Axis"
        lines = [
            f"## Family revision · {len(locations) - failed} of {len(locations)} matched",
            "",
            "| Location | Drawings changed | Samples checked | Decision |",
            "|---|---:|---:|---|",
        ]
        details = []
        for row in locations:
            at = float(row["settings"]["axes"][0][tag]["value"])
            changed = len(row["actual"]["changes"]["redrawn"])
            checked = int(row["checked"])
            status = "Matched" if row["matches"] else "Review"
            lines.append(f"| {axis} {at} | {changed} | {checked} | {status} |")
            if not row["matches"]:
                details.extend(["", f"### {axis} {at}", *single(row)[1:]])
        lines.extend(details)
    lines += ["", "Run `glyphry check` locally for the complete report. Inspect drawings at use size.", ""]
    return "\n".join(lines)


def main():
    env = os.environ
    try:
        result = subprocess.run(
            [
                "glyphry",
                "check",
                env["REVIEW_BEFORE"],
                env["REVIEW_AFTER"],
                env["REVIEW_PLAN"],
                "--samples",
                "-",
            ],
            input=Path(env["REVIEW_SAMPLES"]).read_bytes(),
            capture_output=True,
            check=False,
        )
        report = json.loads(result.stdout)
        if result.returncode not in (0, 1) or report["matches"] is not (result.returncode == 0):
            raise ValueError("inconsistent check")
        markdown = summary(report)
        status = result.returncode
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        # File paths, stderr and malformed JSON may contain private text.
        markdown = (
            "## Font revision could not be checked\n\nVerify the local CLI, font files, plan and samples.\n"
        )
        status = 1
    with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as stream:
        stream.write(markdown)
    return status


if __name__ == "__main__":
    sys.exit(main())
