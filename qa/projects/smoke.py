"""Check an installed wheel from outside the Beck repository."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from ufoLib2 import Font


def draw(font, char, name):
    glyph = font.newGlyph(name)
    glyph.unicodes = [ord(char)]
    glyph.width = 600
    pen = glyph.getPen()
    pen.moveTo((60, 0))
    pen.lineTo((60, 700))
    pen.lineTo((540, 700))
    pen.closePath()


def run():
    cli = Path(sys.executable).with_name("beck")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        project = root / "Example"
        project.mkdir()

        def beck(*args, status=0):
            result = subprocess.run([cli, *args], cwd=root, capture_output=True, text=True)
            if result.returncode != status:
                raise RuntimeError(result.stdout + result.stderr)
            return json.loads(result.stdout)

        font = Font()
        font.info.familyName = "Smoke"
        font.info.styleName = "Regular"
        font.info.unitsPerEm = 1000
        draw(font, "A", "A")
        source = project / "Current.ufo"
        reference = project / "Reference.ufo"
        recovered = project / "Recovered.ufo"
        font.save(source)
        draw(font, "Ґ", "Ghe")
        font.save(reference)
        (project / "LICENSE").write_text("Test fixture. No distribution.\n")
        (root / "fontmake.py").write_text("raise RuntimeError('Caller modules are out of scope')")
        report = beck("restore", source, "--reference", reference, "--chars", "Ґ", "--out", recovered)
        assert report["changed"] == ["Ghe"]
        manifest = project / "beck.json"
        beck("init", recovered, "--project", manifest, "--license", project / "LICENSE",
             "--family", "Smoke", "--web", "woff2", "--pin")
        first = beck("build", manifest, "--out", "one")
        second = beck("build", manifest, "--out", "two")
        assert first["archive_sha256"] == second["archive_sha256"]
        assert len(beck("check", manifest, "--artifacts", "two", "--baseline", "one")["fonts"]) == 2
        ttf, web = "one/Recovered.ttf", "two/Recovered.woff2"
        beck("compare", ttf, web)
        beck("proof", ttf, web, "--language", "uk", "--out", "proof.html")
        assert (root / "proof.html").read_text().startswith("<!doctype html>")
        shutil.copyfile(root / ttf, root / web)
        report = beck("check", manifest, "--artifacts", "two", status=1)
        assert report["fonts"][1]["issues"][0]["code"] == "FORMAT_MISMATCH"
        print("Replayed UFO recovery and release", first["archive_sha256"])


if __name__ == "__main__":
    run()
