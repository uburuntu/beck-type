"""Embed both Pip Grove drafts and the shared proposed font notice."""

import base64
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent


def page(fine: Path, bold: Path) -> str:
    template = (HERE / "stall.html").read_text(encoding="utf-8")
    for variable, font in [("{{FINE_TTF}}", fine), ("{{BOLD_TTF}}", bold)]:
        template = template.replace(
            variable, base64.b64encode(font.read_bytes()).decode("ascii")
        )
    notice = (HERE.parent / "pip" / "OFL.txt").read_text(encoding="utf-8")
    return template.replace("{{NOTICE}}", html.escape(notice, quote=False))
