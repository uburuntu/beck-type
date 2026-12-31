"""Rebuild Knotbit and locate every spacing change using the shipped font."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
EXPECTED = "eec2a703e3122c2af75158a0353e1495223bdebac1742f7a8278fdf274d807c3"


def check(condition, why):
    if not condition:
        raise SystemExit(why)


def compare(binary, before, after, samples, match):
    result = subprocess.run(
        [binary, "compare-text", before, after, "--samples", "-"],
        input=json.dumps(samples).encode(),
        stdout=subprocess.PIPE,
    )
    check(result.returncode == (0 if match else 1), "unexpected comparison status")
    report = json.loads(result.stdout)
    check(report["matches"] == match and report["checked"] == len(samples), "incomplete comparison")
    return report


def posters(binary, final, work):
    # These are the artist's original SVGs, rendered before moving to paths.
    expected = {
        "knotbit": "95c8b1d47120c2f4204fd45651642e7630a8ed3bdd7c16dd6c3c5bdfa03179bd",
        "mixed": "a6782b36f673ce04e0b1ea94daa7e0a16a47effb70f12be73b388f8e8f2996e7",
        "repertoire": "96a32108ae8fb51962f19dbf3960572ff9a1114596eb5485f53800801cba63bb",
    }
    out = work / "plates"
    subprocess.run(["node", HERE / "specimen.cjs", final, out, binary.resolve()], check=True)
    for name, digest in expected.items():
        check(sha256((out / f"{name}.svg").read_bytes()).hexdigest() == digest, f"{name} differs")


def replay(binary, work):
    recipe = HERE / "fonts" / "recipe.cjs"
    original = work / "original"
    subprocess.run(["node", recipe, original], check=True)
    project = work / "draft"
    shutil.copytree(HERE / "fonts", project)
    manifest = json.loads((project / "outline.json").read_bytes())
    for name in [
        "outline.json",
        "project.json",
        "RIGHTS.txt",
        *[f"art/{f}" for f in manifest["drawings"].values()],
    ]:
        check(
            (original / name).read_bytes() == (project / name).read_bytes(),
            f"Recipe differs at {name}",
        )
    pairs = manifest.pop("kern")
    (original / "outline.json").write_text(json.dumps(manifest))

    def build(folder):
        data = json.loads(subprocess.check_output([binary, "build", folder]))
        return folder / data["file"]

    plain = build(original)
    final = build(project)
    data = final.read_bytes()
    check(sha256(data).hexdigest() == EXPECTED, "unexpected Knotbit export")
    posters(binary, final, work)
    direct = json.loads(subprocess.check_output([binary, "compare", plain, final]))
    check(
        direct["unchanged"] == 117 and not any(direct["changes"].values()), "kerning changed glyphs"
    )
    with TTFont(final) as font:
        widths = {chr(c): font["hmtx"][name][0] for c, name in font.getBestCmap().items()}
        check({widths[str(n)] for n in range(10)} == {614}, "unstable figures")
        check(
            font["head"].yMax <= font["hhea"].ascent and font["head"].yMin >= font["hhea"].descent,
            "line too short",
        )
    samples = ["".join(c) for c in product(widths, repeat=2)]
    report = compare(binary, plain, final, samples, False)
    check(len(samples) == 13689 and len(pairs) == 275, "unexpected repertoire")
    changes = {item["index"]: item["differences"] for item in report["changes"]}
    check({samples[i] for i in changes} == pairs.keys(), "unexpected set of changed pairs")
    face = hb.Font(hb.Face(data))
    for i, (text, values) in enumerate(zip(samples, report["advances"], strict=True)):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(face, buf)
        nominal = sum(widths[c] for c in text)
        measured = sum(pos.x_advance for pos in buf.glyph_positions)
        check(
            values == [nominal, measured] and measured == nominal + pairs.get(text, 0),
            f"pair {i} moved unexpectedly",
        )
        if i in changes:
            check(
                changes[i]
                == {
                    "kind": "aligned",
                    "changes": [
                        {
                            "visual_index": 0,
                            "bytes": [0, len(text[0].encode())],
                            "advance": [widths[text[0]], widths[text[0]] + pairs[text]],
                            "x_offset": [0, 0],
                            "y_offset": [0, 0],
                        }
                    ],
                },
                f"wrong placement details at pair {i}",
            )
    labels = ["TA", "СТАРТ", "LEVEL 01", "УРОВЕНЬ 01", "0123456789"]
    headings = compare(binary, plain, final, labels, False)
    print("All 13,689 pairs agree with HarfBuzz. 275 fitted pairs and 117 unchanged direct glyphs.")
    print(dict(zip(labels, headings["advances"], strict=True)))
    compare(binary, final, final, labels, True)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--font", type=Path, help="write the verified font to an unused filename")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        data = replay(args.binary, Path(tmp))
    if args.font:
        with args.font.open("xb") as out:
            out.write(data)
