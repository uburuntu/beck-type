"""Standalone and checkout interfaces use the same JSON and exit semantics."""
import argparse
from pathlib import Path
import sys

from . import VERSION
from .builder import build
from .compare import compare_artifacts
from .project import (BINARIES, SOURCES, Problem, digest, encode, filenames, inputs,
                      load, validate)
from .repertoire import PROFILES
from .validation import audit, check, read


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        raise Problem("USAGE", reason=message)


def parser():
    cli = Parser(prog="beck", description="Build and validate fonts in your own repository.")
    cli.add_argument("--version", action="version", version=VERSION)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("describe", help="Discover supported operations and profiles")
    inspect = commands.add_parser("inspect", help="Survey finished fonts without enforcing coverage")
    inspect.add_argument("fonts", type=Path, nargs="+")
    init = commands.add_parser("init", help="Create a project without overwriting any files")
    init.add_argument("sources", nargs="+", type=Path)
    init.add_argument("--project", type=Path, default=Path("beck.json"))
    init.add_argument("--family")
    init.add_argument("--license", type=Path)
    init.add_argument("--instance", help="Full instance name for a static Glyphs or Designspace build")
    init.add_argument("--web", choices=("woff", "woff2"), action="append")
    init.add_argument("--pin", action="store_true", help="Require the initial source digests")
    init.add_argument("--keep-overlaps", action="store_true")
    def match(sub):
        sub.add_argument("--match", choices=("mapped", "tables", "bytes"),
                         help="Require mapped properties (default), decoded tables or byte identity")

    for command, description in (("plan", "Check inputs and enumerate outputs"),
                                 ("check", "Enforce the project contract on existing files"),
                                 ("build", "Compile, check and package a fresh release candidate")):
        sub = commands.add_parser(command, help=description)
        sub.add_argument("project", nargs="?", default=Path("beck.json"), type=Path)
        if command != "plan":
            match(sub)
            sub.add_argument("--baseline", type=Path, help="Compare against files with the same names")
        if command == "build":
            sub.add_argument("--out", required=True, type=Path)
        if command == "check":
            sub.add_argument("--artifacts", type=Path, help="Directory of previously built outputs")
    diff = commands.add_parser("compare", help="Detect changes to mapped outlines, spacing and metadata")
    match(diff)
    changes = diff.add_mutually_exclusive_group()
    changes.add_argument("--allow-additions", action="store_true")
    changes.add_argument("--expect-additions", metavar="CHARS", help="Require exactly these new mappings")
    restore = commands.add_parser("restore", help="Plan a UFO recovery or write a new sibling master")
    restore.add_argument("source", type=Path)
    restore.add_argument("--reference", type=Path, required=True)
    restore.add_argument("--chars", required=True)
    restore.add_argument("--out", type=Path)
    proof = commands.add_parser("proof", help="Write an offline alphabet review")
    proof.add_argument("--out", required=True, type=Path)
    for sub in (diff, proof):
        sub.add_argument("before", type=Path)
        sub.add_argument("after", type=Path)
    for sub in (inspect, init, proof):
        sub.add_argument("--language", choices=sorted(PROFILES), action="append",
                         required=sub is proof, help="Alphabet to check. Repeatable")
    return cli, commands


def write_new(path, data):
    try:
        with path.open("xb") as f:
            f.write(data)
    except FileExistsError as exc:
        raise Problem("OUTPUT_EXISTS", path=str(path)) from exc


def initialize(args):
    root = args.project.parent.resolve()

    def relative(path):
        try:
            return path.resolve().relative_to(root).as_posix()
        except ValueError as exc:
            raise Problem("PATH_ESCAPE", path=str(path), root=str(root)) from exc

    targets = []
    for path in args.sources:
        suffix = path.suffix.lower()
        target = {"source": relative(path), "file": path.stem + suffix}
        if suffix in SOURCES:
            target["file"] = path.stem + ".ttf"
            if suffix != ".ufo" and not args.instance:
                target.update(variable=True, file=path.stem + "-VF.ttf")
        if args.instance:
            target.update(instance=args.instance, file=args.instance.replace(" ", "") + ".ttf")
        if args.keep_overlaps:
            target["keep_overlaps"] = True
        if args.web:
            target["web"] = args.web
        targets.append(target)
    project = {"version": 1, "targets": targets, "checks": {"languages": args.language or []}}
    if args.license:
        project["license"] = relative(args.license)
    if args.family:
        project["family"] = args.family
    fingerprints = inputs(root, validate(project))
    if args.pin:
        for target in targets:
            target["sha256"] = fingerprints[target["source"]]
    write_new(args.project, encode(project))
    return {"path": str(args.project), "project": project, "inputs": fingerprints}


def run(args, commands):
    if args.command == "describe":
        return {"beck": VERSION, "commands": list(commands.choices),
                "sources": sorted(SOURCES), "binaries": sorted(BINARIES),
                "languages": {key: value["name"] for key, value in PROFILES.items()},
                "example": {"version": 1, "targets": [{"source": "My.ttf", "file": "My.ttf"}]}}
    if args.command == "init":
        return initialize(args)
    if args.command == "inspect":
        return {"fonts": [audit(p, {"languages": args.language or []}, survey=True) for p in args.fonts]}
    if args.command == "restore":
        from .restore import restore
        try:
            result = restore(args.source, args.reference, args.chars, args.out)
        except ValueError as exc:
            raise Problem("RESTORE_INVALID", reason=str(exc)) from exc
        return {**result, "ok": not result["blockers"]}
    if args.command == "proof":
        from .proof import render
        if args.out.suffix.lower() != ".html":
            raise Problem("PROOF_PATH", hint="Use an .html destination")
        data = render(args.before, args.after, args.language).encode("utf8")
        write_new(args.out, data)
        return {"path": str(args.out), "sha256": digest(data)}
    if args.command == "compare":
        before, a = read(args.before)
        after, b = read(args.after)
        additions = args.expect_additions
        if additions is not None and (not additions or not additions.isprintable()
                                      or len(additions) != len(set(additions))):
            raise Problem("USAGE", reason="Provide distinct, printable characters")
        if (args.allow_additions or additions) and args.match not in (None, "mapped"):
            raise Problem("USAGE", reason="Additions require mapped comparison")
        return compare_artifacts(before, after, a, b, match=args.match or "mapped",
                                 allow_additions=args.allow_additions, expect_additions=additions)
    root = args.project.resolve().parent
    project, sha = load(args.project)
    fingerprints = inputs(root, project)
    base = {"inputs": fingerprints, "project_sha256": sha}
    if "widths" in project.get("glyphs", {}):
        from .glyphs import layer_widths
        reports = {name: layer_widths(root / name, project["glyphs"]["widths"])
                   for name in sorted({t["source"] for t in project["targets"]})}
        base["layers"] = reports
        if not all(item["ok"] for item in reports.values()):
            return {**base, "ok": False, "error": {"code": "SOURCE_WIDTHS"}}
    if args.command == "plan":
        return {**base, "files": [name for t in project["targets"] for name in filenames(t)],
                "project": project, "license_declared": "license" in project}
    if args.match and args.baseline is None:
        raise Problem("USAGE", reason="--match requires --baseline for a project")
    if args.command == "build":
        return {**base, **build(root, project, sha, fingerprints, args.out, args.baseline, args.match or "mapped")}
    return {**base, **check(root, project, args.artifacts, args.baseline, args.match or "mapped")}


def main(argv=None):
    try:
        cli, commands = parser()
        report = {"ok": True, "version": 1, **run(cli.parse_args(argv), commands)}
        data = encode(report)
    except (Problem, OSError, ValueError) as exc:
        error = exc.error if isinstance(exc, Problem) else {
            "code": "IO_ERROR" if isinstance(exc, OSError) else "INVALID_DATA", "reason": str(exc)}
        report = {"ok": False, "version": 1, "error": error}
        data = encode(report)
    sys.stdout.buffer.write(data)
    return 0 if report["ok"] else (2 if report.get("error", {}).get("code") == "USAGE" else 1)
