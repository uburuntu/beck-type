"""Measure one OpenType feature in a local SFNT font. Run from the repository root.

    uv run --locked python -m toolkit.benchmark dist/BeckWayline-Regular.ttf --feature ss06

Add --text path.txt for up to four extra UTF-8 fixtures (400 kB each). Each seed
is repeated or truncated to 100,000 code points and shaped as one run. Choose
single-script fixtures. The report omits fixture paths and contents.

Only wall time inside hb.shape is timed. Alternate off/on order after warming
both paths. Ratios divide the on percentile by its off counterpart. The output comparison
includes glyph IDs, clusters and positioning. A missing tag can give equal output.
"""

import argparse
import hashlib
import json
import math
import platform
import re
import statistics
from pathlib import Path
from time import perf_counter_ns

import uharfbuzz as hb


SIZE = 100_000
WARMUP = 4
SEEDS = {
    "ordinary": (
        "At 9:15 the first ferry left Pier 4. We packed two raincoats, a map and a pencil. "
        "The hand-painted sign above the ticket office said the last boat ran at 18:30. "
    ),
    "diagram": "Draft --> Review ----> Publish | North <--> South | A-->B---->C | ",
    "operator_misses": (
        "i-- <= j++ && x >= y; a-b - > -> <-- <!-- ---> -----> <----> "
        "=--> ==> >--> <<--> !== ---- == -=> "
    ),
}


def cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as info:
            for line in info:
                if line.startswith("model name"):
                    return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def has_feature(face, tag):
    for table in ("GSUB", "GPOS"):
        for script, _ in enumerate(face.get_table_script_tags(table)):
            languages = face.get_script_language_tags(table, script)
            for language in (0xFFFF, *range(len(languages))):  # Default, then named languages.
                if tag in face.get_language_feature_tags(table, script, language):
                    return True
    return False


def percentiles(samples):
    values = sorted(samples)
    return {"p50": statistics.median(values), "p95": values[math.ceil(0.95 * len(values)) - 1]}


def measure(font, tag, seed, rounds):
    text = (seed * math.ceil(SIZE / len(seed)))[:SIZE]
    results = {"off": [], "on": []}
    settings = {"off": {tag: False}, "on": {tag: True}}
    final = {}
    for i in range(WARMUP + rounds):
        for mode in (("off", "on") if i % 2 == 0 else ("on", "off")):
            buf = hb.Buffer()
            buf.add_str(text)
            buf.language = "und"
            buf.guess_segment_properties()
            features = settings[mode]
            start = perf_counter_ns()
            hb.shape(font, buf, features)
            elapsed = perf_counter_ns() - start
            if i >= WARMUP:
                results[mode].append(elapsed / 1_000_000)
            final[mode] = buf
    off, on = (percentiles(results[mode]) for mode in ("off", "on"))
    signatures = [buf.serialize(font, flags=hb.BufferSerializeFlags.NO_GLYPH_NAMES)
                  for buf in final.values()]
    return {
        "output_changed": signatures[0] != signatures[1],
        "off_ms": {k: round(v, 4) for k, v in off.items()},
        "on_ms": {k: round(v, 4) for k, v in on.items()},
        "on_over_off": {k: round(on[k] / off[k], 4) for k in off},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("font", type=Path)
    parser.add_argument("--feature", required=True, help="Four-character OpenType tag")
    parser.add_argument("--rounds", type=int, default=40, help="Timed runs per mode (20–200)")
    parser.add_argument("--text", action="append", type=Path, default=[], help="Additional local UTF-8 fixture")
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9 ]{4}", args.feature) or not args.feature.strip():
        parser.error("Expected a four-character OpenType feature tag")
    if not 20 <= args.rounds <= 200 or len(args.text) > 4:
        parser.error("Use 20–200 timed rounds and at most four additional fixtures")
    seeds = SEEDS.copy()
    try:
        for i, path in enumerate(args.text, 1):
            if not path.is_file() or not 0 < path.stat().st_size <= 400_000:
                parser.error(f"Fixture {i} must be a nonempty UTF-8 file up to 400 kB")
            seeds[f"fixture_{i}"] = path.read_text(encoding="utf-8")
        raw = args.font.read_bytes()
    except (OSError, UnicodeError):
        parser.error("Cannot read font or UTF-8 fixture")
    face = hb.Face(raw)
    if not face.glyph_count:
        parser.error("Expected a valid SFNT font")
    font = hb.Font(face)
    report = {
        "machine": {
            "os": platform.system(), "release": platform.release(), "arch": platform.machine(), "cpu": cpu_model(),
            "python": platform.python_version(), "uharfbuzz": hb.__version__, "harfbuzz": hb.version_string(),
        },
        "font_sha256": hashlib.sha256(raw).hexdigest(),
        "feature": args.feature,
        "feature_present": has_feature(face, args.feature),
        "clock": "perf_counter_ns",
        "codepoints_per_run": SIZE,
        "warmups_per_mode": WARMUP,
        "rounds_per_mode": args.rounds,
        "corpora": {name: measure(font, args.feature, seed, args.rounds) for name, seed in seeds.items()},
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
