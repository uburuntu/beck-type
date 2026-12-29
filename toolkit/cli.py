"""Dispatch only explicitly registered family packages."""
import argparse
from dataclasses import asdict, dataclass
from importlib import import_module
import json
from pathlib import Path

from .fonts import Fault, ROOT
from .outputs import Outputs, Specimen
from .proofs import FittingError

COMMANDS = ("list", "schema", "inspect", "plan", "build", "check", "proof", "site")
MATRIX = ("check", "proof", "site")


@dataclass(frozen=True)
class Family:
    id: str
    name: str
    module: str
    example: str
    route: str


def run(families, args):
    by_id = {f.id: f for f in families}
    if not families or len(by_id) != len(families) or len({f.route for f in families}) != len(families):
        raise Fault("FAMILY_REGISTRY")
    if args.family and args.family not in by_id:
        raise Fault("UNKNOWN_FAMILY", supported=list(by_id))
    if args.profile is not None and args.command not in ("plan", "build"):
        raise Fault("PROFILE_UNUSED", supported=["plan", "build"])
    if args.command == "list":
        return {"families": [asdict(f) for f in families], "commands": COMMANDS, "default": families[0].id}
    out = Outputs(args.out)
    selected = by_id[args.family] if args.family else families[0]
    if args.command in MATRIX:
        reports = {}
        if args.command == "site":
            out.add("site/.nojekyll", b"")
        for family in [selected] if args.family else families:
            page = None if args.command == "check" else Specimen(out, family, args.command == "site")
            try:
                reports[family.id] = import_module(family.module).matrix(page)
            except (Fault, FittingError) as exc:
                exc.detail.setdefault("family", family.id)
                raise
        out.publish()
        return reports[selected.id] if args.family else {"families": reports}
    package = import_module(selected.module)
    if args.command == "schema":
        return package.schema()
    if args.command == "inspect":
        return package.inspect()
    profile = json.loads((args.profile or ROOT / selected.example).read_text(encoding="utf8"))
    if args.command == "plan":
        return package.plan(profile)
    report = package.build(profile, out)
    out.publish()
    return report


def main(families):
    cli = argparse.ArgumentParser(description="Build and prove the Beck Type collection.")
    cli.add_argument("command", choices=COMMANDS)
    cli.add_argument("--family", help="Project ID from list. Check, proof and site default to all families.")
    cli.add_argument("--profile", type=Path)
    cli.add_argument("--out", type=Path, default=Path("dist"))
    args = cli.parse_args()
    try:
        result = run(families, args)
        print(json.dumps(result if args.command == "schema" else {"ok": True, **result}))
    except (Fault, FittingError, OSError, ValueError) as exc:
        reason = exc.detail if isinstance(exc, (Fault, FittingError)) else {
            "code": type(exc).__name__, "detail": str(exc)}
        print(json.dumps({"ok": False, "error": reason}))
        return 1
    return 0
