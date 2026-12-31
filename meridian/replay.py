"""Exercise clean kit delivery, shaping, pinned inputs and negative controls."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
BIN = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "target/debug/glyphry"


def call(*args, error=None):
    result = subprocess.run([BIN, *args], capture_output=True)
    if error:
        assert result.returncode == 1 and error in json.loads(result.stderr)["error"], result
        return
    assert not result.returncode, result.stderr
    return json.loads(result.stdout)


def shape(file, text):
    result = call("inspect", file, text)
    assert result["sha256"] == sha256(file.read_bytes()).hexdigest()
    return [(g["id"], g["advance"]) for g in result["glyphs"]]


with TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    for mode in ["expanded", "full"]:
        kit = tmp / mode
        saved = ROOT / mode
        report = call("web", ROOT / f"{mode}.json", kit)
        assert report == json.loads((kit / "report.json").read_text())
        assert {p.name: p.read_bytes() for p in kit.iterdir()} == {
            p.name: p.read_bytes() for p in saved.iterdir()
        }
        file = kit / "font.woff2"
        with TTFont(file) as font:
            assert len(font.getBestCmap()) == report["mappings"]
            assert font["name"].getDebugName(1) == "JetBrains Mono"
            assert "JetBrains" in font["name"].getDebugName(0)
            assert "zero" in {r.FeatureTag for r in font["GSUB"].table.FeatureList.FeatureRecord}
        assert shape(file, "Алёна") == shape(file, "Але\u0308на")
        assert all(g for g, _ in shape(file, "Łukasz"))
        assert any(not g for g, _ in shape(file, "王伟"))
        print(mode, report)

    recipe = kit / "recipe.json"
    data = json.loads(recipe.read_text())
    forbidden = tmp / "invalid"
    for text, error in [("Ł", "ranges omit U+0141"), ("王", "source lacks U+738B")]:
        recipe.write_text(json.dumps(dict(data, required=text, ranges=[[32, 126]])))
        call("web", recipe, forbidden, error=error)
    (kit / "OFL.txt").unlink()
    call("web", recipe, forbidden, error="OFL.txt")
    assert not forbidden.exists()
