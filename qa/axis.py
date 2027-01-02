# /// script
# requires-python = ">=3.11"
# dependencies = ["shapely==2.1.2", "uharfbuzz==0.55.0", "fonttools==4.61.1"]
# ///
"""Independent geometry check for isolated pairs in a Glyphry axis report."""

import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely.affinity import translate
from shapely.geometry import Polygon


class Shape(BasePen):
    """For these simple masters, closed contours alternate ink and holes."""

    def __init__(self):
        super().__init__(None)
        self.ink = Polygon()

    def _moveTo(self, p):
        self.points = [complex(*p)]

    def _lineTo(self, p):
        self.points.append(complex(*p))

    def _qCurveToOne(self, ctl, p):
        def segment(a, b, c):
            # Max. deviation from the chord at the same t is |a-2b+c| / 4.
            if abs(a - 2 * b + c) < 0.001:
                self.points.append(c)
                return
            mid = (a + 2 * b + c) / 4
            segment(a, (a + b) / 2, mid)
            segment(mid, (b + c) / 2, c)

        segment(self.points[-1], complex(*ctl), complex(*p))

    def _closePath(self):
        contour = Polygon([(z.real, z.imag) for z in self.points])
        assert contour.is_valid
        self.ink ^= contour


def measure(face, font, location, rows):
    face.set_variations(location)
    glyphs = font.getGlyphSet(location=location)

    @lru_cache(None)
    def shape(gid, mode):
        pen = Shape()
        if mode == "harfbuzz":
            face.draw_glyph_with_pen(gid, pen)
        else:
            glyphs[font.getGlyphName(gid)].draw(pen)
        assert not pen.ink.is_empty
        return pen.ink

    for pair, sample in rows:
        buf = hb.Buffer()
        buf.add_str(pair)
        buf.guess_segment_properties()
        hb.shape(face, buf)
        a, b = [g.codepoint for g in buf.glyph_infos]
        assert [a, b] == sample["glyphs"]
        x, y = buf.glyph_positions
        dx = x.x_advance + y.x_offset - x.x_offset
        dy = y.y_offset - x.y_offset
        assert (dx, dy) == (sample["origin_delta"], sample["vertical_delta"]), (
            pair,
            location,
            dx,
            dy,
            sample,
        )
        for mode in ("harfbuzz", "fonttools"):
            gap = shape(a, mode).distance(translate(shape(b, mode), dx, dy))
            yield mode, abs(gap - sample["gap"]), pair


def verify(path, summary):
    data = path.read_bytes()
    report = json.loads(summary.read_bytes())
    assert hashlib.sha256(data).hexdigest() == report["font_sha256"]
    groups = report["concerns"] + report["controls"]
    assert groups, "no detailed pairs"
    face = hb.Font(hb.Face(data))
    worst = {}
    count = 0
    with TTFont(path) as font:
        for i, at in enumerate(report["locations"]):
            rows = [(group["pair"], group["readings"][i]) for group in groups]
            assert all(sample["coordinate"] == at for _, sample in rows)
            for mode, error, pair in measure(face, font, {report["axis"]: at}, rows):
                worst[mode] = max(worst.get(mode, (-1,)), (error, pair, at))
            count += len(rows)
    print(count, "placed pairs. Maximum absolute gap differences", worst)
    # HarfBuzz uses the normalized 2.14 coordinate. FontTools evaluates
    # interpolation at the supplied design coordinate without this rounding.
    assert worst["harfbuzz"][0] < 0.001
    assert worst["fonttools"][0] < 0.01


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
