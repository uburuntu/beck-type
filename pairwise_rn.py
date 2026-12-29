"""Draw and install Pairwise's short r in the two pinned Regular Latin sources."""
from copy import deepcopy

from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import ReverseChainSingleSubstBuilder
from fontTools.ttLib.tables import otTables as ot


ALT = "r.pairwise"

# Points 5–16 run from the shoulder's outer curve around the tip and back
# along its inner edge. Keep the stem, joins, overshoot and original advance.
# The upper corner pulls back 85/2048 em in Inter and 40/1000 em in Source.
_SHOULDERS = {
    "inter": (
        (375, 1031), (506, 1134), (593, 1134), (609, 1134), (630, 1133),
        (640, 1131), (600, 960), (594, 961), (584, 961), (572, 961),
        (511, 961), (403, 887),
    ),
    "ss3": (
        (184, 444), (246, 498), (280, 498), (291, 498), (303, 496),
        (310, 493), (287, 422), (282, 423), (275, 424), (268, 424),
        (245, 424), (187, 375),
    ),
}


def _inherit_kerning(font):
    # Inter adds 32 units to rn. Matching the advance in hmtx alone would
    # lose those units, as well as adjustments to the glyph preceding r.
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for pairs in lookup.SubTable:
            left = pairs.Coverage.glyphs
            if pairs.Format == 2:
                if "r" in left:
                    left.append(ALT)
                for classes in (pairs.ClassDef1.classDefs, pairs.ClassDef2.classDefs):
                    if "r" in classes:
                        classes[ALT] = classes["r"]
            else:
                # Explicit pairs with r on the right, e.g. Inter's "_r".
                # On the left the alternate can only precede n, which both
                # pinned fonts handle through class kerning above.
                for pair_set in pairs.PairSet:
                    for record in pair_set.PairValueRecord:
                        if record.SecondGlyph == "r":
                            extra = deepcopy(record)
                            extra.SecondGlyph = ALT
                            pair_set.PairValueRecord.append(extra)
                            pair_set.PairValueCount += 1
                            break


def _calt(gsub):
    records = gsub.FeatureList.FeatureRecord
    for record in records:
        if record.FeatureTag == "calt":
            return record.Feature  # Preserve Inter's existing alternates.

    # In the pinned Source Sans 3 subset, calt sorts before ccmp. Inserting
    # at zero requires shifting every language's existing feature references.
    record = ot.FeatureRecord()
    record.FeatureTag = "calt"
    record.Feature = ot.Feature()
    record.Feature.FeatureParams = None
    record.Feature.LookupListIndex = []
    records.insert(0, record)
    gsub.FeatureList.FeatureCount = len(records)
    for script in gsub.ScriptList.ScriptRecord:
        systems = [script.Script.DefaultLangSys]
        systems.extend(r.LangSys for r in script.Script.LangSysRecord)
        for system in systems:
            if system is None:
                continue
            system.FeatureIndex = [i + 1 for i in system.FeatureIndex]
            if system.ReqFeatureIndex != 0xFFFF:
                system.ReqFeatureIndex += 1
            if script.ScriptTag in ("DFLT", "latn"):
                system.FeatureIndex.insert(0, 0)
            system.FeatureCount = len(system.FeatureIndex)
    return record.Feature


def install(font, base):
    """Modify a static TTFont in place, after subsetting and before serialization."""
    if "fvar" in font or base not in _SHOULDERS:
        raise ValueError("Expected a pinned static Inter or Source Sans 3 instance")
    if ALT in font.getGlyphOrder():
        return
    glyphs = font["glyf"]
    original = glyphs["r"]
    if (original.numberOfContours != 1 or len(original.coordinates) < 17 or
            tuple(otRound(x) for x in original.coordinates[10]) != {"inter": (725, 1131), "ss3": (350, 488)}[base]):
        raise ValueError("Unexpected r outline in " + base)
    alternate = deepcopy(original)
    for i, point in enumerate(_SHOULDERS[base], start=5):
        alternate.coordinates[i] = point
    alternate.recalcBounds(glyphs)
    font["hmtx"][ALT] = font["hmtx"]["r"]
    glyphs[ALT] = alternate
    font.setGlyphOrder(glyphs.glyphOrder)
    font["maxp"].numGlyphs = len(glyphs.glyphOrder)
    font["GDEF"].table.GlyphClassDef.classDefs[ALT] = 1
    _inherit_kerning(font)

    # A single GSUB type 8 lookup expresses "rsub r' n by r.pairwise".
    # No ignore-marks flag, so even a combining mark breaks the match.
    builder = ReverseChainSingleSubstBuilder(font, "Pairwise rn")
    builder.rules.append(([], [["n"]], {"r": ALT}))
    gsub = font["GSUB"].table
    feature = _calt(gsub)
    feature.LookupListIndex.append(len(gsub.LookupList.Lookup))
    feature.LookupCount = len(feature.LookupListIndex)
    gsub.LookupList.Lookup.append(builder.build())
    gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
