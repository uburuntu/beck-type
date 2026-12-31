"""Reissue an edited digit subset through all clients. Reject stale or incomplete inputs."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / "arcade/port"
ART = ROOT / "arcade/fathom/edits"


def run(*args, error=None):
    result = subprocess.run(args, capture_output=True, cwd=ROOT)
    if error:
        assert result.returncode and error in json.loads(result.stderr)["error"], (
            error,
            result.stdout,
            result.stderr,
        )
    else:
        assert not result.returncode, result.stderr
        return json.loads(result.stdout)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(directory):
    return {
        p.relative_to(directory).as_posix(): p.read_bytes()
        for p in directory.rglob("*")
        if p.is_file()
    }


def trial(binary, root):
    project, start, old = (root / name for name in ("project", "input", "kit"))
    start.mkdir()
    run(binary, "init", project, "Beacon", "--from", PORT / "PortPicnic.ttf", PORT / "OFL.txt")
    built = run(binary, "build", project)
    face = project / built["file"]
    (start / "base.ttf").write_bytes(face.read_bytes())
    notice = (project / "OFL.txt").read_bytes()
    (start / "OFL.txt").write_bytes(notice)
    recipe = {
        "family": "Scoreboard",
        "source_sha256": built["sha256"],
        "notice_sha256": sha(notice),
        "ranges": [[48, 57]],
        "required": "107",
    }
    (start / "recipe.json").write_text(json.dumps(recipe))
    run(binary, "web", start / "recipe.json", old)
    patch = root / "patch.json"
    patch.write_text(
        json.dumps(run(binary, "propose", project, "0", ART / "lantern.svg", "7", ART / "hook.svg"))
    )
    run(binary, "apply", project, patch)
    working = old / "recipe.json"
    dest = root / "declined"

    def reject(error, chars="07"):
        before = snapshot(root)
        run(binary, "web-update", working, project, chars, dest, error=error)
        assert snapshot(root) == before and not dest.exists()

    def change(path, data, error):
        saved = path.read_bytes()
        path.write_bytes(data)
        reject(error)
        path.write_bytes(saved)

    for file in ("base.ttf", "OFL.txt", "font.css", "font.woff2"):
        change(old / file, b"changed", file)
    change(face, (old / "base.ttf").read_bytes(), "stale")
    change(old / "index.html", b"modified", "index.html")
    reject("once", "00")
    reject("outside", "A")
    reject("expected redraws", "7")
    for edits, error in [
        ({"max_bytes": 1}, "over max_bytes"),
        ({"ranges": [[48, 56]]}, "drop U+0039"),
        ({"ranges": [[47, 57]]}, "add U+002F"),
        ({"family": "Rename"}, "font.css"),
        ({"required": "07A"}, "U+0041"),
        ({"preview_files": ["missing"]}, "preview_files"),
    ]:
        change(working, json.dumps(recipe | edits).encode(), error)
    # The default page also survives an ordinary update.
    plain = root / "plain"
    run(binary, "web-update", working, project, "70", plain)
    assert (old / "index.html").read_bytes() == (plain / "index.html").read_bytes()

    # Turn the first delivery into a custom kit. Return once more with
    # hand changes to the HTML, CSS, sample text and an extra asset.
    recipe["preview_files"] = ["index.html", "style.css"]
    (old / "style.css").write_text("/* draft */")
    working.write_text(json.dumps(recipe))
    custom = root / "custom"
    run(binary, "web", working, custom)
    working = custom / "recipe.json"
    change(
        working,
        json.dumps(recipe | {"preview_files": ["index.html"]}).encode(),
        "missing a previous asset",
    )
    (custom / "local.txt").write_text("private")
    (custom / "index.html").write_text("<h1>0710</h1>")
    (custom / "style.css").write_text("h1{color:teal}")
    (custom / "art").mkdir()
    (custom / "art/star.svg").write_text("<svg/>")
    recipe["preview_files"].append("art/star.svg")
    recipe["required"] = "0710"
    data = (json.dumps(recipe, indent=4) + "\n").replace("\n", "\r\n").encode()
    working.write_bytes(data)
    state = snapshot(custom)
    source = snapshot(project)
    results = []
    for i, prefix in enumerate(
        (
            [binary],
            [sys.executable, "bindings/python/smoke.py", binary],
            ["node", "bindings/node/smoke.mjs", binary],
        )
    ):
        out = root / f"new-{i}"
        result = run(*prefix, "web-update", working, project, "07", out)
        assert snapshot(project) == source and snapshot(custom) == state
        files = snapshot(out)
        assert "local.txt" not in files
        for file in [*recipe["preview_files"], "OFL.txt", "font.css"]:
            assert files[file] == state[file]
        assert files["base.ttf"] == face.read_bytes()
        assert files["recipe.json"] == data.replace(
            built["sha256"].encode(), sha(face.read_bytes()).encode()
        )
        assert result["kit"] == json.loads(files["report.json"])
        assert result["working_copy"] == {
            "recipe_edited": True,
            "preview_added": ["art/star.svg"],
            "preview_edited": ["index.html", "style.css"],
        }
        for key, file, count in (("ttf", "base.ttf", 574), ("woff2", "font.woff2", 8)):
            assert result[key]["unchanged"] == count
            assert result[key]["changes"] == dict(
                added=[], redrawn=["0", "7"], metrics=[], removed=[]
            )
            assert result[key]["before_sha256"] == sha(state[file])
            assert result[key]["after_sha256"] == sha(files[file])
        results.append((result, files))
    assert results[0] == results[1] == results[2]
    run(binary, "web", out / "recipe.json", root / "replay")
    assert snapshot(root / "replay") == files
    print("Two reviewed edits, 10 web digits, 3 clients and a byte-identical replay.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        trial(Path(sys.argv[1]).resolve(), Path(tmp))
