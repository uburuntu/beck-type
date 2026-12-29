"""Append named, one-to-one contextual substitutions to a static OpenType source."""
from bisect import bisect_left, insort
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fontTools.otlLib.builder import (
    ChainContextSubstBuilder, ChainContextualRule, SingleSubstBuilder,
)
from fontTools.ttLib.tables import otTables as ot


@dataclass(frozen=True)
class CellRule:
    """One input-to-output mapping per cell, with optional context on either side.

    Inputs and context use glyph names. An ignore rule matches without writing.
    The first matching rule in each pass wins.
    """
    cells: Sequence[Mapping[str, str]]
    before: Sequence[Sequence[str]] = ()
    after: Sequence[Sequence[str]] = ()
    ignore: bool = False


def _register(font, tag, label, indices):
    gsub = font["GSUB"].table
    params = None
    if label is not None:
        params = ot.FeatureParamsStylisticSet()
        params.Version = 0
        params.UINameID = font["name"].addName(label, platforms=((3, 1, 1033),))
    record = ot.FeatureRecord()
    record.FeatureTag = tag
    record.Feature = ot.Feature()
    record.Feature.FeatureParams = params
    record.Feature.LookupListIndex = indices
    record.Feature.LookupCount = len(indices)

    records = gsub.FeatureList.FeatureRecord
    index = bisect_left([r.FeatureTag for r in records], tag)
    records.insert(index, record)
    gsub.FeatureList.FeatureCount = len(records)
    # Insertion shifts references even for scripts with distinct feature lists.
    seen = set()
    for script in gsub.ScriptList.ScriptRecord:
        systems = [script.Script.DefaultLangSys]
        systems.extend(r.LangSys for r in script.Script.LangSysRecord)
        for system in systems:
            if system is None or id(system) in seen:
                continue
            seen.add(id(system))
            system.FeatureIndex = [i + (i >= index) for i in system.FeatureIndex]
            if index <= system.ReqFeatureIndex < 0xFFFF:
                system.ReqFeatureIndex += 1
            insort(system.FeatureIndex, index)
            system.FeatureCount = len(system.FeatureIndex)


def add_cell_feature(font, tag, label, *passes):
    """Install ordered passes of CellRule objects in an existing GSUB table.

    Only contextual lookups are active at top level. Their nested single
    substitutions share tables, preserving clusters even in long tokens.
    """
    gsub = font["GSUB"].table
    if (tag not in {f"ss{i:02}" for i in range(1, 21)} or not passes
            or any(r.FeatureTag == tag for r in gsub.FeatureList.FeatureRecord)
            or getattr(gsub, "FeatureVariations", None)):
        raise ValueError(f"Expected a free stylistic set on a static source: {tag}")
    lookups = gsub.LookupList.Lookup
    shared = {}
    indices = []
    for rules in passes:
        chain = ChainContextSubstBuilder(font, label)
        for rule in rules:
            inputs = [list(cell) for cell in rule.cells]
            actions = []
            for cell in rule.cells:
                if rule.ignore:
                    actions.append(None)
                    continue
                key = tuple(sorted(cell.items()))
                if key not in shared:
                    single = SingleSubstBuilder(font, label)
                    single.mapping.update(cell)
                    single.lookup_index = len(lookups)
                    lookups.append(single.build())
                    shared[key] = single
                actions.append(shared[key])
            chain.rules.append(ChainContextualRule(rule.before, inputs, rule.after, actions))
        indices.append(len(lookups))
        lookups.append(chain.build())
    gsub.LookupList.LookupCount = len(lookups)
    _register(font, tag, label, indices)


def default_lookups(font, tags):
    """Share the selected sets' lookup indices with an unused calt feature."""
    records = font["GSUB"].table.FeatureList.FeatureRecord
    if not tags or any(r.FeatureTag == "calt" for r in records):
        raise ValueError("Expected selected sets and an unused calt feature")
    lookups = []
    for tag in tags:
        features = [r.Feature for r in records if r.FeatureTag == tag]
        if len(features) != 1 or not features[0].LookupListIndex:
            raise ValueError(f"Expected one installed feature for {tag}")
        lookups.extend(features[0].LookupListIndex)
    _register(font, "calt", None, sorted(set(lookups)))
