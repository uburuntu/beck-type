"""An independent optical edit to the small fraction at recipe size."""

import sys
from pathlib import Path

from ufoLib2 import Font


def enlarge(root):
    with Font.open(root / "Regular.ufo", lazy=False) as font:
        half = next(g for g in font if g.unicode == ord("½"))
        one, slash, two = half.contours
        assert half.width == 798
        for point in one.points:
            x, y = point.x, point.y
            # Broaden the stem, shorten the right foot and lower the base.
            if y <= 345:
                point.y = round(251 + (y - 299) * 1.28)
                if x < 100:
                    point.x += 10
                if x >= 270:
                    point.x -= 38
            elif y < 650:
                point.y -= 12
            if 140 <= x <= 164:
                point.x -= 24
            if 190 <= x <= 202:
                point.x -= 9
        # Steepen the slash around its midpoint. Keep the figures clear.
        for point in slash.points:
            point.x += 18 if point.y < 350 else -18
        for point in two.points:
            point.y = round(point.y * 1.12)
            if point.y >= 340 and point.x < 555:
                point.x += 21
            if 650 <= point.x <= 694:
                point.x -= 8
        font.save(root / "Larger.ufo")


if __name__ == "__main__":
    enlarge(Path(sys.argv[1]))
