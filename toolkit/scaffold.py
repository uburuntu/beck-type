"""Create an in-tree starter. Publish its registry record only after all files exist."""
from contextlib import ExitStack
import json
from pathlib import Path
import re

from .fonts import ROOT, Fault
from .starter import choices, source_files, source_spec


TEMPLATES = Path(__file__).parent / "templates"


def valid_id(value):
    """Portable folder names and route segments, without dot or path syntax."""
    return (isinstance(value, str) and 1 <= len(value) <= 32
            and bool(re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value))
            and not re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", value))


def inspect_source(root: Path, source: str) -> dict:
    if source != "plexmono":
        raise Fault("UNKNOWN_SOURCE", supported=["plexmono"])
    spec = source_spec(root)
    source_files(root, spec)
    return {"source": spec, "choices": choices()}


def scaffold(root: Path, name: str, source: str, character: str = "0") -> dict:
    if not valid_id(name):
        raise Fault("FAMILY_ID", expected="Lowercase ASCII slug starting with a letter, up to 32 characters")
    if name in {"challenge", "workbench", "survey-pike", "saltmarsh-ledger"}:
        raise Fault("FAMILY_EXISTS", family=name, route=name)
    if "plex" in name.split("-") or name in {"plexmono", "ibmplexmono"}:
        raise Fault("RESERVED_NAME", reserved="Plex")
    parent = root / "families"
    if parent.is_symlink() or not parent.is_dir():
        raise Fault("FAMILIES_PATH", path=str(parent))
    # Installers may ignore case. PostScript names also drop spaces between words.
    for entry in parent.iterdir():
        other = entry.name.removesuffix(".py").lower().replace("-", "")
        if other == name.replace("-", ""):
            raise Fault("FAMILY_EXISTS", family=name, path=str(entry))
    inputs = inspect_source(root, source)
    options = {item["character"]: item for item in inputs["choices"]}
    if character not in options:
        raise Fault("UNKNOWN_CHARACTER", character=character, supported=list(options),
                    hint=f"Run ./beck inspect --from {source} to see the available designs.")
    display = "Beck " + name.replace("-", " ").title()
    directory = parent / name
    manifest = {"id": name, "name": display, "example": f"families/{name}/example.json", "route": name}
    profile = {"version": 1, "family": name, "alternate": True}
    files = {}
    for template in ("__init__.py", "lab.html", "README.md"):
        text = (TEMPLATES / (template + ".in")).read_text(encoding="utf8")
        if template == "lab.html":
            mark = (ROOT / "families/cover/monogram.html").read_text(encoding="utf8")
            text = text.replace("<!--monogram.html-->", mark.strip())
        files[template] = text.replace("@NAME@", display).replace("@ID@", name)
    files["catalog.json"] = json.dumps(options[character], indent=2, ensure_ascii=False) + "\n"
    files["example.json"] = json.dumps(profile, indent=2) + "\n"
    files["family.json"] = json.dumps(manifest, indent=2) + "\n"
    try:
        directory.mkdir()
    except FileExistsError as exc:
        raise Fault("FAMILY_EXISTS", family=name) from exc
    with ExitStack() as rollback:
        rollback.callback(directory.rmdir)
        for filename, content in files.items():
            path = directory / filename
            with path.open("x", encoding="utf8", newline="\n") as handle:
                rollback.callback(path.unlink)
                handle.write(content)
        rollback.pop_all()
    return {"family": manifest, "source": inputs["source"], "feature": options[character],
            "files": [f"families/{name}/{key}" for key in files],
            "guide": f"families/{name}/README.md", "edit": f"families/{name}/catalog.json",
            "preview": f"./beck proof --family {name}"}
