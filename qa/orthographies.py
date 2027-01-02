# /// script
# requires-python = ">=3.11"
# dependencies = ["shaperglot==1.2.2", "hyperglot==0.8.2", "fonttools==4.69.1"]
# ///
"""Compare independent orthography profiles with actual shaping. Keep proofs private."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from contextlib import chdir
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from hyperglot.language import Language
from shaperglot import Checker, Languages

# Explicit crosswalk for these trials. Use Shaperglot's script-qualified key
# and the matching Hyperglot ISO 639-3 code. Never guess a script or locale.
PROFILES = {"vi_Latn": "vie", "ru_Cyrl": "rus", "el_Grek": "ell", "en_Latn": "eng"}


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def inspect(font, key, words, dest):
    path = dest / f"{key}.json"
    save(path, words)
    report = json.loads(
        subprocess.check_output(
            [
                "glyphry",
                "inspect",
                font,
                "--samples",
                path,
                "--language",
                key.split("_")[0],
                "--proof",
                dest / f"{key}.html",
            ]
        )
    )
    return report


def check(font, tables, dest, key, checker, database):
    language = database[key]
    # Hyperglot caches parsed languages in the current directory. Use a
    # private empty directory, independent of the caller's project.
    with TemporaryDirectory() as tmp, chdir(tmp):
        source = Language(PROFILES[key])
        ortho = source.get_orthography()
    if ortho["script_iso"] != key.split("_")[1] or ortho["status"] != "primary":
        raise ValueError("verify the orthography mapping before running this comparison")
    sets = {
        "shaperglot_base": language.bases,
        "hyperglot_base": ortho.base,
        "shaperglot_auxiliary": language.auxiliaries,
        "hyperglot_auxiliary": ortho.auxiliary,
    }
    words = list(dict.fromkeys(text for group in sets.values() for text in group))
    report = inspect(font, key, words, dest)
    save(dest / f"{key}-report.json", report)

    def group(items):
        strings = set(items)

        def flagged(field):
            return [words[i - 1] for i in report[field] if words[i - 1] in strings]

        return {
            "total": len(strings),
            **{
                field: flagged(field)
                for field in (
                    "incomplete",
                    "review_marks",
                    "outside_line",
                    "unchecked_marks",
                    "different_layout",
                )
            },
        }

    result = checker.check(language)

    def missing(marks):
        return sorted(
            {f"U+{ord(c):04X}" for m in marks for c in m.removeprefix("◌") if ord(c) not in tables}
        )

    by_set = {name: group(items) for name, items in sets.items()}
    summary = {
        "font_sha256": report["sha256"],
        "shaperglot": {
            "support": result.support_level,
            "checks": [
                {
                    "result": r.status_code,
                    "check": r.message.splitlines()[0].rstrip(":"),
                    "problems": dict(Counter(p.code for p in r.problems)),
                }
                for r in result
            ],
            "unmapped_marks": missing(language.marks),
        },
        "hyperglot": {
            "code": PROFILES[key],
            "validity": source["validity"],
            "unmapped_base_marks": missing(ortho.base_marks),
        },
        "glyphry": by_set,
    }
    print(
        key,
        summary["shaperglot"]["support"],
        "· complete labels per set",
        *(
            f"{k} {v['total'] - len(v['incomplete'])}/{v['total']}"
            for k, v in by_set.items()
            if v["total"]
        ),
    )
    return summary


def run(font, dest, profiles):
    original = hashlib.sha256(font.read_bytes()).hexdigest()
    dest.mkdir()
    with TTFont(font) as tt:
        cmap = tt.getBestCmap()
    checker = Checker(str(font))
    languages = Languages()
    summary = {
        "versions": {p: version(p) for p in ("hyperglot", "shaperglot", "fonttools")},
        "languages": {k: check(font, cmap, dest, k, checker, languages) for k in profiles},
    }
    if hashlib.sha256(font.read_bytes()).hexdigest() != original or any(
        result["font_sha256"] != original for result in summary["languages"].values()
    ):
        raise ValueError("the supplied font changed during inspection")
    save(dest / "summary.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("new_directory", type=Path)
    parser.add_argument("languages", choices=sorted(PROFILES), nargs="+")
    args = parser.parse_args()
    run(args.font, args.new_directory, list(dict.fromkeys(args.languages)))
