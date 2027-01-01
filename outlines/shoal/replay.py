"""Rebuild Shoal, compare four spacing decisions, then edit from the kit alone."""

import json
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DIGITS = "0123456789"
MODES = ("initial", "manual", "optical", "distance")


def run(*args, samples=None):
    cmd = ["glyphry", *args]
    if samples is not None:
        cmd.extend(["--samples", "-"])
    proc = subprocess.run(
        cmd,
        input=json.dumps(samples).encode() if samples is not None else None,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, (cmd, proc.stderr, proc.stdout[:500])
    return json.loads(proc.stdout)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def replace_path(svg, selector, filename):
    pattern = re.compile(f'({selector}.*? d=")[^"]+"')
    commands = (HERE / filename).read_text().strip()
    updated, count = pattern.subn(lambda m: m[1] + commands + '"', svg)
    assert count == 1
    return updated


def blank(path):
    run(
        "init",
        path,
        "Shoal",
        "--outline",
        "--empty",
        "--page",
        "-248",
        "948",
        "--ascent",
        "948",
        "--space",
        "206",
    )
    return path


def ink(face, character, size):
    face.set_pixel_sizes(0, size)
    face.load_char(character, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
    slot = face.glyph
    bitmap = slot.bitmap
    pixels = bitmap.buffer
    return {
        (slot.bitmap_left + x, y - slot.bitmap_top): pixels[y * bitmap.pitch + x]
        for y in range(bitmap.rows)
        for x in range(bitmap.width)
        if pixels[y * bitmap.pitch + x]
    }


def similarity(path, size):
    # Coverage intersection / union at the best horizontal alignment.
    face = freetype.Face(str(path))
    a, b = [ink(face, c, size) for c in "3З"]
    total = sum(a.values()) + sum(b.values())
    overlap = max(sum(min(v, b.get((x + dx, y), 0)) for (x, y), v in a.items()) for dx in range(-4, 5))
    return round(overlap / (total - overlap), 3)


def drawing_controls(root):
    # Recover the original tight slash and rounded 3 from two earlier passes.
    art = (HERE / "art.svg").read_text()
    narrow = art.replace(
        'data-width="417"><path fill-rule="evenodd" d="M24 803L307 -40H393L110 803Z"',
        'data-width="389"><path fill-rule="evenodd" d="M12 803L295 -40H381L98 803Z"',
    )
    assert narrow != art
    first = replace_path(narrow, 'data-chars="3"', "three.path")
    for name, svg in [("rounded", first), ("narrow", narrow)]:
        project = blank(root / name)
        master = root / f"{name}.svg"
        master.write_text(svg)
        patch = root / f"{name}.json"
        draft = run(
            "sketch",
            project,
            master,
            "--samples",
            HERE / "numbers.json",
            "--sizes",
            "16,24,44",
            "--strict",
            "--tabular",
            DIGITS,
            "--proof",
            root / f"{name}.png",
            "--patch",
            patch,
        )
        assert draft["complete"] and draft["samples"]["supported"] == 12
        assert not draft["lint"]["warnings"]
        assert run("apply", project, patch)["sha256"] == draft["candidate_sha256"]
    scores = {}
    for size in (16, 24, 44):
        old, new = [similarity(root / name / "Shoal.ttf", size) for name in ("rounded", "narrow")]
        scores[size] = [old, new]
        assert old > new
    print("3 and Cyrillic Ze, coverage similarity", scores, flush=True)
    return scores


def check_gaps(project):
    result = run("clearance", project, "--all-pairs", "--min-gap", "44")
    assert result["coverage"]["checked"] == 15337
    return result["concerns"]


def fit(root):
    counts = [check_gaps(root / "narrow")]
    for name in ["typical", "floor", "initial"]:
        project = blank(root / name)
        master = HERE / "art.svg" if name == "initial" else root / "narrow.svg"
        args = [] if name == "typical" else ["--min-gap", "44"]
        patch = root / f"{name}.patch"
        fit = run(
            "bearings",
            project,
            master,
            "--target",
            "108",
            *args,
            "--tabular",
            DIGITS,
            "--samples",
            HERE / "fitting.json",
            "--sizes",
            "24,44",
            "--sheet",
            root / f"{name}.svg",
            "--proof",
            root / f"{name}.png",
            "--patch",
            patch,
        )
        if name == "floor":
            assert fit["below_floor"] == [{"group": "/", "after": [12, 8]}]
        if name == "initial":
            assert fit["adjusted"] == 78 and not fit["below_floor"]
        assert run("apply", project, patch)["sha256"] == fit["candidate_sha256"]
        counts.append(check_gaps(project))
    print("Gaps under 44", counts, flush=True)
    assert counts == [401, 248, 16, 0]
    project = root / "initial"
    patch = write(root / "diamond.json", run("propose", project, "0", HERE / "diamond.svg"))
    run(
        "sketch",
        project,
        "--review",
        patch,
        "--samples",
        HERE / "numbers.json",
        "--sizes",
        "16,24,44",
        "--strict",
        "--proof",
        root / "figures.png",
    )
    assert run("apply", project, patch)["targets"] == ["0"]
    kit = root / "unspaced.json"
    assert run("pack", project, "--source", kit)["independent"] == ["0"]
    return kit, counts


def space(root, kit):
    fonts = []
    for mode in MODES:
        project = root / mode
        if mode != "initial":
            run("unpack", kit, project)
            patch = root / f"{mode}.patch"
            if mode == "manual":
                write(patch, run("kern", project, HERE / "pairs.json"))
            else:
                method = ["--minimum-only"] if mode == "distance" else []
                report = run(
                    "optical",
                    project,
                    "--samples",
                    HERE / "anchors.json",
                    "--all-pairs",
                    *method,
                    "--min-gap",
                    "44",
                    "--limit",
                    "8192",
                    "--patch",
                    patch,
                    "--sizes",
                    "24,40",
                    "--proof",
                    root / f"{mode}.png",
                )
                assert not report["deferred"] and not report["blocked"]
            run("apply", project, patch)
        file = project / "Shoal.ttf"
        assert not check_gaps(project)
        with TTFont(file) as font:
            cmap = font.getBestCmap()
            assert len(cmap) == 150
            assert {font["hmtx"][cmap[ord(c)]][0] for c in DIGITS} == {526}
        if fonts:
            assert run("compare", fonts[0], file)["unchanged"] == 150
        fonts.append(file)
    return fonts


def advance(font, text, lang):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = lang
    hb.shape(font, buffer)
    assert all(g.codepoint for g in buffer.glyph_infos)
    return sum(g.x_advance for g in buffer.glyph_positions)


def holdout(root, fonts):
    labels = []
    design = set(re.findall(r"\w+", (HERE / "anchors.json").read_text().casefold()))
    for language in ("en", "ru"):
        words = (HERE / f"{language}.txt").read_text().split()
        assert len(set(words)) == len(words) == 100
        assert not design.intersection(w.casefold() for w in words)
        labels.extend(words)
        page = run(
            "audition",
            *fonts,
            "--language",
            language,
            "--sizes",
            "18,38",
            "--proof",
            root / f"{language}.html",
            samples=words,
        )
        for file, profile in zip(fonts, page["fonts"], strict=True):
            font = hb.Font(hb.Face(file.read_bytes()))
            assert profile["advances"] == [advance(font, w, language) for w in words]
    words_file = write(root / "words.json", labels)
    stats = {}
    for mode in MODES:
        report = run(
            "clearance",
            root / mode,
            "--samples",
            words_file,
            "--min-gap",
            "44",
            "--proof",
            root / f"{mode}-gaps.svg",
        )
        assert not report["concerns"] and len(report["lines"]) == 200
        gaps = [p["current"]["gap"] for line in report["lines"] for p in line["pairs"]]
        assert len(gaps) == 1098
        stats[mode] = {
            "under55": sum(g < 55 for g in gaps),
            "over150": sum(g > 150 for g in gaps),
            "median": round(median(gaps), 1),
            "pairs": len(json.loads((root / mode / "outline.json").read_bytes()).get("kern", {})),
        }
    print("Held-out spacing", stats, flush=True)
    assert [row["over150"] for row in stats.values()] == [33, 0, 0, 0]
    return labels, stats


def revise(root, labels):
    control, recipient = root / "manual", root / "recipient"
    packet = root / "Shoal.html"
    first = run("pack", control, packet)
    assert first["independent"] == ["0"] and first["pairs"] == 86
    assert run("unpack", packet, recipient)["sha256"] == first["sha256"]
    before = root / "before.svg"
    run("redraw", recipient, "--sheet", before)
    grid = root / "grid.svg"
    panels = run("board", recipient, "--sheet", grid)["panels"]
    assert run("board", recipient, grid)["panels"] == panels
    assert len(panels) == 130
    same = run(
        "sketch", recipient, grid, "--from", before, "--strict", "--proof", root / "grid.png"
    )
    assert same["candidate_sha256"] == first["sha256"]
    after = root / "after.svg"
    after.write_text(replace_path(grid.read_text(), 'id="ebb"', "ebb.path"))
    patch = root / "edit.json"
    run(
        "sketch",
        recipient,
        after,
        "--from",
        before,
        "--samples",
        HERE / "change.json",
        "--strict",
        "--proof",
        root / "revised.png",
        "--sizes",
        "16,24,54",
        "--patch",
        patch,
    )
    revised = run("apply", recipient, patch)
    assert revised["protected"] == 147
    assert (recipient / "art/u0030.svg").read_bytes() == (HERE / "diamond.svg").read_bytes()

    def settings(project):
        manifest = json.loads((project / "outline.json").read_bytes())
        sheet = manifest.pop("sheet")
        assert sheet["sha256"] == sha256((project / "art/sheet.svg").read_bytes()).hexdigest()
        return manifest

    assert settings(recipient) == settings(control)
    assert not check_gaps(recipient)
    guards = [
        *labels,
        *json.loads((HERE / "numbers.json").read_bytes()),
        *json.loads((HERE / "change.json").read_bytes()),
    ]
    check = run(
        "check", control / "Shoal.ttf", recipient / "Shoal.ttf", HERE / "revision.json", samples=guards
    )
    assert check["matches"] and check["checked"] == len(guards)
    kit = root / "Shoal-Revised.html"
    assert run("pack", recipient, kit)["independent"] == ["0"]
    assert run("unpack", kit, root / "returned")["sha256"] == revised["sha256"]
    print("Shared e revision", check["actual"]["changes"], check["checked"], "protected samples")


def main(root):
    root.mkdir()
    scores = drawing_controls(root)
    kit, counts = fit(root)
    fonts = space(root, kit)
    words, stats = holdout(root, fonts)
    revise(root, words)
    write(root / "measurements.json", {"similarity": scores, "clearance": counts, "spacing": stats})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
