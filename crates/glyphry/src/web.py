"""Restrict the weight axis and encode an explicit selection with FontTools."""
import json
import sys
from io import BytesIO

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER
from fontTools.varLib.instancer import instantiateVariableFont

selection, layout = json.loads(sys.stdin.buffer.readline())
font = TTFont(BytesIO(sys.stdin.buffer.read()), recalcTimestamp=False)
font.cfg[USE_HARFBUZZ_REPACKER] = True
if "fvar" in font:
    axis, = font["fvar"].axes
    assert axis.axisTag == "wght" and axis.minValue <= 400 <= 600 <= axis.maxValue
    instantiateVariableFont(font, {"wght": (400, 600)}, inplace=True)
    # Reload to restore empty gvar entries discarded by instancing.
    static = BytesIO()
    font.save(static)
    font = TTFont(static, recalcTimestamp=False)
    font.cfg[USE_HARFBUZZ_REPACKER] = True
else:
    assert font["OS/2"].usWeightClass == 400
options = subset.Options()
options.name_IDs = ["*"]
options.name_languages = ["*"]
if layout is None:
    options.layout_features = ["*"]
else:
    options.layout_features = sorted(
        (set(options.layout_features) | set(layout["include"])) - set(layout["exclude"])
    )
options.notdef_outline = True
subsetter = subset.Subsetter(options=options)
subsetter.populate(unicodes=selection)
subsetter.subset(font)
font.flavor = "woff2"
out = BytesIO()
font.save(out)
sys.stdout.buffer.write(out.getvalue())
