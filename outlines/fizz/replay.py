"""Repeat the sign painter's two sequential edits as a single review."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LABELS = ["LEMONADE", "ЛИМОНАД", "$2.50", "$3.00"]
# The original trial used separate propose / preview / apply cycles.
FIRST = "25f25675261a43245666a1d0075afcc87f7f85d8f47b38e53710b7ffd03060cc"
FINAL = "171dd223f5d6aa52a01cdb6e015353c100121c116273c401d0d803142ffbc0ad"


def replay(cli, work):
    def call(*args):
        return json.loads(subprocess.check_output([cli, *args], cwd=work))

    project = work / "fonts"
    shutil.copytree(HERE / "fonts", project)
    font = project / "PaperFizz.ttf"
    if call("build", project)["sha256"] != FIRST:
        raise SystemExit("First font differs from the creator's draft")
    before = work / "first.ttf"
    shutil.copyfile(font, before)
    patch = work / "cart.patch"
    group = call("propose", project, "AА", HERE / "open.svg", "Д", HERE / "feet.svg")
    patch.write_text(json.dumps(group))
    proof = call("preview", project, patch, " ".join(LABELS), "review.svg")
    if proof.pop("sample")["shaped_missing"] or before.read_bytes() != font.read_bytes():
        raise SystemExit("Missing character or unexpected write in preview")
    if call("apply", project, patch) != proof or proof["sha256"] != FINAL:
        raise SystemExit("Joined proposal differs from approved individual edits")
    expect = work / "expected.json"
    expect.write_text(json.dumps({"redrawn": list("AАД")}))
    diff = call("compare", before, font, expect)
    if diff["unchanged"] != 18 or diff["after_sha256"] != FINAL:
        raise SystemExit("Unexpected drawing change")
    subprocess.run(["node", HERE / "booth.cjs", font, cli], cwd=work, check=True)
    print("A, А and Д revised together. 18 protected. TTF matches the two-step trial.")
    svg = (work / "stand.svg").read_bytes()
    if sha256(svg).hexdigest() != "21a243f7da171cb81ff2803bc081a9d4f46ac8248331eea382e41fb9aca150ac":
        raise SystemExit("Positioned paths differ from the original illustration")
    return svg


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--cart", type=Path, help="keep a copy of the illustrated SVG")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        scene = replay(args.binary.resolve(), Path(tmp))
    if args.cart:
        with args.cart.open("xb") as output:
            output.write(scene)
