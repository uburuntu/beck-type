"""Reusable build and proof pipeline for static styles with opt-in features."""
from pathlib import Path
import json

import uharfbuzz as hb
from fontTools.varLib.instancer import instantiateVariableFont

from .fonts import Fault, ROOT, as_bytes, pinned, read_font, rename_static, sha256, woff2
from .compatibility import preflight
from .diff import diff_fonts
from .outputs import Outputs, archive


class StaticFamily:
    """Keep source pins, output formats and naming separate from the feature code."""

    def __init__(self, module_file, *, source, feature, description, install, verify, template=None, probes=None,
                 parts=(), ink="blue"):
        self.folder = Path(module_file).resolve().parent
        self.parts = tuple(parts)
        self.ink = ink
        self.template = Path(template) if template else self.folder / "lab.html"
        self.id = self.folder.name
        self.vendor = ROOT / "vendor" / source
        pins = json.loads((self.vendor / "source.json").read_text(encoding="utf8"))
        catalog = json.loads((self.folder / "catalog.json").read_text(encoding="utf8"))
        if set(pins) & set(catalog):
            raise Fault("SOURCE_OVERRIDE", family=self.id, fields=sorted(set(pins) & set(catalog)))
        self.catalog = {**catalog, **pins}
        self.name = catalog["family"]
        self.stem = self.name.replace(" ", "")
        self.styles = pins["styles"]
        self.feature = feature
        self.probes = probes
        self.description = description
        self.install = install
        self.verify = verify

    def schema(self):
        return {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": self.name, "type": "object", "additionalProperties": False,
            "required": ["version", "family", "styles"],
            "properties": {
                "version": {"type": "integer", "const": 1},
                "family": {"const": self.id},
                "styles": {"type": "array", "items": {"enum": list(self.styles)},
                           "minItems": 1, "uniqueItems": True},
            },
        }

    def inspect(self):
        return {**self.catalog, "feature": self.feature}

    def plan(self, profile):
        required = self.schema()["required"]
        if not isinstance(profile, dict) or set(profile) != set(required):
            raise Fault("PROFILE_SHAPE", required=required)
        if type(profile["version"]) is not int or profile["version"] != 1:
            raise Fault("PROFILE_VERSION", expected=1)
        if profile["family"] != self.id:
            raise Fault("PROFILE_FAMILY", expected=self.id)
        requested = profile["styles"]
        if (not isinstance(requested, list) or not requested
                or any(not isinstance(s, str) or s not in self.styles for s in requested)
                or len(set(requested)) != len(requested)):
            raise Fault("STYLES", supported=list(self.styles))
        styles = {s: spec for s, spec in self.styles.items() if s in requested}
        return {"family": self.name, "styles": styles, "feature": self.feature,
                "outputs": [f"{self.stem}-{s}.{ext}" for s in styles for ext in ("ttf", "woff2")]
                           + [self.stem + "-OFL.txt", self.stem + ".zip"]}

    def release_recipe(self, profile):
        """Use the reviewed comparison examples and preserve the source style order."""
        styles = self.plan(profile)["styles"]
        pins = self.catalog
        license = pins["license"]
        base = self.vendor.relative_to(ROOT)
        sources = []
        for spec in styles.values():
            path = (base / spec["file"]).as_posix()
            if not any(source["path"] == path for source in sources):
                sources.append({"path": path, "sha256": spec["sha256"], "name": pins["upstream"],
                                "url": pins["source"], "license": (base / license["file"]).as_posix(),
                                "license_sha256": license["sha256"]})
        contracts = {key: value[0] for key, value in (self.probes or {}).items()}
        if not contracts:
            contracts = {self.id: self.feature["tag"]}
        conflicts = {tag: False for tag in self.feature.get("conflicts", [])}
        features = []
        for key, tag in contracts.items():
            case = pins["comparisons"][tag]
            features.append({"id": key, "title": case["label"], "value": "Opt-in",
                             "detail": ", ".join([tag + " on", *(t + " off" for t in conflicts)]),
                             "sample": case["lines"][0], "control": case["lines"][-1],
                             "settings": {tag: True, **conflicts}})
        return {"profile": {"version": 1, "family": self.id, "styles": list(styles)},
                "adapter": {"id": self.id, "version": 1, "styles": styles, "contracts": contracts,
                            "feature": self.feature},
                "sources": sources, "features": features, "ink": self.ink}

    def _check(self, data, style, source, reference):
        font = read_font(data)
        if (font["name"].getBestFamilyName() != self.name
                or font["name"].getBestSubFamilyName() != style
                or font["OS/2"].usWeightClass != self.styles[style]["weight"]
                or font["post"].isFixedPitch != source["post"].isFixedPitch):
            raise Fault("STYLE_METADATA", family=self.id, style=style)
        if font.getBestCmap() != source.getBestCmap():
            raise Fault("DEFAULT_CMAP", family=self.id, style=style)
        return self.verify(font, hb.Font(hb.Face(data)), style, reference)

    def source_bytes(self, style):
        """Read a pinned static source or freeze all axes of a variable source."""
        spec = self.styles[style]
        raw = pinned(self.vendor / spec["file"], spec["sha256"])
        font = read_font(raw)
        if "fvar" not in font and "axes" not in spec:
            return raw
        coordinates = spec.get("axes")
        limits = {a.axisTag: (a.minValue, a.maxValue) for a in font["fvar"].axes} if "fvar" in font else {}
        if (not limits or not isinstance(coordinates, dict) or coordinates.keys() != limits.keys()
                or any(type(coordinates[tag]) not in (int, float) or not low <= coordinates[tag] <= high
                       for tag, (low, high) in limits.items())):
            raise Fault("SOURCE_AXES", style=style, expected=limits, actual=coordinates)
        # Updating names sets the correct style-linking bits before the derived family is renamed.
        return as_bytes(instantiateVariableFont(font, coordinates, inplace=True, updateFontNames=True))

    def compile_styles(self, styles):
        license_spec = self.catalog["license"]
        license_data = pinned(self.vendor / license_spec["file"], license_spec["sha256"])
        files = {"OFL.txt": license_data, "USAGE.txt": (self.folder / "USAGE.txt").read_bytes()}
        checks = {}
        for style in styles:
            original = self.source_bytes(style)
            source = read_font(original)
            reference = hb.Font(hb.Face(original))
            font = read_font(original)
            if self.probes:
                results = preflight(source, self.probes)["features"]
                tags = set(self.feature.get("tags", {}).values()) or {self.feature["tag"]}
                if {item["tag"] for item in results.values()} != tags:
                    raise Fault("FEATURE_TAGS", expected=sorted(tags), actual=sorted(
                        item["tag"] for item in results.values()))
                for key, item in results.items():
                    if item["cell"] != self.feature["cell"]:
                        raise Fault("FEATURE_CELL", feature=key, style=style,
                                    expected=self.feature["cell"], actual=item["cell"])
                    if item["dlig_changes"] and "dlig" not in self.feature.get("conflicts", []):
                        raise Fault("UNDECLARED_CONFLICT", feature=key, style=style, tag="dlig")
            if "DSIG" in font:
                del font["DSIG"]
            self.install(font)
            rename_static(font, family=self.name, style=style, version=self.catalog["version"],
                          description=self.description, license_text=license_data.decode().replace("\r\n", "\n"))
            raw = as_bytes(font)
            checks[style] = self._check(raw, style, source, reference)
            files[f"{self.stem}-{style}.ttf"] = raw
            files[f"{self.stem}-{style}.woff2"] = woff2(raw, lambda data: self._check(data, style, source, reference))
        manifest = {"family": self.name, "version": self.catalog["version"], "feature": self.feature,
                    "sources": {s: self.styles[s] for s in styles}, "checks_per_format": checks,
                    "sha256": {k: sha256(v) for k, v in files.items()}}
        manifest["upstream"] = {"role": "base", "name": self.catalog["upstream"],
                                "url": self.catalog["source"], "license": license_spec}
        if self.probes:
            manifest["contracts"] = {key: spec[0] for key, spec in self.probes.items()}
        files["manifest.json"] = json.dumps(manifest, indent=2).encode()
        return files, checks

    def build(self, profile, out):
        report = self.plan(profile)
        files, checks = self.compile_styles(report["styles"])
        artifacts = {key: data for key, data in files.items() if key.endswith((".ttf", ".woff2"))}
        artifacts[self.stem + "-OFL.txt"] = files["OFL.txt"]
        artifacts[self.stem + ".zip"] = archive(files)
        return {"feature": self.feature, "checks_per_format": checks,
                "files": [out.add(key, data) for key, data in artifacts.items()]}

    def comparisons(self, files, page):
        """Verify curated feature samples. Only these public fixtures enter the site."""
        proofs = {}
        for tag, spec in self.catalog.get("comparisons", {}).items():
            raw = files[f"{self.stem}-{spec.get('style', 'Regular')}.ttf"]
            staged = Outputs(".")
            report = diff_fonts(raw, raw, staged, feature=tag, text="\n".join(spec["lines"]))
            summary = report["summary"]
            if (not report["after"]["feature_present"] or not spec["changes"]
                    or summary["changed_clusters"] != spec["changes"] or summary["position_changes"]
                    or summary["missing_before"] or summary["missing_after"]):
                raise Fault("FEATURE_PROOF", family=self.id, feature=tag,
                            expected_changes=spec["changes"], actual=summary)
            proofs[tag] = summary["changed_clusters"]
            if page and page.site:
                for path, data in staged.files.items():
                    page.outputs.add(page.path.parent / "proofs" / (tag + path.suffix), data)
        return proofs

    def matrix(self, page=None):
        files, checks = self.compile_styles(self.styles)
        report = {"fonts": len(self.styles), "feature": self.feature.get("tag", self.feature),
                  "checks_per_format": checks}
        report["proofs"] = self.comparisons(files, page)
        if page:
            bank = {s: page.asset(f"fonts/{self.stem}-{s}.ttf", files[f"{self.stem}-{s}.ttf"])
                    for s in self.styles}
            package = page.asset(self.stem + ".zip", archive(files))
            if page.site:
                page.outputs.add(page.path.parent / "fonts" / "OFL.txt", files["OFL.txt"])
            payload = {"catalog": self.inspect(), "bank": bank, "package": package,
                       "license": files["OFL.txt"].decode()}
            report["specimen"] = page.render(self.template, payload, parts=("static.js", *self.parts))
        return report
