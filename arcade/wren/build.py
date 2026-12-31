"""Cut the ticket star twice and pack Wren Express as a single offline game."""

import argparse
import base64
from html import escape
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PORT = HERE.parent / "port"


def make_font(binary, root):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    project = root / "Wren"
    face = project / "WrenExpress.ttf"
    source = PORT / "PortPicnic.ttf"
    run("init", project, "Wren Express", "--from", source, PORT / "OFL.txt")
    run("build", project)
    expected = root / "expected.json"
    expected.write_text('{"redrawn":["0"]}')
    previous = source
    for step in (1, 2):
        drawing = HERE / f"signal-{step}.svg"
        patch = root / f"step-{step}.json"
        patch.write_text(json.dumps(run("propose", project, "0", drawing)))
        preview = root / f"preview-{step}"
        run("preview", project, patch, "--fonts", preview)
        trial = preview / face.name
        for old in {previous, source}:
            changes = run("compare", old, trial, expected)
            if changes["unchanged"] != 575 or "line_metrics" in changes:
                raise ValueError("Unexpected change to a protected character or line spacing")
        run("apply", project, patch)
        if face.read_bytes() != trial.read_bytes():
            raise ValueError("Build differs from the accepted drawing")
        saved = root / f"saved-{step}.svg"
        run("redraw", project, "0", saved)
        if drawing.read_bytes() != saved.read_bytes():
            raise ValueError("The original SVG did not survive the round trip")
        previous = trial
    return face.read_bytes(), (project / "OFL.txt").read_bytes()


def build(binary):
    with TemporaryDirectory() as tmp:
        font, notice = make_font(binary, Path(tmp))
    page = (HERE / "page.html.in").read_text(encoding="utf-8")
    for marker, source in (
        ("@STYLE@", "game.css"),
        ("@SCRIPT@", "game.js"),
        ("{{TRAIN}}", "train.svg"),
    ):
        page = page.replace(marker, (HERE / source).read_text(encoding="utf-8"))
    page = page.replace("{{FONT}}", base64.b64encode(font).decode("ascii"))
    return page.replace("{{OFL}}", escape(notice.decode("utf-8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="New offline page")
    parser.add_argument("--binary", default="glyphry")
    args = parser.parse_args()
    result = build(args.binary)
    with args.html.open("xb") as output:
        output.write(result.encode("utf-8"))
