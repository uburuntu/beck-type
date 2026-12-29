"""Bind the cover to the exact files staged by each family, never a directory glob."""
from pathlib import Path

from toolkit.fonts import Fault

HERE = Path(__file__).parent
IDENTITY = tuple(HERE / name for name in ("stock.css", "brand.html", "monogram.html"))
FACES = {"Reader": "pairwise/fonts/inter-1101", "Arrow": "wayline/fonts/BeckWayline-Bold",
         "Chart": "signal/fonts/BeckSignal-Regular"}


def index(out):
    html = (HERE / "index.html").read_text(encoding="utf8")
    for face, prefix in FACES.items():
        matches = [p for p in out.files if p.match(f"site/{prefix}-*.ttf")]
        if len(matches) != 1:
            raise Fault("COVER_FONT", stem=prefix, count=len(matches))
        html = html.replace("{{" + face + "}}", matches[0].relative_to("site").as_posix())
    html = html.replace("<!--monogram.html-->", (HERE / "monogram.html").read_text(encoding="utf8"))
    for source in ("cover.css", "press.js"):
        html = html.replace("/*" + source + "*/", (HERE / source).read_text(encoding="utf8"))
    return out.add("site/index.html", html.encode())
