"""Install a locally built wheel as a tool. Rebuild a private revision with only that installation."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
ART = """<svg xmlns="http://www.w3.org/2000/svg">
<g data-chars="IІ" data-width="400"><path d="M50 10H250V200L262 210L250 220V690H50Z"/></g>
<g data-chars="OО" data-width="500"><path fill-rule="evenodd" d="M50 10H450V690H50Z M150 110V590H350V110Z"/></g>
<g data-chars="0" data-width="500"><path fill-rule="evenodd" d="M50 10H450V690H50Z M150 110V590L350 510V110Z"/></g>
</svg>"""


def check_skill(run, work, info):
    """Exercise the instructions actually shipped in this CLI, without a shell."""
    project = work / "empty project"
    skills = project / ".agents/skills"
    skills.mkdir(parents=True)
    export = run("glyphry", "skill", skills)
    assert export["version"] == info["skill"]["version"] == 1
    assert info["handoffs"] == ["glyphry-outline/1", "glyphry-outline/2", "glyphry-masters/1"]
    skill = (skills / "glyphry/SKILL.md").read_text(encoding="utf-8")
    assert skill == (ROOT / "crates/glyphry-cli/skills/glyphry/SKILL.md").read_text(encoding="utf-8")
    (project / "art.svg").write_text(re.search(r"```svg\n(.+?)```", skill, re.DOTALL)[1], encoding="utf-8")
    (project / "words.json").write_text(re.search(r"Save `(\[.*?\])`", skill)[1], encoding="utf-8")
    reports = {}
    for block in re.findall(r"```sh\n(.*?)```", skill, re.DOTALL):
        for command in block.strip().splitlines():
            tool, name, *args = shlex.split(command)
            assert tool == "glyphry"
            reports[name] = run(tool, name, *args, cwd=project)
            if name == "redraw":
                art = (project / "before.svg").read_text(encoding="utf-8")
                for old, new in re.findall(r"`(V[0-9]+H[0-9]+)` to `(V[0-9]+H[0-9]+)`", skill):
                    art = art.replace(old, new)
                (project / "after.svg").write_text(art, encoding="utf-8")
    assert reports["compare"]["changes"] == {"added": [], "removed": [], "metrics": [], "redrawn": ["H", "Н"]}
    assert reports["compare-text"]["matches"]
    assert reports["sketch"]["lint"]["strict"] and not reports["sketch"]["lint"]["blocked"]
    assert (
        run("glyphry", "unpack", "Revised.html", "returned", cwd=project)["sha256"]
        == reports["apply"]["sha256"]
    )


def check(wheel, work):
    with ZipFile(wheel) as archive:
        assert archive.getinfo("glyphry/bin/glyphry").external_attr >> 16 & 0o111
        assert b"MIT License" in archive.read("glyphry/THIRD_PARTY.md")

    tools, scripts = work / "tools", work / "bin"
    settings = dict(
        os.environ, UV_CACHE_DIR=str(work / "cache"), UV_TOOL_DIR=str(tools), UV_TOOL_BIN_DIR=str(scripts)
    )
    uv = ["uv", "--no-config", "tool"]
    python = ["--python", sys.executable]
    start = monotonic()
    subprocess.run([*uv, "install", *python, "--no-build", wheel], cwd=work, env=settings, check=True)
    installed = monotonic()

    # Nothing else on PATH. An accidental "python3" cannot use the host's compiler.
    trap = scripts / "python3"
    trap.write_text("#!/bin/sh\nexit 74\n")
    trap.chmod(0o755)
    env = {"HOME": str(work), "PATH": str(scripts), "UV_OFFLINE": "1", "GLYPHRY_PYTHON": str(trap)}

    def run(*args, cwd=work):
        proc = subprocess.run(args, cwd=cwd, env=env, check=False, capture_output=True, text=True)
        assert proc.returncode == 0, (args, proc.stderr, proc.stdout[:500])
        return json.loads(proc.stdout)

    doctor = run("glyphry", "doctor")
    assert doctor["matches_pins"] == {"ttf": True, "web": True}
    assert doctor["interpreter"] == "GLYPHRY_PYTHON -I"
    info = run("glyphry", "describe")
    assert info["protocol"] == 1
    run("glyphry", "init", "face", "Morning", "--outline", "--empty")
    (work / "art.svg").write_text(ART, encoding="utf-8")
    (work / "words.json").write_text('["IO0","ІО0"]', encoding="utf-8")
    first = run(
        "glyphry",
        "sketch",
        "face",
        "art.svg",
        "--samples",
        "words.json",
        "--proof",
        "desk.png",
        "--patch",
        "first.json",
    )
    proof = monotonic()
    assert (
        first["complete"]
        and first["image"]["samples"] == 2
        and (work / "desk.png").read_bytes().startswith(b"\x89PNG")
    )
    warning = next(d for d in first["lint"]["diagnostics"] if d["rule"] == "edge_projection")
    decision = {k: warning[k] for k in ("rule", "group", "fingerprint")}
    decision["reason"] = "Index mark on the shared upright"
    (work / "face/lint.json").write_text(json.dumps({"version": 1, "strict": True, "exceptions": [decision]}))
    run("glyphry", "apply", "face", "first.json")
    original = run("glyphry", "build", "face")
    run("glyphry", "pack", "face", "--with-lint", "handoff.html")
    start_edit = monotonic()
    run("glyphry", "unpack", "handoff.html", "recipient", "--with-lint")
    assert run("glyphry", "build", "recipient")["sha256"] == original["sha256"]
    (work / "second.svg").write_text(ART.replace("M150 110V590H350", "M150 140V590H350"), encoding="utf-8")
    revised = run(
        "glyphry",
        "sketch",
        "recipient",
        "second.svg",
        "--from",
        "art.svg",
        "--proof",
        "new.png",
        "--patch",
        "edit.json",
    )
    assert revised["lint"]["accepted"] == 1 and not revised["lint"]["blocked"]
    run("glyphry", "apply", "recipient", "edit.json")
    a, b = "face/Morning.ttf", "recipient/Morning.ttf"
    changes = run("glyphry", "compare", a, b)["changes"]
    assert changes == {"added": [], "removed": [], "metrics": [], "redrawn": ["O", "О"]}
    run("glyphry", "compare-text", a, b, "--samples", "words.json")
    edited = monotonic()

    for name in ("expanded.json", "base.ttf", "OFL.txt"):
        shutil.copy(ROOT / "meridian" / name, work)
    run("glyphry", "web", "expanded.json", "kit")
    expected = ROOT / "meridian/expanded"
    assert {p.name: p.read_bytes() for p in (work / "kit").iterdir()} == {
        p.name: p.read_bytes() for p in expected.iterdir()
    }

    check_skill(run, work, info)
    interpreter = tools / "glyphry-local/bin/python"
    assert (
        run(interpreter, "-I", "-c", "import glyphry,json; print(json.dumps(glyphry.invoke('doctor')))")
        == doctor
    )
    oneshot = subprocess.check_output(
        [*uv, "run", "--offline", *python, "--from", wheel, "glyphry", "doctor"], cwd=work, env=settings
    )
    assert json.loads(oneshot) == doctor
    print(
        json.dumps(
            {
                "install_s": installed - start,
                "proof_s": proof - installed,
                "revision_s": edited - start_edit,
                "wheel_bytes": wheel.stat().st_size,
                "platform": sys.platform,
                "cli": info["cli"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    with TemporaryDirectory(prefix="glyphry clean ") as directory:
        check(Path(sys.argv[1]).resolve(strict=True), Path(directory))
