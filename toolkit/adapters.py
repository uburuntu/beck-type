"""Portable bindings from stable Boolean preferences to one pinned source.

Adapter and feature IDs match [A-Za-z][A-Za-z0-9_.-]*, e.g. inter, ss3,
inter10, reading and coding. Keep an ID's Boolean meaning stable across sources.
Choice bindings may enable a tag at either polarity or select one of two axis
coordinates or advance deltas (em). Fixed axes and contextual drawings are
source metadata. No file paths, executable code or reader text are required.
"""
from copy import deepcopy
import re
from pathlib import Path

from .fonts import Fault, pinned, sha256


def _require(valid, path):
    if not valid:
        raise Fault("ADAPTER_SPEC", path=path)


def _matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value)


def _number(value):
    # The range of signed 16.16 design coordinates also excludes NaN and infinities.
    return type(value) in (int, float) and -32768 <= value < 32768


def _validate(spec):
    required = {"version", "id", "sha256", "bindings"}
    _require(isinstance(spec, dict) and required <= spec.keys() <= required | {"axes", "contextual"}, "adapter")
    _require(type(spec["version"]) is int and spec["version"] == 1, "version")
    _require(_matches(spec["id"], r"[A-Za-z][A-Za-z0-9_.-]*"), "id")
    _require(_matches(spec["sha256"], r"[0-9a-f]{64}"), "sha256")
    _require(spec["bindings"], "bindings")
    axes = spec.get("axes", {})
    _require(isinstance(axes, dict), "axes")
    for tag, value in axes.items():
        _require(_matches(tag, r"[A-Za-z0-9]{4}") and _number(value), "axes")

    # Two controls must never silently write the same setting.
    owners = {("axis", tag): "axes" for tag in axes}
    for group in ("bindings", "contextual"):
        records = spec.get(group, {})
        _require(isinstance(records, dict), group)
        for key, record in records.items():
            _require(_matches(key, r"[A-Za-z][A-Za-z0-9_.-]*"), group)
            path = group + "." + key
            _require(isinstance(record, dict), path)
            if group == "contextual":
                _require(record.keys() == {"tag", "glyph"} and key not in spec["bindings"], path)
                kind = "tag"
            else:
                kind = record.get("kind")
                _require(type(record.get("default")) is bool, path + ".default")
                if kind == "tag":
                    fields = {"kind", "default", "tag", "active"}
                    _require(fields <= record.keys() <= fields | {"glyph"}, path)
                    _require(type(record["active"]) is bool, path + ".active")
                else:
                    _require(kind in ("axis", "advance"), path + ".kind")
                    fields = {"kind", "default", "values"}
                    _require(record.keys() == (fields | {"tag"} if kind == "axis" else fields), path)
                    values = record["values"]
                    _require(isinstance(values, list) and len(values) == 2 and
                             all(_number(v) for v in values) and values[0] != values[1], path + ".values")
            if "glyph" in record:
                _require(_matches(record["glyph"], r"[!-~]+"), path + ".glyph")
            if kind != "advance":
                _require(_matches(record["tag"], r"[A-Za-z0-9]{4}"), path + ".tag")
            slot = kind, record.get("tag")
            if slot in owners:
                raise Fault("ADAPTER_CONFLICT", first=owners[slot], second=path)
            owners[slot] = path


class SourceAdapter:
    """Keep a private, validated snapshot. Public dictionaries are caller-owned."""

    def __init__(self, spec):
        _validate(spec)
        self._spec = deepcopy(spec)

    @classmethod
    def from_dict(cls, spec):
        return cls(spec)

    def to_dict(self):
        return deepcopy(self._spec)

    @property
    def id(self):
        return self._spec["id"]

    @property
    def sha256(self):
        return self._spec["sha256"]

    @property
    def bindings(self):
        return deepcopy(self._spec["bindings"])

    @property
    def contextual(self):
        return deepcopy(self._spec.get("contextual", {}))

    @property
    def defaults(self):
        return {key: b["default"] for key, b in self._spec["bindings"].items()}

    def check_source(self, source):
        """Verify input bytes or a host-selected path against the declared digest."""
        if not isinstance(source, bytes):
            return pinned(Path(source), self.sha256)
        digest = sha256(source)
        if digest != self.sha256:
            raise Fault("SOURCE_CHANGED", expected=self.sha256, actual=digest)
        return source

    def _check(self, choices):
        bindings = self._spec["bindings"]
        if not isinstance(choices, dict) or choices.keys() != bindings.keys():
            raise Fault("CHOICES", expected=list(bindings))
        for key in bindings:
            if type(choices[key]) is not bool:
                raise Fault("EXPECTED_BOOLEAN", path="choices." + key)

    def settings(self, choices):
        self._check(choices)
        result = {"tags": {}, "axes": dict(self._spec.get("axes", {})), "advance": 0}
        for key, binding in self._spec["bindings"].items():
            value = choices[key]
            if binding["kind"] == "tag":
                result["tags"][binding["tag"]] = value == binding["active"]
            elif binding["kind"] == "axis":
                result["axes"][binding["tag"]] = binding["values"][value]
            else:
                result["advance"] = binding["values"][value]
        return result

    def resolve(self, choices):
        return self.settings(choices)["tags"]

    def migrate(self, choices, target):
        """Preview a lossless conversion. Only omitted source defaults may disappear."""
        self._check(choices)
        if not isinstance(target, SourceAdapter):
            raise Fault("ADAPTER_TARGET")
        before, after = self.bindings, target.bindings
        preserved = sorted(before.keys() & after.keys())
        missing = before.keys() - after.keys()
        unsupported = sorted(k for k in missing if choices[k] != before[k]["default"])
        compatible = bool(preserved) and not unsupported
        left, right = self.contextual, target.contextual
        return {
            "source": self.id, "target": target.id, "compatible": compatible,
            "preserved": preserved,
            "defaults": {k: b["default"] for k, b in after.items() if k not in before},
            "dropped": sorted(missing.difference(unsupported)), "unsupported": unsupported,
            "changes": {k: {"before": before[k], "after": after[k]}
                        for k in preserved if before[k] != after[k]},
            "contextual": {k: {"before": left.get(k), "after": right.get(k)}
                           for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)},
            "choices": {k: choices.get(k, b["default"]) for k, b in after.items()} if compatible else None,
        }
