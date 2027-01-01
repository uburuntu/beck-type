"""Attach the approved strings to an internally rebuilt face. Keep all glyphs."""

import json
import sys
from io import BytesIO

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER
from fontTools.ttLib.woff2 import compress

credit, terms = json.loads(sys.stdin.buffer.readline())
font = TTFont(BytesIO(sys.stdin.buffer.read()), recalcTimestamp=False)
font.cfg[USE_HARFBUZZ_REPACKER] = False
names = font["name"]
for key, value in [(0, credit), (13, terms)]:
    names.removeNames(nameID=key)
    names.setName(value, key, 3, 1, 0x409)
    if value.isascii():
        names.setName(value, key, 1, 0, 0)
ttf = BytesIO()
font.save(ttf)
web = BytesIO()
ttf.seek(0)
compress(ttf, web)
sys.stdout.buffer.write(len(ttf.getvalue()).to_bytes(4, "big"))
sys.stdout.buffer.write(ttf.getvalue())
sys.stdout.buffer.write(web.getvalue())
