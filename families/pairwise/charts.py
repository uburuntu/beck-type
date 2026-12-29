"""Join new blind chart rows to existing feature descriptions by stable key."""
import json
from pathlib import Path

from toolkit.fonts import Fault
from . import extended


def attach(studies):
    trials = json.loads(Path(__file__).with_name("trials.json").read_text(encoding="utf8"))
    inherited = extended.catalog()["features"]
    for name, spec in studies.items():
        deck = trials[name]
        if set(deck["features"]) != set(spec["keys"]):
            raise Fault("STUDY_FEATURES", study=name)
        rows, features = [], {}
        for key in spec["keys"]:
            feature = {**inherited.get(key, {}), **deck["features"][key]}
            visits = feature.pop("visits")
            if len(visits) != 3 or any(len(v) != 4 or not all(v) for v in visits):
                raise Fault("STUDY_CHART", study=name, feature=key)
            features[key] = {k: feature[k] for k in ("glyph", "title", "options")}
            rows.append({"key": key, "visits": visits})
        spec.update(label="Adaptive · " + deck["label"], features=features, replay=deck["replay"],
                    fitting={"adaptive": True, "rounds": rows, "sample": deck["sample"],
                             "letters": " ".join(features[k]["glyph"] for k in spec["forms"])})
    return studies
