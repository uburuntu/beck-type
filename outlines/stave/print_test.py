"""Check actual PDF embedding with four static cuts on isolated Linux fontconfig."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

root = Path(sys.argv[1]).resolve()
src = Path(__file__).resolve().with_name("poster.svg")
fonts = root / "static"
fonts.mkdir(exist_ok=True)
styles = ["Regular", "Medium", "Semibold", "Bold"]
for style in styles:
    shutil.copyfile(root / "Cuts" / f"{style}.ttf", fonts / f"{style}.ttf")
config = root / "fonts.conf"
config.write_text(
    f"<fontconfig><dir>{escape(str(fonts))}</dir><cachedir>{escape(str(root))}/cache</cachedir></fontconfig>"
)
env = dict(os.environ, FONTCONFIG_FILE=str(config))
pdf = root / "Stave.pdf"
subprocess.run(["inkscape", str(src), f"--export-filename={pdf}"], env=env, check=True)
report = subprocess.check_output(["pdffonts", pdf], text=True)
print(report)
subprocess.run(
    ["pdftoppm", "-singlefile", "-png", "-scale-to", "940", pdf, root / "print"],
    check=True,
)
for style in styles:
    assert any(
        "Stave-" + style in line and "yes" in line for line in report.splitlines()
    )
# Catch cropped or shifted type even if the font was embedded correctly.

with Image.open(root / "print.png") as image:
    paper = image.getpixel((0, 0))
    for y in range(image.height):
        for x in [*range(29), *range(image.width - 29, image.width)]:
            assert image.getpixel((x, y)) == paper, (x, y)
    ink = [
        x
        for x in range(image.width)
        if any(image.getpixel((x, y)) != paper for y in range(78, 193))
    ]
    assert min(ink) in range(33, 39) and max(ink) in range(
        image.width - 39, image.width - 33
    )
