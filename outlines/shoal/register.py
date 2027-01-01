"""Private local specimen using only the two approved replay outputs."""

import base64
import sys
from pathlib import Path


def render(root):
    template = Path(__file__).with_suffix(".html").read_text()
    for marker, name in [("{{FIRST}}", "manual"), ("{{SECOND}}", "recipient")]:
        data = (root / name / "Shoal.ttf").read_bytes()
        template = template.replace(marker, base64.b64encode(data).decode())
    return template


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    with (folder / "register.html").open("x", encoding="utf-8") as output:
        output.write(render(folder))
