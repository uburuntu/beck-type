from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

a, b = [TTFont("kit/" + n) for n in ["base.ttf", "font.woff2"]]


def paths(f):
    s = f.getGlyphSet()
    for name in f.getGlyphOrder():
        p = DecomposingRecordingPen(s)
        s[name].draw(p)
        yield p.value, f["hmtx"][name]


assert list(paths(a)) == list(paths(b))
print("578 glyph outlines and hmtx records match")
for tag in ["GSUB", "GPOS", "GDEF", "STAT"]:
    print(tag, "binary equality", a.getTableData(tag) == b.getTableData(tag))
for f in (a, b):
    assert not f["OS/2"].fsType
    print(
        "fsType",
        f["OS/2"].fsType,
        "mac records",
        [(n.nameID, n.toUnicode()) for n in f["name"].names if n.platformID == 1],
    )
for tag in ("GSUB", "GPOS"):
    for f in (a, b):
        table = f[tag].table
        print(
            tag,
            [x.FeatureTag for x in table.FeatureList.FeatureRecord],
            [x.ScriptTag for x in table.ScriptList.ScriptRecord],
            len(table.LookupList.Lookup),
        )
