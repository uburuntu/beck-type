"""Compose independent cell features. Only trusted code supplies installers."""
from dataclasses import dataclass
from typing import Callable

from .compatibility import preflight
from .fonts import Fault, read_font
from .opentype import default_lookups


@dataclass(frozen=True)
class Package:
    """A versioned set of contracts and a single installer for shared drawings."""
    version: int
    probes: dict
    install: Callable


class Mixer:
    def __init__(self, *packages, cell):
        self.packages = packages
        self.cell = cell
        self.probes = {}
        self.versions = {}
        for package in packages:
            if type(package.version) is not int or package.version < 1 or not package.probes:
                raise Fault("PACKAGE_CONTRACT")
            for key, probe in package.probes.items():
                if key in self.probes:
                    raise Fault("DUPLICATE_FEATURE", feature=key)
                self.probes[key] = probe
                self.versions[key] = package.version

    def resolve(self, requested):
        """Registration order governs the output, never the order of a recipe."""
        if not isinstance(requested, (tuple, list)):
            raise Fault("FEATURE_LIST", supported=list(self.probes))
        seen = set()
        for key in requested:
            if not isinstance(key, str) or key not in self.probes:
                raise Fault("UNKNOWN_FEATURE", requested=key, supported=list(self.probes))
            if key in seen:
                raise Fault("DUPLICATE_FEATURE", feature=key)
            seen.add(key)
        selected = {}
        tags = {}
        for key, probe in self.probes.items():
            if key in seen:
                tag = probe[0]
                if tag in tags:
                    raise Fault("TAG_CONFLICT", tag=tag, features=[tags[tag], key])
                tags[tag] = key
                selected[key] = probe
        return selected

    def compose(self, source, requested, *, defaults=False):
        """Build on a private copy. Use defaults to alias the installed sets to calt."""
        selected = self.resolve(requested)
        font = read_font(source)
        if "fvar" in font:
            raise Fault("STATIC_SOURCE_REQUIRED")
        if not selected:
            return font
        report = preflight(font, selected)
        for key, item in report["features"].items():
            if item["cell"] != self.cell:
                raise Fault("FEATURE_CELL", feature=key, expected=self.cell, actual=item["cell"])
            if item["dlig_changes"]:
                raise Fault("FEATURE_INTERACTION", feature=key, tag="dlig", inputs=item["dlig_changes"])
        records = font["GSUB"].table.FeatureList.FeatureRecord
        if defaults and any(r.FeatureTag == "calt" for r in records):
            raise Fault("OCCUPIED_DEFAULT", tag="calt", features=list(selected))
        for package in self.packages:
            keys = tuple(k for k in package.probes if k in selected)
            if not keys:
                continue
            before = {r.FeatureTag for r in records}
            try:
                package.install(font, keys)
            except ValueError as exc:
                raise Fault("FEATURE_INSTALL", features=list(keys), detail=str(exc)) from exc
            expected = {selected[k][0] for k in keys}
            added = {r.FeatureTag for r in records} - before
            if added != expected:
                raise Fault("FEATURE_TAGS", features=list(keys), expected=sorted(expected), actual=sorted(added))
        if defaults:
            default_lookups(font, [probe[0] for probe in selected.values()])
        return font
