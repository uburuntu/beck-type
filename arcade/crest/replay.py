"""Exercise the original four-arrow handoff and two competing revisions."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--binary", type=Path, default=HERE.parents[1] / "target/debug/glyphry")
parser.add_argument("--save", action="store_true")
args = parser.parse_args()
ARROWS = "↑→↓←"
SAMPLE = "❄ 07:35 −12°C ↑→↓←"


def run(*argv, error=None):
    result = subprocess.run([args.binary.resolve(), *argv], capture_output=True)
    if error:
        assert result.returncode == 1 and error in json.loads(result.stderr)["error"], result
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


with TemporaryDirectory() as temp:
    root = Path(temp)
    project = root / "weather"
    shutil.copytree(HERE, project, ignore=shutil.ignore_patterns("*.ttf", "*.svg"))
    source = project / "art.json"
    font = project / "CrestKiln.ttf"
    run("build", project)
    assert font.read_bytes() == (HERE / font.name).read_bytes()

    # Prepare the whole revision before the artist revisits the colon.
    grouped = run("propose", project, project / "arrows.json")
    pending = write(root / "group.patch", grouped)
    draws = json.loads((project / "arrows.json").read_text())
    singles = [run("propose", project, c, write(root / "tile.json", draws[c])) for c in ARROWS]
    assert sorted(singles, key=lambda item: item["target"]) == grouped
    run("apply", project, project / "colon.patch")
    baseline = root / "colon.ttf"
    shutil.copyfile(font, baseline)
    protected = source.read_bytes(), font.read_bytes()
    before = root / "before.svg"
    run("proof", font, SAMPLE, before)
    after = root / "after.svg"
    preview = run("preview", project, pending, SAMPLE, after)
    assert not preview["sample"]["shaped_missing"]
    assert protected == (source.read_bytes(), font.read_bytes())
    assert before.read_bytes() != after.read_bytes()
    # The two standalone documents can also be embedded side by side.
    ids = set()
    for page in (before, after):
        text = page.read_text()
        anchor, = re.findall(r'<g id="([^"]+)"', text)
        assert text.count(f'xlink:href="#{anchor}"') == 3
        ids.add(anchor)
    assert len(ids) == 2

    # A rival left arrow is the last item of the original agent's batch.
    collision = root / "rival"
    shutil.copytree(project, collision)
    rival = write(root / "rival.patch", run("propose", collision, "←", project / "rival.json"))
    run("apply", collision, rival)
    files = [collision / f.name for f in (source, font)]
    good = [f.read_bytes() for f in files]
    unordered = write(root / "singles.patch", singles)
    run("apply", collision, unordered, error="U+2190")
    run("preview", collision, pending, SAMPLE, root / "invalid.svg", error="U+2190")
    assert [f.read_bytes() for f in files] == good and not (root / "invalid.svg").exists()

    # Force the second replacement to fail, after the new source was written.
    blocked = root / "blocked"
    shutil.copytree(project, blocked, ignore=shutil.ignore_patterns("*.ttf"))
    (blocked / font.name).mkdir()
    run("apply", blocked, pending, error="cannot replace")
    assert (blocked / source.name).read_bytes() == protected[0]

    result = run("apply", project, pending)
    assert result["sha256"] == preview["sha256"] == run("build", project)["sha256"]
    assert result["protected"] == 26
    expected = write(root / "allowed.json", {"redrawn": list(ARROWS)})
    assert run("compare", baseline, font, expected)["matches"]
    final = root / "proof.svg"
    run("proof", font, SAMPLE, final)
    assert final.read_bytes() == after.read_bytes()
    for path in (before, after):
        if args.save:
            shutil.copyfile(path, HERE / path.name)
        assert path.read_bytes() == (HERE / path.name).read_bytes()
    print(result)
