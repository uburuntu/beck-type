"""Dispatch only explicitly registered family packages."""
import argparse
from dataclasses import asdict, dataclass
from importlib import import_module
import json
import sys
from pathlib import Path

from .fonts import Fault, ROOT
from .outputs import Outputs, Specimen
from .proofs import FittingError

COMMANDS = ("list", "workbench", "agent", "dev", "new", "diff", "compatibility", "mix", "adapters", "migrate",
            "schema", "inspect", "plan", "build", "release", "verify", "rebuild", "check", "proof", "site")
if (ROOT / "toolkit/beck_cli/cli.py").is_file():
    COMMANDS += ("project",)
MATRIX = ("check", "proof", "site")


@dataclass(frozen=True)
class Family:
    id: str
    name: str
    module: str
    example: str
    route: str


def run(families, args, *, site_index=None):
    inputs = getattr(args, "inputs", [])
    digest = getattr(args, "sha256", None)
    if digest is not None and args.command not in ("verify", "rebuild"):
        raise Fault("DIGEST_UNUSED")
    target = getattr(args, "to", None)
    if args.command != "migrate" and target is not None:
        raise Fault("TARGET_UNUSED")
    port = getattr(args, "port", None)
    if port is not None and args.command != "dev":
        raise Fault("DEV_OPTION_UNUSED")
    if args.command != "diff" and (getattr(args, "feature", None) is not None
            or getattr(args, "text", None) is not None or getattr(args, "fail_on_change", False)
            or getattr(args, "both_on", False)):
        raise Fault("DIFF_OPTION_UNUSED")
    character = getattr(args, "character", None)
    if args.command != "new" and character is not None:
        raise Fault("CHARACTER_UNUSED")
    if args.command == "inspect" and getattr(args, "source", None) is not None:
        from .scaffold import inspect_source

        if inputs or args.profile is not None or args.family is not None or args.out is not None:
            raise Fault("INSPECT_USAGE", usage="inspect --from plexmono")
        return inspect_source(ROOT, args.source)
    if args.command != "new" and getattr(args, "source", None) is not None:
        raise Fault("SOURCE_UNUSED")
    if args.command != "mix" and args.command != "compatibility" and (
            getattr(args, "weight", None) is not None or getattr(args, "require", None)):
        raise Fault("COMPATIBILITY_OPTION_UNUSED")
    if args.command in ("workbench", "agent"):
        from .workbench import build, runner

        if inputs or args.profile is not None or args.family is not None:
            raise Fault(args.command.upper() + "_USAGE", usage=f"{args.command} [--out DIR]")
        out = Outputs(args.out or Path("dist"))
        path = build(out) if args.command == "workbench" else out.add("beck.cjs", runner())
        out.publish()
        return {"files": [path]}
    if args.command == "compatibility":
        from families.requirements import inspect_font, select
        from .compatibility import reports

        if not inputs or args.profile is not None or args.family is not None:
            raise Fault("COMPATIBILITY_USAGE", usage="compatibility FILE.ttf ... [--weight 700] [--require ID]")
        required = select(args.require) if args.require else {}
        sources = [inspect_font(path, args.weight) for path in inputs]
        report = {"version": 1, "sources": sources}
        if args.out is not None:
            out = Outputs(args.out)
            report["files"] = reports(out, report)
            out.publish()
        conflicts = [{"source": index, "id": key, "evidence": source["features"][key]}
                     for index, source in enumerate(sources) for key in required
                     if source["features"][key]["status"] == "conflict"]
        if conflicts:
            raise Fault("FEATURE_CONFLICT", conflicts=conflicts, files=report.get("files", []))
        return report
    if args.command in ("new", "diff"):
        if args.profile is not None or args.family is not None:
            raise Fault("OPTION_UNUSED", command=args.command)
        if args.command == "new":
            from .scaffold import scaffold

            if len(inputs) != 1 or args.out is not None:
                raise Fault("NEW_USAGE", usage="new my-font [--from plexmono] [--character g]")
            return scaffold(ROOT, inputs[0], args.source or "plexmono", "0" if character is None else character)
        from .diff import diff_fonts

        if len(inputs) != 2:
            raise Fault("DIFF_USAGE", usage="diff BEFORE.ttf AFTER.ttf [--feature TAG] [--text SAMPLE]")
        out = Outputs(args.out or Path("dist"))
        result = diff_fonts(Path(inputs[0]), Path(inputs[1]), out, text=args.text,
                            feature=args.feature, both_on=args.both_on)
        out.publish()
        if args.fail_on_change:
            summary = result["summary"]
            if (result["after"]["feature_present"] is False
                    or (args.both_on and not result["before"]["feature_present"])):
                raise Fault("DIFF_MISSING_FEATURE", feature=args.feature, files=result["files"])
            if summary["changed_clusters"] or summary["metrics_changed"]:
                raise Fault("DIFF_CHANGED", summary=summary, files=result["files"])
        return result
    if args.command in ("verify", "rebuild"):
        if (len(inputs) != 1 or args.family is not None or args.profile is not None
                or (args.out is not None and args.command == "verify")):
            raise Fault("RELEASE_USAGE", command=args.command)
        if args.command == "verify":
            from .releases import check
            return check(inputs[0], digest)
    elif inputs and args.command != "mix":
        raise Fault("UNEXPECTED_INPUTS", command=args.command)
    if callable(families):
        families = families()
    by_id = {f.id: f for f in families}
    if not families or len(by_id) != len(families) or len({f.route for f in families}) != len(families):
        raise Fault("FAMILY_REGISTRY")
    if args.family and args.family not in by_id:
        raise Fault("UNKNOWN_FAMILY", supported=list(by_id))
    if args.profile is not None and args.command not in ("plan", "build", "migrate", "release"):
        raise Fault("PROFILE_UNUSED", supported=["plan", "build", "migrate", "release"])
    if args.command == "list":
        return {"families": [asdict(f) for f in families], "commands": COMMANDS, "default": families[0].id}
    out = Outputs(args.out or Path("dist"))
    selected = by_id[args.family] if args.family else families[0]
    if args.command in ("release", "rebuild"):
        from families.release import compiler_inputs
        from . import releases

        def local_build(name, profile):
            if name not in by_id:
                raise Fault("UNKNOWN_FAMILY", supported=list(by_id))
            return releases.assemble(by_id[name], profile, compiler_inputs(name))

        if args.command == "rebuild":
            report = releases.check(inputs[0], digest, rebuild=local_build, out=out if args.out else None)
        else:
            profile = json.loads((args.profile or ROOT / selected.example).read_text(encoding="utf8"))
            report = releases.release(selected, profile, compiler_inputs(selected.id), out)
        out.publish()
        return report
    if args.command == "dev":
        if args.out is not None:
            raise Fault("OPTION_UNUSED", command="dev")
        from .dev import serve
        return serve(selected.id, 8000 if port is None else port)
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
        result = reports[selected.id] if args.family else {"families": reports}
        if args.command == "site" and not args.family and site_index:
            result["index"] = site_index(out)
        out.publish()
        return result
    package = import_module(selected.module)
    if args.command == "adapters":
        if not hasattr(package, "source_adapters"):
            raise Fault("ADAPTERS_UNSUPPORTED", family=selected.id)
        adapters = {k: a.to_dict() for k, a in package.source_adapters().items()}
        result = {"family": selected.id, "adapters": adapters}
        if args.out is not None:
            result["files"] = [out.add(spec["id"] + ".json", json.dumps(spec, indent=2).encode())
                               for spec in adapters.values()]
            out.publish()
        return result
    if args.command == "migrate":
        if not target or args.profile is None:
            raise Fault("MIGRATION_USAGE", usage="migrate --profile FILE.json --to TARGET [--out DIR]")
        if not hasattr(package, "migrate"):
            raise Fault("MIGRATION_UNSUPPORTED", family=selected.id)
        report = package.migrate(json.loads(args.profile.read_text(encoding="utf8")), target)
        if args.out is not None:
            if (out.folder / "profile.json").resolve() == args.profile.resolve():
                raise Fault("MIGRATION_OVERWRITE", reason="Choose a destination separate from the source profile.")
            report["files"] = [out.add("profile.json", json.dumps(report["profile"], indent=2).encode())]
            out.publish()
        return report
    if args.command == "mix":
        if getattr(args, "require", None) or not inputs:
            raise Fault("MIX_USAGE", usage="mix wayline.arrows signal.bars [--weight 700]")
        if not hasattr(package, "mix"):
            raise Fault("MIX_UNSUPPORTED", family=selected.id)
        report = package.mix(inputs, getattr(args, "weight", None), out)
        out.publish()
        return report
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


def main(families, *, site_index=None):
    if sys.argv[1:2] == ["project"] and "project" in COMMANDS:
        from .beck_cli.cli import main as project_main
        return project_main(sys.argv[2:])
    cli = argparse.ArgumentParser(description="Build and prove the Beck Type collection.")
    cli.add_argument("command", choices=COMMANDS)
    cli.add_argument("--family", help="Project ID from list. Check, proof and site default to all families.")
    cli.add_argument("--sha256", help="Trusted whole-ZIP digest for verify or rebuild")
    cli.add_argument("--profile", type=Path)
    cli.add_argument("--to", help="Target adapter ID for migrate. See adapters for supported IDs.")
    cli.add_argument("--port", type=int, help="Local dev port, 0 chooses an available port")
    cli.add_argument("--out", type=Path, help="Artifact directory (default dist)")
    cli.add_argument("inputs", nargs="*", help="New family slug, mixer IDs or paths to fonts")
    cli.add_argument("--from", dest="source", help="Pinned source for new or inspect (plexmono)")
    cli.add_argument("--character", help="Choose a starter for new. See inspect --from plexmono for supported characters.")
    cli.add_argument("--feature", help="Compare feature off vs on using a four-character tag")
    cli.add_argument("--text", help="Synthetic sample for diff. Report includes the text and embeds both fonts.")
    cli.add_argument("--both-on", action="store_true", help="Enable --feature in both fonts to compare releases")
    cli.add_argument("--fail-on-change", action="store_true",
                     help="Write reports and fail on changed clusters, line metrics or missing requested features")
    cli.add_argument("--weight", type=int, help="Mixer weight or wght coordinate for compatibility checks")
    cli.add_argument("--require", action="append", help="Fail on an incompatible feature ID. Repeatable")
    args = cli.parse_intermixed_args()
    try:
        result = run(families, args, site_index=site_index)
        print(json.dumps(result if args.command == "schema" else {"ok": True, **result}))
    except (Fault, FittingError, OSError, ValueError) as exc:
        reason = exc.detail if isinstance(exc, (Fault, FittingError)) else {
            "code": type(exc).__name__, "detail": str(exc)}
        print(json.dumps({"ok": False, "error": reason}))
        return 1
    return 0
