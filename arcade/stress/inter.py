"""Make a second correction to a two-axis source at its default instance."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata as ud

from fontTools.ttLib import TTFont
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = "Оле́г Мари́я Пётр И́ра"


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def shape(font, text, lang="ru", **features):
    buf = hb.Buffer()
    buf.add_utf8(text.encode())
    buf.guess_segment_properties()
    buf.language = lang
    hb.shape(font, buf, features)
    return [
        (g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def sweep(chars, old, new):
    marks = [c for c in chars if ud.category(c).startswith("M")]
    for script, lang in [("CYRILLIC", "ru"), ("LATIN", "en"), ("GREEK", "el")]:
        letters = [c for c in chars if ud.category(c).startswith("L") and script in ud.name(c, "")]
        changed = set()
        for a, b in product(letters, marks):
            if shape(old, a + b, lang) != shape(new, a + b, lang):
                changed.add(a + b)
        assert changed == ({"е́", "и́", "И́"} if lang == "ru" else set()), changed
        kerned = 0
        for a, b in product(letters, repeat=2):
            before = shape(old, a + b, lang)
            assert before == shape(new, a + b, lang), (a, b)
            kerned += before != shape(old, a + b, lang, kern=False)
        print(
            f"{script} {len(changed)} of {len(letters) * len(marks):,} mark pairs changed. "
            f"All {len(letters) ** 2:,} letter pairs intact, {kerned:,} kerned.",
            flush=True,
        )


def replay(binary, project, full):
    def run(*args):
        return json.loads(subprocess.check_output([binary, *args]))

    source = project / "base.ttf"
    notice = project / "OFL.txt"
    shutil.copyfile(ROOT / "vendor/inter/roman.ttf", source)
    shutil.copyfile(ROOT / "vendor/inter/OFL.txt", notice)
    save(
        project / "project.json",
        dict(kind="repair", family="Train Almanac", required=SAMPLE, notice_sha256=digest(notice)),
    )
    save(project / "additions.json", dict(source_sha256=digest(source), additions=[]))
    plan = run("anchors", project, SAMPLE)
    assert {a["base"] for a in plan["anchors"]} == set("еИи")
    patch = save(project / "draft.patch", plan)
    first = run("apply", project, patch)
    face = project / "TrainAlmanac.ttf"
    assert first["sha256"] == digest(face)
    shutil.copyfile(face, project / "draft.ttf")
    # Cyrillic е uses the same outline as e. Borrow the exact translation
    # chosen for acutecomb in the source's precomposed Latin é.
    with TTFont(source) as f:
        assert {a.axisTag: a.defaultValue for a in f["fvar"].axes} == {"opsz": 14, "wght": 400}
        cmap = f.getBestCmap()
        chars = [chr(cp) for cp in cmap]
        acute = cmap[0x301]
        (accent,) = [p for p in f["glyf"][cmap[ord("é")]].components if p.glyphName == acute]
        assert (accent.x, accent.y) == (356, 0)
    correction = run("anchors", project, "е́")
    (row,) = correction["anchors"]
    row["at"] = [row["origin"][0] + accent.x, row["origin"][1] + accent.y]
    assert row["at"] == [603, 1118]
    result = run("apply", project, save(project / "refine.patch", correction))
    assert result["sha256"] != first["sha256"] and digest(face) == result["sha256"]
    with TTFont(face) as f:
        assert "fvar" not in f and f.getBestCmap().keys() == cmap.keys()
    diff = run("compare", source, face, save(project / "expected.json", {}))
    assert diff["matches"] and diff["unchanged"] == 2849
    old, draft, new = [
        hb.Font(hb.Face(path.read_bytes())) for path in [source, project / "draft.ttf", face]
    ]
    old.set_variations({"opsz": 14, "wght": 400})
    for text in ["е́", "и́", "И́"]:
        before, proposed, final = [shape(f, text) for f in (old, draft, new)]
        assert (proposed != final) == (text == "е́")
        assert before == shape(new, text, mark=False)
        assert before[0] == final[0] and before[1][:4] == final[1][:4]
        assert before != proposed and before != final
    for text in ["Ёж", "Але\u0308на", "Пётр", "AV", "office", "Πέτρος", "Áé", "а́", "1:10"]:
        assert shape(old, text) == shape(new, text)
    print("Inter default → static Regular. 2,849 drawings and metrics intact.", flush=True)
    if full:
        sweep(chars, old, new)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=ROOT / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path)
    parser.add_argument(
        "--full",
        action="store_true",
        help="also shape all mapped letter and mark combinations in three scripts",
    )
    options = parser.parse_args()
    if options.keep:
        options.keep.mkdir()
        replay(options.binary, options.keep, options.full)
    else:
        with TemporaryDirectory() as tmp:
            replay(options.binary, Path(tmp), options.full)
