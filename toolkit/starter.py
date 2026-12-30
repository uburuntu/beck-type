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

    def _binding(self):
        return {"source_sha256": self.source["sha256"],
                **{key: self.catalog[key] for key in ("character", "tag", "glyph")}}

    def schema(self):
        common = {"family": {"const": self.id},
                  "alternate": {"type": "boolean", "title": self.catalog["label"]}}
        versions = []
        for version in (1, 2):
            fields = {"version": {"type": "integer", "const": version}, **common}
            if version == 2:
                fields["binding"] = {"const": self._binding()}
            versions.append({"type": "object", "additionalProperties": False,
                             "required": list(fields), "properties": fields})
        return {"$schema": "https://json-schema.org/draft/2020-12/schema",
                "title": self.name, "oneOf": versions}

    def _description(self):
        return {"family": self.name, "source": self.source, "feature": self.catalog}

    def inspect(self):
        return {**self._description(), "choices": choices()}

    def plan(self, profile):
        variants = self.schema()["oneOf"]
        if not isinstance(profile, dict) or "version" not in profile:
            raise Fault("PROFILE_SHAPE", required=variants[0]["required"])
        version = profile["version"]
        if type(version) is not int or version not in (1, 2):
            raise Fault("PROFILE_VERSION", supported=[1, 2])
        required = variants[version - 1]["required"]
        if set(profile) != set(required):
            raise Fault("PROFILE_SHAPE", required=required)
        if profile["family"] != self.id:
            raise Fault("PROFILE_FAMILY", expected=self.id)
        if type(profile["alternate"]) is not bool:
            raise Fault("EXPECTED_BOOLEAN", path="alternate")
        binding = self._binding()
        if version == 2 and profile["binding"] != binding:
            raise Fault("PROFILE_BINDING", family=self.id, expected=binding,
                        hint="Restore the catalog and source for this profile or save a new choice from the proof.")
        # v1 follows the editable project. Persist only pinned, canonical v2 selections.
        saved = {"version": 2, "family": self.id, "alternate": profile["alternate"], "binding": binding}
        family = self.name + (" B" if profile["alternate"] else " A")
        stem = family.replace(" ", "")
        return {**self._description(), "install_name": family, "profile": saved,
                "outputs": [stem + suffix for suffix in ("-Regular.ttf", "-Regular.woff2", ".json", "-OFL.txt")]}

    def _compile(self, plan):
        raw, license_data = source_files(self.root, self.source)
        font = read_font(raw)
        source = hb.Font(hb.Face(raw))
        feature = self.catalog
        char, tag, glyph = feature["character"], feature["tag"], feature["glyph"]
        if glyph not in font.getGlyphOrder():
            raise Fault("UNKNOWN_GLYPH", family=self.id, glyph=glyph)
        # Prove the binding on the character alone. Enabling a whole set such as ss01
        # on the passage would also change accented siblings that the export preserves.
        gid = font.getGlyphID(glyph)
        check_substitution(source, char, tag, {0: gid}, case="character", cell=600)
        alternate = plan["profile"]["alternate"]
        cases = {}
        for key in ("positive", "control", "sample", "proof"):
            text = feature[key]
            original = shape(source, text)
            if len(original) != len(text):
                raise Fault("GLYPH_COUNT", case=key, expected=len(text), actual=len(original))
            expected = []
            for i, item in enumerate(original):
                if not item[0]:
                    raise Fault("COVERAGE", case=key, index=i, character=text[i])
                if item[1:] != (i, 600, 0, 0, 0):
                    raise Fault("SUBSTITUTION", case=key, index=i, actual=item, cell=600)
                expected.append((gid, *item[1:]) if alternate and text[i] == char else item)
            cases[key] = text, expected

        if alternate:
            for table in font["cmap"].tables:
                if table.isUnicode() and ord(char) in table.cmap:
                    table.cmap[ord(char)] = glyph
        if "DSIG" in font:
            del font["DSIG"]
        name = plan["install_name"]
        rename_static(font, family=name, style="Regular", version="0.100",
                      description=f"Based on {self.source['name']}. U+{ord(char):04X} uses "
                                  + (f"{glyph} from {tag}." if alternate else "the original drawing."),
                      license_text=license_data.decode("utf8").replace("\r\n", "\n"))

        def verify(data):
            decoded = read_font(data)
            if decoded["name"].getBestFamilyName() != name:
                raise Fault("STYLE_METADATA", expected=name)
            actual = hb.Font(hb.Face(data))
            for key, (text, expected) in cases.items():
                if shape(actual, text) != expected:
                    raise Fault("SHAPE_MISMATCH", family=name, case=key, text=text)

        ttf = as_bytes(font)
        verify(ttf)
        settings = (json.dumps(plan["profile"], indent=2, sort_keys=True) + "\n").encode()
        return ttf, woff2(ttf, verify), settings, license_data

    def release_recipe(self, profile):
        saved = self.plan(profile)["profile"]
        cat = self.catalog
        key = f"u{ord(cat['character']):04X}.{cat['tag']}"
        drawing = cat["glyph"] if saved["alternate"] else "original"
        selected = saved["alternate"]
        source = dict(self.source)
        source["path"] = source.pop("font")
        return {"profile": saved,
                "adapter": {"id": self.id, "version": 1, "sha256": source["sha256"],
                            "bindings": {key: {"kind": "tag", "default": False, "active": True,
                                               "tag": cat["tag"], "glyph": cat["glyph"]}}},
                "features": [{"id": key, "title": cat["label"],
                              "value": "Alternate" if selected else "Original",
                              "detail": f"{cat['character']} → {drawing} (source {cat['tag']})",
                              "sample": cat["positive"], "control": cat["control"], "settings": {}}],
                "sources": [source]}

    def build(self, profile, out):
        plan = self.plan(profile)
        artifacts = self._compile(plan)
        return {"family": plan["install_name"],
                "files": [out.add(name, data) for name, data in zip(plan["outputs"], artifacts, strict=True)]}

    def release_comparison(self, profile, built):
        """Use the selected release bytes and compile just the other side."""
        from .outputs import Outputs, Specimen

        page = Specimen(Outputs("."), self, False)
        self._variants(page, profile, built)
        return page.outputs.files[page.path]

    def matrix(self, page=None):
        example = json.loads((self.folder / "example.json").read_bytes())
        return self._variants(page, self.plan(example)["profile"])

    def _variants(self, page, default, built=None):
        report = {"fonts": 2, "cases_per_format": 4, "feature": self.catalog["tag"]}
        bank = []
        for flag in (False, True):
            plan = self.plan({"version": 1, "family": self.id, "alternate": flag})
            if built is not None and flag == default["alternate"]:
                ttf, _, profile, license_data = (built.files[Path(k)] for k in plan["outputs"])
            else:
                ttf, _, profile, license_data = self._compile(plan)
            if page:
                filename, _, settings, _ = plan["outputs"]
                bank.append({"name": plan["install_name"], "font": page.asset("fonts/" + filename, ttf),
                             "filename": filename, "profile": profile.decode(), "settings": settings})
        if page:
            if page.site:
                page.outputs.add(page.path.parent / "fonts" / "OFL.txt", license_data)
            payload = {**self._description(), "selected": int(default["alternate"]),
                       "bank": bank, "license": license_data.decode("utf8")}
            report["specimen"] = page.render(self.folder / "lab.html", payload,
                                              parts=("templates/starter.css", "templates/starter.js"))
        return report
