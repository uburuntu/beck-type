"""Shared adapter for one alternate glyph in a pinned, static monospaced source."""
import json
from pathlib import Path
import re

import uharfbuzz as hb

from .fonts import (Fault, as_bytes, check_substitution, pinned, read_font, rename_static,
                    shape, woff2)


def source_spec(root):
    """Only the pinned Regular cut is supported by the one-character starter."""
    path = root / "vendor/plexmono/source.json"
    data = json.loads(path.read_text(encoding="utf8"))
    try:
        regular, license_spec = data["styles"]["Regular"], data["license"]
        if regular["file"] != "IBMPlexMono-Regular.ttf" or license_spec["file"] != "OFL.txt":
            raise Fault("SOURCE_METADATA", path=str(path))
        return {"name": data["upstream"], "url": data["source"],
                "font": "vendor/plexmono/" + regular["file"], "sha256": regular["sha256"],
                "license": "vendor/plexmono/OFL.txt", "license_sha256": license_spec["sha256"]}
    except (KeyError, TypeError) as exc:
        raise Fault("SOURCE_METADATA", path=str(path)) from exc


def source_files(root, spec):
    return (pinned(root / spec["font"], spec["sha256"]),
            pinned(root / spec["license"], spec["license_sha256"]))


def choices():
    """Reviewed one-character mappings and editable examples for the pinned source."""
    return json.loads(Path(__file__).with_name("starters.json").read_bytes())


class Starter:
    """Bind the CLI contract to the editable catalog and proof in a family package."""

    def __init__(self, module_file):
        self.folder = Path(module_file).resolve().parent
        self.root = self.folder.parents[1]
        self.source = source_spec(self.root)
        manifest = json.loads((self.folder / "family.json").read_text(encoding="utf8"))
        self.id = self.folder.name
        self.name = manifest.get("name") if isinstance(manifest, dict) else None
        if (not isinstance(self.name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]{0,40}", self.name)
                or "plex" in self.name.lower().split() or manifest.get("id") != self.id):
            raise Fault("FAMILY_METADATA", family=self.id)
        try:
            cat = json.loads((self.folder / "catalog.json").read_text(encoding="utf8"))
        except json.JSONDecodeError as exc:
            raise Fault("STARTER_CATALOG", family=self.id, path=f"families/{self.id}/catalog.json",
                        line=exc.lineno, column=exc.colno, detail=exc.msg) from exc
        required = {"tag", "character", "glyph", "label", "proof", "positive", "control", "sample"}
        if (not isinstance(cat, dict) or set(cat) != required
                or any(not isinstance(v, str) or not v.strip() for v in cat.values())
                or not re.fullmatch("[a-z0-9]{4}", cat["tag"]) or len(cat["character"]) != 1):
            raise Fault("STARTER_CATALOG", family=self.id, required=sorted(required))
        for field in ("proof", "positive", "control", "sample"):
            if (cat["character"] in cat[field]) != (field != "control"):
                action = "Remove" if field == "control" else "Include"
                raise Fault("FEATURE_FIXTURE", family=self.id, case=field, character=cat["character"],
                            path=f"families/{self.id}/catalog.json",
                            hint=f"{action} {cat['character']!r} {'from' if field == 'control' else 'in'} {field}.")
        self.catalog = cat

    def schema(self):
        return {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": self.name, "type": "object", "additionalProperties": False,
            "required": ["version", "family", "alternate"],
            "properties": {
                "version": {"type": "integer", "const": 1},
                "family": {"const": self.id},
                "alternate": {"type": "boolean", "title": self.catalog["label"]},
            },
        }

    def _description(self):
        return {"family": self.name, "source": self.source, "feature": self.catalog}

    def inspect(self):
        return {**self._description(), "choices": choices()}

    def plan(self, profile):
        required = self.schema()["required"]
        if not isinstance(profile, dict) or set(profile) != set(required):
            raise Fault("PROFILE_SHAPE", required=required)
        if type(profile["version"]) is not int or profile["version"] != 1:
            raise Fault("PROFILE_VERSION", expected=1)
        if profile["family"] != self.id:
            raise Fault("PROFILE_FAMILY", expected=self.id)
        if type(profile["alternate"]) is not bool:
            raise Fault("EXPECTED_BOOLEAN", path="alternate")
        family = self.name + (" B" if profile["alternate"] else " A")
        stem = family.replace(" ", "")
        return {**self._description(), "install_name": family, "profile": profile,
                "outputs": [stem + suffix for suffix in ("-Regular.ttf", "-Regular.woff2", ".json", "-OFL.txt")]}

    def _compile(self, plan):
        raw, license_data = source_files(self.root, self.source)
        font = read_font(raw)
        source = hb.Font(hb.Face(raw))
        feature = self.catalog
        char, tag, glyph = feature["character"], feature["tag"], feature["glyph"]
        if glyph not in font.getGlyphOrder():
            raise Fault("UNKNOWN_GLYPH", family=self.id, glyph=glyph)
        cases = {key: feature[key] for key in ("positive", "control", "sample", "proof")}
        for key, text in cases.items():
            expected = {i: font.getGlyphID(glyph) for i, c in enumerate(text) if c == char}
            check_substitution(source, text, tag, expected, case=key, cell=600)

        alternate = plan["profile"]["alternate"]
        if alternate:
            for table in font["cmap"].tables:
                if table.isUnicode() and ord(char) in table.cmap:
                    table.cmap[ord(char)] = glyph
        if "DSIG" in font:
            del font["DSIG"]
        name = plan["install_name"]
        rename_static(font, family=name, style="Regular", version="0.100",
                      description=f"Based on {self.source['name']}. {tag} alternate by default: {alternate}.",
                      license_text=license_data.decode("utf8").replace("\r\n", "\n"))

        def verify(data):
            decoded = read_font(data)
            if decoded["name"].getBestFamilyName() != name:
                raise Fault("STYLE_METADATA", expected=name)
            actual = hb.Font(hb.Face(data))
            for key, text in cases.items():
                if shape(actual, text) != shape(source, text, {tag: alternate}):
                    raise Fault("SHAPE_MISMATCH", family=name, case=key, text=text)

        ttf = as_bytes(font)
        verify(ttf)
        settings = (json.dumps(plan["profile"], indent=2, sort_keys=True) + "\n").encode()
        return ttf, woff2(ttf, verify), settings, license_data

    def release_recipe(self, profile):
        self.plan(profile)
        cat = self.catalog
        selected = profile["alternate"]
        source = dict(self.source)
        source["path"] = source.pop("font")
        return {"profile": {"version": 1, "family": self.id, "alternate": selected},
                "adapter": {"id": self.id, "version": 1, "sha256": source["sha256"],
                            "bindings": {"alternate": {"kind": "tag", "default": False, "active": True,
                                                       "tag": cat["tag"], "glyph": cat["glyph"]}}},
                "features": [{"id": "alternate", "title": cat["label"],
                              "value": "Alternate" if selected else "Original",
                              "detail": cat["tag"] + (" on" if selected else " off"),
                              "sample": cat["positive"], "control": cat["control"], "settings": {}}],
                "sources": [source]}

    def build(self, profile, out):
        plan = self.plan(profile)
        artifacts = self._compile(plan)
        return {"family": plan["install_name"],
                "files": [out.add(name, data) for name, data in zip(plan["outputs"], artifacts, strict=True)]}

    def matrix(self, page=None):
        report = {"fonts": 2, "cases_per_format": 4, "feature": self.catalog["tag"]}
        bank = []
        for flag in (False, True):
            plan = self.plan({"version": 1, "family": self.id, "alternate": flag})
            ttf, _, profile, license_data = self._compile(plan)
            if page:
                filename, _, settings, _ = plan["outputs"]
                bank.append({"name": plan["install_name"], "font": page.asset("fonts/" + filename, ttf),
                             "filename": filename, "profile": profile.decode(), "settings": settings})
        if page:
            if page.site:
                page.outputs.add(page.path.parent / "fonts" / "OFL.txt", license_data)
            payload = {**self._description(), "bank": bank, "license": license_data.decode("utf8")}
            report["specimen"] = page.render(self.folder / "lab.html", payload,
                                              parts=("templates/starter.css", "templates/starter.js"))
        return report
