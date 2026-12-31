"""Build the Sunwheel game font from one shared sheet, a hand edit and a new motif."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ART = ROOT / "original"
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True)
PROJECT = OUT / "project"
SAMPLES = ART / "labels.json"
FONT = PROJECT / "Sunwheel.ttf"
# Initial agent trial used its own page splitter and protected 7 by hand.
TRIAL = {
    "01-base": "dd2f23436870d125d990dcca82e5ba4e06255621d07db804fd48825d61c4ad22",
    "02-fitted": "108e27ea0d37c91b6a15471d537da17602e78b2b71a317247470e0c481017ada",
    "03-shine": "248ae7d39ed2a91ee5eff96497adde66be397329fb25be9b7298fb88a4d782c4",
}


def glyphry(*args, save=None):
    data = subprocess.check_output(["glyphry", *args])
    if save:
        (OUT / save).write_bytes(data)
    return json.loads(data)


def accept(phase, *args):
    print("Reviewing", phase, flush=True)
    number = phase[:2]
    patch = OUT / f"{number}.patch"
    glyphry("propose", PROJECT, *args, save=patch)
    glyphry("preview", PROJECT, patch, "--fonts", OUT / phase)
    if number != "01":
        glyphry(
            "clearance",
            PROJECT,
            patch,
            "--samples",
            SAMPLES,
            "--proof",
            OUT / f"clearance-{number}.svg",
            save=f"clearance-{number}.json",
        )
    if number != "02":
        report = glyphry(
            "sheet",
            PROJECT,
            patch,
            "--samples",
            SAMPLES,
            "--proof",
            OUT / f"{phase}.html",
            save=f"{phase}.json",
        )
        assert report["sha256"] == TRIAL[phase]
    result = glyphry("apply", PROJECT, patch)
    assert result["sha256"] == TRIAL[phase] == sha256(FONT.read_bytes()).hexdigest()
    assert FONT.read_bytes() == (OUT / phase / FONT.name).read_bytes()
    assert (OUT / phase / "RIGHTS.txt").read_bytes() == (PROJECT / "RIGHTS.txt").read_bytes()


def replay():
    glyphry("init", PROJECT, "Sunwheel", "--outline", "--empty")
    accept(
        "01-base", "--sheet", ART / "Sunwheel.svg", "--cutout", "white", "--tabular", "0123456789"
    )
    base = OUT / "round.svg"
    glyphry("redraw", PROJECT, "--sheet", base)
    assert base.read_bytes() == (ART / "Sunwheel.svg").read_bytes()
    glyphry("prepare", PROJECT, OUT / "seven-new", ART / "seven.svg", "--unite")
    accept("02-fitted", "7", OUT / "seven-new/seven.svg", "--kern", ART / "kern.json")
    accept("03-shine", "--sheet", ART / "Sunwheel-shine.svg", "--from", base)
    assert glyphry("build", PROJECT)["sha256"] == TRIAL["03-shine"]
    assert (PROJECT / "art/sheet.svg").read_bytes() == (ART / "Sunwheel-shine.svg").read_bytes()
    previous = OUT / "02-fitted/Sunwheel.ttf"
    glyphry("compare", previous, FONT, save="compare.json")
    glyphry("compare-text", previous, FONT, "--samples", SAMPLES, save="compare-text.json")
    for script in ("verify.py", "proof.py"):
        subprocess.run([sys.executable, "-B", ROOT / script, OUT], check=True)


if __name__ == "__main__":
    replay()
