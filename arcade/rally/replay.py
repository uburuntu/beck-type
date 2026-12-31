"""Revise the pit sign and kart number, then put back only the upright T."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CUTS = HERE / "cuts.json"
CHANGES = HERE / "changes.json"
SAMPLE = "PIT-STOP / ПИТ-СТОП 07"


def load(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return path


def replay(binary, root):
    project = shutil.copytree(HERE / "fonts", root / "rally", ignore=shutil.ignore_patterns("dist"))
    source = project / "family.json"
    expected = load(source)

    def run(*cmd, error=None):
        p = subprocess.run([binary, *cmd], capture_output=True)
        if error:
            assert p.returncode == 1 and not p.stdout and error in json.loads(p.stderr)["error"], p
            return
        assert p.returncode == 0, p
        return json.loads(p.stdout)

    def font(report, style):
        return project / report["directory"] / report["styles"][style]["file"]

    def revise(name, previous, changes, redraws):
        before = source.read_bytes()
        patch = save(root / f"{name}.patch", run("derive", project, CUTS, changes))
        proof = run("preview", project, patch, SAMPLE, root / f"{name}.svg")
        assert source.read_bytes() == before and not (project / proof["directory"]).exists()
        for style, chars in redraws.items():
            face = proof["styles"][style]
            assert face["targets"] == sorted(chars) and face["protected"] == 76 - len(chars)
            assert not face.pop("sample")["shaped_missing"]

        result = run("apply", project, patch)
        assert result == proof and load(source) == expected
        assert run("build", project)["directory"] == result["directory"]
        for style, chars in redraws.items():
            old, new = font(previous, style), font(result, style)
            diff = run("compare", old, new)
            assert diff["changes"] == dict(added=[], removed=[], metrics=[], redrawn=list(chars))
            assert diff["unchanged"] == 76 - len(chars)
            if not chars:
                assert old.read_bytes() == new.read_bytes()
        return result

    aliases = dict(zip("АВЕКМНОРСТХ", "ABEKMHOPCTX", strict=True))
    tracked = load(CUTS)["Italic"]["track"]
    assert len(tracked) == len(set(tracked)) == 56
    for face in expected.values():
        art = face["art"]
        assert {c: v for c, v in art.items() if isinstance(v, str)} == aliases
        assert art.keys() - aliases.keys() - set(tracked) == set("0127TZГИЙ")

    original = run("build", project)
    # A shorter space gives the same font. Even an unrelated edit must catch the drift.
    pristine = source.read_bytes()
    shorter = load(source)
    shorter["Italic"]["art"][" "] = shorter["Regular"]["art"][" "]
    changed = save(source, shorter).read_bytes()
    same = run("build", project)
    assert font(same, "Italic").read_bytes() == font(original, "Italic").read_bytes()
    run("derive", project, CUTS, CHANGES, error="U+0020")
    assert source.read_bytes() == changed
    source.write_bytes(pristine)

    # In the new Italic O, row six moves two cells right and row ten stays put.
    upright_t = expected["Regular"]["art"]["T"]
    changes = load(CHANGES)
    assert {style: sorted(edits) for style, edits in changes.items()} == {
        "Regular": ["O", "T"],
        "Italic": ["7"],
    }
    for style, edits in changes.items():
        expected[style]["art"].update(edits)
    italic_o = expected["Italic"]["art"]["O"]
    italic_o[5], italic_o[9] = "..###.###", "###.###.."
    mixed = revise("mixed", original, CHANGES, {"Regular": "OTОТ", "Italic": "7OО"})

    review = mixed["derivation"]["Italic"]
    assert review["derived"] == "O" and review["links"] == {"О": "O"}
    assert review["local"] == "7" and review["preserved"] == "TТ"

    # The upright T loses its foot. The slanted T and the longer 7 must survive.
    reset = save(root / "reset.json", {"Regular": {"T": upright_t}})
    expected["Regular"]["art"]["T"] = upright_t
    revise("reset", mixed, reset, {"Regular": "TТ", "Italic": ""})
    current = source.read_bytes()
    run("apply", project, root / "mixed.patch", error="conflict")
    assert source.read_bytes() == current

    print("Redrew four Regular and three Italic glyphs. Restoring T kept Italic intact.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=HERE.parents[1] / "target/debug/glyphry")
    parser.add_argument("--keep", type=Path, help="new directory for the edits, proofs and fonts")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir()
        replay(args.binary, args.keep)
    else:
        with TemporaryDirectory() as temp:
            replay(args.binary, Path(temp))
