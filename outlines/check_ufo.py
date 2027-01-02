"""Check independent single-master rebuilds, including marks and contextual glyphs."""

import json
import subprocess
import sys
from itertools import product
from pathlib import Path

import uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont


def glyphry(*command):
    return json.loads(subprocess.check_output(["glyphry", *command]))


def build(python, source, output):
    subprocess.run(
        [
            python,
            "-m",
            "fontmake",
            "-u",
            source,
            "-o",
            "ttf",
            "--keep-overlaps",
            "--output-path",
            output,
        ],
        check=True,
    )


def positions(font, text, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    return [
        (g.codepoint, g.cluster, p.x_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def match(original, rebuilt, samples):
    fonts = [hb.Font(hb.Face(path.read_bytes())) for path in [original, rebuilt]]
    chars = list(map(chr, fonts[0].face.unicodes))
    for left, right in product(chars, repeat=2):
        text = left + right
        assert positions(fonts[0], text) == positions(fonts[1], text), text
    # HarfBuzz takes one script per buffer. Use the SDK's script runs for
    # whole labels such as HOOOY   КОООТ. fontmake splits kern by script.
    shaped = json.loads(
        subprocess.check_output(
            ["glyphry", "compare-text", original, rebuilt, "--samples", "-"],
            input=json.dumps(samples).encode(),
        )
    )
    assert shaped["checked"] == len(samples) and not shaped["changes"]
    print(
        rebuilt.parent.name,
        rebuilt.name,
        len(chars) ** 2,
        "pairs and",
        len(samples),
        "labels matched",
    )


def fork(python, project, dest, count, samples):
    report = glyphry("ufo", project, dest)
    original = dest / "Original.ttf"
    assert original.read_bytes() == (project / (report["family"] + ".ttf")).read_bytes()
    assert (dest / report["notice"]).read_bytes() == (
        project / report["notice"]
    ).read_bytes()
    before = dest / "Control.ttf"
    build(python, dest / report["editable_fork"], before)
    comparison = glyphry("compare", original, before)
    assert comparison["unchanged"] == count and not any(comparison["changes"].values())
    match(original, before, samples)
    return hb.Font(hb.Face(before.read_bytes()))


def proof(d):
    pic = Image.new("RGB", (750, 536), "#fdfaf3")
    p = ImageDraw.Draw(pic)
    for i, name in enumerate(["Control", "Larger"]):

        def face(n, style=name):
            return ImageFont.truetype(d / (style + ".ttf"), n)

        x = 26 + i * 369
        p.text((x, 19), ("Control", "UFO edit")[i], font=face(20), fill="#923e2e")
        p.text((x, 44), "½", font=face(250), fill="#30281f")
        for k, t in enumerate(
            ["3½ tsp cumin   ·   ½ cup oats", "1½ л молока   ·   ½ ч. л. соли"]
        ):
            p.text((x, 286 + 27 * k), t, font=face(17), fill="#30281f")
        p.text((x, 355), "½ ×  1½ ×  3½", font=face(34), fill="#30281f")
        row = Image.new("RGB", (77, 21), "#fdfaf3")
        ImageDraw.Draw(row).text((1, 1), "½ × 1½", font=face(17), fill="#30281f")
        pic.paste(row.resize((308, 84), Image.Resampling.NEAREST), (x, 417))
    pic.save(d / "Half.png")


def main(python, root, sorrel, drowse, crema):
    root.mkdir()
    samples = json.loads(
        Path(__file__).with_name("sorrel").joinpath("protected.json").read_bytes()
    )
    assert len(samples) == 157
    samples.extend(["1½ tsp", "½ ч. л.", "3½ л", "2 г", "12 минут"])
    work = root / "Sorrel"
    fork(python, sorrel / "Reader", work, 258, samples)
    words = json.loads((drowse / "samples.json").read_bytes())
    repeat = fork(python, drowse / "copy", root / "Drowse", 82, words)
    for letter in "OОTТMМHН":
        text = letter * 5
        base = positions(repeat, text, {"calt": False})
        assert [
            a[0] != b[0] for a, b in zip(base, positions(repeat, text), strict=True)
        ] == [False, True, False, True, False]

    stacks = ["x̂́", "q̂́", "x̣", "ки́т", "ко́т"]
    marks = fork(python, crema / "attached", root / "Crema", 284, stacks)
    assert sum(p[2] for p in positions(marks, "ко́т")) == 1532
    for tag in ("mark", "mkmk"):
        assert positions(marks, stacks[0]) != positions(marks, stacks[0], {tag: False})

    subprocess.run(
        [python, "-B", Path(__file__).with_name("sorrel") / "fraction.py", work],
        check=True,
    )
    edited = work / "Larger.ttf"
    build(python, work / "Larger.ufo", edited)
    original = work / "Original.ttf"
    changes = glyphry("compare", original, edited)["changes"]
    assert changes == {"redrawn": ["½"], "metrics": [], "added": [], "removed": []}, (
        changes
    )
    match(original, edited, samples)
    proof(work)


if __name__ == "__main__":
    main(sys.argv[1], *(Path(s).resolve() for s in sys.argv[2:]))
