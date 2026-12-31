"""Serialize isolated, pre-checked mark-to-base placements with FontTools."""

from collections import defaultdict
from io import BytesIO
import json
import sys

from fontTools.otlLib.builder import buildAnchor, buildLookup, buildMarkBasePosSubtable
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otTraverse import dfs_base_table
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER


def languages(table, script_tag):
    scripts = table.ScriptList.ScriptRecord
    script = next(s.Script for s in scripts if s.ScriptTag == script_tag)
    if not script.DefaultLangSys:
        default = script.DefaultLangSys = ot.LangSys()
        default.LookupOrder = None
        default.ReqFeatureIndex = 0xFFFF
        default.FeatureIndex = []
    yield script.DefaultLangSys
    for lang in script.LangSysRecord:
        yield lang.LangSys


def attach(font, plans):
    table = font["GPOS"].table
    if getattr(table, "FeatureVariations", None):
        raise ValueError("Expected a static feature list")
    names = font.getBestCmap()
    ids = font.getReverseGlyphMap()
    lookups = table.LookupList.Lookup
    features = table.FeatureList.FeatureRecord
    # Place individual marks first. Existing stack corrections (mkmk)
    # must run later so these repairs do not collapse a pair of accents.
    shift = len(plans)
    for record in features:
        record.Feature.LookupListIndex = [i + shift for i in record.Feature.LookupListIndex]
    for path in dfs_base_table(table.LookupList):
        record = path[-1].value
        if isinstance(record, ot.PosLookupRecord):
            record.LookupListIndex += shift

    # Never add another base to a class that includes unrelated marks.
    # Every subtable has one mark glyph and exactly the requested bases.
    for new_id, (script, anchors) in enumerate(plans.items()):
        groups = defaultdict(dict)
        for a in anchors:
            groups[(a["mark"], *a["origin"])][names[ord(a["base"])]] = {0: buildAnchor(*a["at"])}
        subtables = [
            buildMarkBasePosSubtable({names[ord(mark)]: (0, buildAnchor(x, y))}, bases, ids)
            for (mark, x, y), bases in groups.items()
        ]
        lookups.insert(new_id, buildLookup(subtables))
        # A feature record can be shared with scripts outside this edit.
        # Give only the selected script a copy retaining all prior lookups.
        assigned = {}
        for lang in languages(table, script):
            keys = lang.FeatureIndex
            existing = tuple(i for i in keys if features[i].FeatureTag == "mark")
            if existing not in assigned:
                ids_for_mark = [n for i in existing for n in features[i].Feature.LookupListIndex]
                record = ot.FeatureRecord()
                record.FeatureTag = "mark"
                record.Feature = ot.Feature()
                record.Feature.FeatureParams = None
                record.Feature.LookupListIndex = [new_id] + ids_for_mark
                record.Feature.LookupCount = len(ids_for_mark) + 1
                assigned[existing] = len(features)
                features.append(record)
            lang.FeatureIndex = [i for i in keys if i not in existing] + [assigned[existing]]
    table.LookupList.LookupCount = len(lookups)
    table.FeatureList.FeatureCount = len(features)
    order = sorted(range(len(features)), key=lambda i: features[i].FeatureTag)
    index = {old: new for new, old in enumerate(order)}
    table.FeatureList.FeatureRecord = [features[i] for i in order]
    for script in table.ScriptList.ScriptRecord:
        systems = [script.Script.DefaultLangSys] + [s.LangSys for s in script.Script.LangSysRecord]
        for system in filter(None, systems):
            if system.ReqFeatureIndex != 0xFFFF:
                system.ReqFeatureIndex = index[system.ReqFeatureIndex]
            system.FeatureIndex = sorted(index[i] for i in system.FeatureIndex)
            system.FeatureCount = len(system.FeatureIndex)


plans = json.loads(sys.stdin.buffer.readline())
font = TTFont(BytesIO(sys.stdin.buffer.read()), recalcTimestamp=False)
font.cfg[USE_HARFBUZZ_REPACKER] = False
attach(font, plans)
font.save(sys.stdout.buffer)
