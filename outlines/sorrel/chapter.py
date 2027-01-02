"""Reopen a bilingual cookbook, add Vietnamese, revise and measure the printed pixels."""

import json
import sys
from pathlib import Path

from vietnamese import labels, trial
from vowels import chapter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "qa"))
sys.path.insert(0, str(HERE.parent / "editions"))
from linebox import check
from replay import run


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    return path


def replay(base, root):
    root.mkdir()
    project = root / "cookbook"
    run("unpack", base / "Reader.html", project)
    old = root / "before.svg"
    assert run("redraw", project, "--sheet", old)["independent"] == ["0"]
    ref = json.loads((project / "outline.json").read_bytes())["kern"]
    original = root / "Original.ttf"
    original.write_bytes((project / "Sorrel.ttf").read_bytes())
    words = save(root / "labels.json", labels())
    for name in ("First", "Revised"):
        early = name == "First"
        sheet, kern, letters = chapter(old.read_text(), ref, early=early)
        page = root / f"{name}.svg"
        page.write_text(sheet)
        pairs = save(root / f"{name}-pairs.json", kern)
        proposal = save(
            root / f"{name}.json",
            run("propose", project, "--sheet", page, "--from", old, "--kern", pairs),
        )
        audit = run(
            "sketch",
            project,
            "--review",
            proposal,
            "--strict",
            "--proof",
            root / f"{name}-review.html",
            status=int(early),
        )
        findings = audit["outline_review"]["findings"]
        assert all(item["kind"] == "crowded_accent" for item in findings)
        observed = {
            item["group"]: round(item["measurement"]["gap"], 2) for item in findings
        }
        assert observed == ({"Ẵ": 4.17, "Ắ": 8.43, "Ằ": 9.36} if early else {})
        target = root / name
        preview = run("preview", project, proposal, "--fonts", target)
        font = target / "Sorrel.ttf"
        plan = save(
            root / "plan.json",
            {"version": 1, "added": letters, "preserve_ink_bounds": True},
        )
        before = run(
            "check", original, font, plan, "--samples", HERE / "protected.json"
        )
        assert before["matches"] and before["checked"] == 157
        assert before["actual"]["unchanged"] == 258
        # All lines fit in design units. A grid-fitted accent can still exceed a tight crop.
        report = check(font, words, "vi", [16, 17, 18, 24, 32], root / f"{name}.png")
        assert report["sha256"] == preview["sha256"]
        assert not report["incomplete"] and not report["outside_line"]
        assert all(not line["blank"] for line in report["sizes"].values())
        assert bool(report["sizes"][17]["outside"]) == early
        print(
            name,
            {px: len(row["outside"]) for px, row in report["sizes"].items()},
            flush=True,
        )
        save(root / f"{name}-fit.json", report)
        if early:
            assert original.read_bytes() == (project / "Sorrel.ttf").read_bytes()
            continue
        assert run("apply", project, proposal)["sha256"] == preview["sha256"]
        package = root / "Combined.html"
        run("pack", project, package)
        dest = root / "Returned"
        restored = run("unpack", package, dest)
        assert restored["regenerated"] == 337 and restored["independent"] == ["0"]
        assert restored["pairs"] == 6238 and restored["sha256"] == preview["sha256"]
        assert json.loads((dest / "outline.json").read_bytes())["kern"] == ref | kern
        assert (dest / "Sorrel.ttf").read_bytes() == font.read_bytes()
        run("redraw", dest, "--sheet", root / "returned.svg")
        assert (root / "returned.svg").read_text() == sheet
        trial(dest / "Sorrel.ttf", root / "readings")


if __name__ == "__main__":
    replay(Path(sys.argv[1]), Path(sys.argv[2]))
