"""Exercise source attachment and fallback protection on temporary Port Picnic copies."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
import uharfbuzz as hb


PAIR = "и\u0301"
LANGS = "languagesystem cyrl dflt; languagesystem cyrl SRB;\n"
SERBIAN = """
markClass acutecomb <anchor 165 450> @top;
feature mark {
    script cyrl;
    language dflt;
    pos base uni0430 <anchor 297 483> mark @top;
    language SRB exclude_dflt;
    pos base uni0438 <anchor 245 495> mark @top;
} mark;
"""
ALIAS = """
feature kern { pos uni0438 uni0430 -78; } kern;
feature locl { script cyrl; language SRB; sub uni0430 by uni0438; } locl;
"""
CONTEXT = """
markClass acutecomb <anchor 165 450> @top;
lookup Seat {
    pos base uni0438 <anchor 245 495> mark @top;
} Seat;
feature mark { pos uni0430 uni0438 acutecomb' lookup Seat; } mark;
"""
TRANSLATION = """
feature kern { pos uni0438 uni0430 -78; } kern;
feature locl { script cyrl; language SRB; sub uni0430' uni0430 by uni0438; } locl;
"""
STACK = """
markClass gravecomb <anchor 165 450> @grave;
markClass acutecomb <anchor 165 550> @acute;
feature mark {
    pos base uni0430 <anchor 278 611> mark @acute;
    pos base uni0438 <anchor 293 450> mark @grave;
} mark;
feature mkmk { pos mark gravecomb <anchor 165 769> mark @acute; } mkmk;
feature kern { pos uni0438' -51 uni0430; } kern;
"""


def shape(path, text, language="ru"):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = language
    hb.shape(hb.Font(hb.Face(path.read_bytes())), buf)
    return [
        (g.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def check(binary, port, folder):
    base, recipe = folder / "base.ttf", folder / "additions.json"
    patch, output = folder / "change.json", folder / "CheckPort.ttf"
    project = json.loads((port / "project.json").read_bytes())
    project["family"] = "Check Port"
    (folder / "project.json").write_text(json.dumps(project))
    shutil.copyfile(port / "OFL.txt", folder / "OFL.txt")

    def setup(features=None):
        with TTFont(port / "PortPicnic.ttf", recalcTimestamp=False) as font:
            if features == "":
                del font["GPOS"]
            elif features:
                addOpenTypeFeaturesFromString(font, LANGS + features)
            font.save(base)
        source = {"source_sha256": sha256(base.read_bytes()).hexdigest(), "additions": []}
        recipe.write_text(json.dumps(source))

    def run(command, *args, reject=None):
        result = subprocess.run([binary, command, folder, *args], capture_output=True)
        if reject:
            assert result.returncode == 1 and reject in json.loads(result.stderr)["error"], result
        else:
            assert result.returncode == 0, result
            return json.loads(result.stdout)

    def protected(pair, reason):
        original = recipe.read_bytes()
        run("anchors", pair, reject=reason)
        row = {"base": pair[0], "mark": pair[1], "at": [293, 631], "origin": [165, 450]}
        change = {"before_sha256": sha256(original).hexdigest(), "anchors": [row]}
        patch.write_text(json.dumps(change))
        run("apply", patch, reject=reason)
        assert recipe.read_bytes() == original and not output.exists()
        recipe.write_text(json.dumps(dict(json.loads(original), anchors=[row])))
        run("build", reject=reason)
        assert not output.exists()

    setup("")
    assert shape(base, "а\u0301")[1][2] < 0  # The shaper currently centers unrelated marks.
    protected(PAIR, "GPOS")
    setup()
    # The left stem of b clears the acute despite overlapping bounding boxes.
    protected("b\u0301", "protected source attachment")
    setup(SERBIAN)
    assert shape(base, PAIR, "sr") != shape(base, PAIR)
    protected(PAIR, "protected source attachment")
    setup(ALIAS)
    assert shape(base, "а\u0301", "sr") == shape(base, PAIR)
    protected(PAIR, "protected localized alternate")

    setup(CONTEXT)
    assert shape(base, "а" + PAIR)[-1][2] != shape(base, PAIR)[-1][2]
    protected(PAIR, "protected source attachment")
    setup(TRANSLATION)
    assert shape(base, "аа", "sr") == shape(base, "иа")
    protected(PAIR, "protected localized alternate")

    setup(STACK)
    proposal = run("anchors", PAIR)
    patch.write_text(json.dumps(proposal))
    sample = run("preview", patch, PAIR, folder / "check.svg")["sample"]
    # The existing mark origin lies inside its ink. A new pair needs a fresh gap.
    lower, upper = sample["glyphs"]
    assert 0 < upper["ink"][1] - lower["ink"][3] < sample["upem"] // 4
    run("apply", patch)
    assert shape(output, PAIR) != shape(base, PAIR)
    stack = "и\u0300\u0301"
    assert shape(base, stack)[2][3] > shape(base, stack)[1][3]
    assert shape(base, "иа")[0][1] < shape(base, "и")[0][1]
    for control in (stack, "иа", "а\u0301"):
        assert shape(output, control) == shape(base, control), control

    # Keep original line endings, escaped marks and spacing around an unselected row.
    data = json.loads(recipe.read_bytes())
    data["anchors"].append(dict(data["anchors"][0], base="е"))
    original = json.dumps(data, indent=3).replace("\n", "\r\n").encode()
    recipe.write_bytes(original)
    edit = run("anchors", PAIR)
    patch.write_text(json.dumps(edit))
    run("apply", patch)
    assert recipe.read_bytes() == original
    edit["anchors"][0]["at"][0] += 10
    patch.write_text(json.dumps(edit))
    run("apply", patch)
    assert recipe.read_bytes().endswith(original[original.index(b"},\r\n") :])
    assert shape(output, stack) == shape(base, stack)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        check(args.binary.resolve(), args.root / "arcade/port", Path(directory))
    print("Protected fallback, authored anchors, localized forms, stacks and formatting")


if __name__ == "__main__":
    main()
