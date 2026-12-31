"""Exercise opt-in web layouts against the existing full Meridian WOFF2."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import decompress
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parent
BIN = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "target/debug/glyphry"


def tags(font):
    return {
        record.FeatureTag
        for table in ("GSUB", "GPOS") if table in font
        for record in font[table].table.FeatureList.FeatureRecord
    }


def decoded(path):
    sfnt = BytesIO()
    decompress(path, sfnt)
    return hb.Font(hb.Face(sfnt.getvalue()))


def shape(font, text, lang="en", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = lang
    hb.shape(font, buf, features)
    run = []
    for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
        assert glyph.codepoint, (text, lang)
        # The subsetter renumbers glyph IDs. Compare drawings and placement.
        pen = RecordingPen()
        font.draw_glyph_with_pen(glyph.codepoint, pen)
        run.append((glyph.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset, pen.value))
    return run


def check_shaping(layout, candidate, baseline):
    for weight in (400, 500, 600):
        for font in (baseline, candidate):
            font.set_variations({"wght": weight})
        for text, lang, feature in [
            ("Анна\u0301", "ru", "mark"),
            ("X\u0301\u0304", "en", "mkmk"),
            ("X\u0302\u0301", "en", "ccmp"),
            ("l·l", "ca", "locl"),
        ]:
            expected = shape(baseline, text, lang)
            assert expected != shape(baseline, text, lang, **{feature: False})
            assert shape(candidate, text, lang) == expected, (layout, weight, feature)
        normal = shape(candidate, "O0")
        slashed = shape(candidate, "O0", zero=True)
        assert normal == shape(baseline, "O0")
        assert slashed == shape(baseline, "O0", zero=True)
        assert normal[0] == slashed[0] and normal[1][-1] != slashed[1][-1]
        assert [g[1] for g in normal + slashed] == [600] * 4
        for text in ("a != b -> c", "meridian deploy --display-name Anna"):
            joined = shape(baseline, text)
            separate = shape(baseline, text, calt=False)
            assert joined != separate
            actual = shape(candidate, text)
            assert actual == (separate if layout == "text" else joined), (layout, weight, text)
            assert sum(g[1] for g in actual) == 600 * len(text)


def export(tmp, dest, recipe, error=None):
    path = tmp / "recipe.json"
    path.write_text(json.dumps(recipe))
    result = subprocess.run([BIN, "web", path, dest], capture_output=True)
    if error:
        assert result.returncode == 1 and error in json.loads(result.stderr)["error"], result
        assert not result.stdout and not dest.exists()
        return
    assert not result.returncode, result.stderr
    report = json.loads(result.stdout)
    assert report == json.loads((dest / "report.json").read_text())
    assert (dest / "recipe.json").read_bytes() == path.read_bytes()
    return report


with TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    for name in ("base.ttf", "OFL.txt"):
        shutil.copyfile(ROOT / name, tmp / name)
    recipe = json.loads((ROOT / "full.json").read_text())
    for bad in (None, [], {"code": None}, "ALL", "unknown"):
        export(tmp, tmp / "invalid", dict(recipe, layout=bad), "layout" if isinstance(bad, str) else "recipe")
    baseline = ROOT / "full/font.woff2"
    source = TTFont(tmp / "base.ttf")
    for layout in ("all", "code", "text"):
        kit = tmp / layout
        report = export(tmp, kit, dict(recipe, layout=layout))
        path = kit / "font.woff2"
        with TTFont(path) as font:
            retained = tags(font)
            assert font.getBestCmap().keys() == source.getBestCmap().keys()
            for key in (0, 1, 6, 9, 13, 14):
                assert font["name"].getDebugName(key) == source["name"].getDebugName(key)
        assert report["layout"] == layout and report["features"] == sorted(retained)
        assert report["omitted_features"] == sorted(tags(source) - retained)
        assert report["sha256"] == sha256(path.read_bytes()).hexdigest()
        assert report["bytes"] == path.stat().st_size
        if layout == "all":
            assert baseline.read_bytes() == path.read_bytes()
        else:
            expected = {"ccmp", "locl", "mark", "mkmk", "frac", "zero"}
            assert retained == (expected | {"calt"} if layout == "code" else expected)
            assert report["bytes"] < baseline.stat().st_size
        check_shaping(layout, decoded(path), decoded(baseline))
        print(layout, report["mappings"], report["bytes"], report["features"], flush=True)

    # A required contextual substitution cannot safely be dropped by the text profile.
    gsub = source["GSUB"].table
    gsub.ScriptList.ScriptRecord[0].Script.DefaultLangSys.ReqFeatureIndex = next(
        i for i, feature in enumerate(gsub.FeatureList.FeatureRecord) if feature.FeatureTag == "calt"
    )
    source.save(tmp / "required.ttf")
    source.close()
    (tmp / "required.ttf").replace(tmp / "base.ttf")
    digest = sha256((tmp / "base.ttf").read_bytes()).hexdigest()
    export(tmp, tmp / "invalid", dict(recipe, source_sha256=digest, layout="text"), "requires calt")
