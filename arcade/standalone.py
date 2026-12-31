"""Build a private single-file Apple Run proof. Uses only the standard library."""
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONTS = {
    "pip/PipOrchard.ttf": "Pip Orchard",
    "pip/revised.ttf": "Pip Orchard · hand edit and seeded zero",
    "port/PortPicnic.ttf": "Port Picnic",
    "port/base.ttf": "Pixelify Sans · original control",
}


def page():
    document = (ROOT / "index.html").read_text(encoding="utf8")
    css = (ROOT / "game.css").read_text(encoding="utf8")
    js = (ROOT / "game.js").read_text(encoding="utf8")
    credits = ["<details style='margin-top:2rem'><summary>Font credits and notices</summary>",
               "<p>Private evaluation copy. Pip Orchard is original artwork with proposed "
               "terms pending owner confirmation. Port Picnic adds Cyrillic О and П to "
               "Pixelify Sans Regular under the SIL Open Font License.</p>"]
    for project in ("pip", "port"):
        recipe = json.loads((ROOT / project / "project.json").read_text(encoding="utf8"))
        notice = (ROOT / project / "OFL.txt").read_bytes()
        if hashlib.sha256(notice).hexdigest() != recipe["notice_sha256"]:
            raise ValueError("The notice differs from the project pin")
        family = html.escape(recipe["family"])
        credits.append(f"<h3>{family}</h3><pre style='white-space:pre-wrap;overflow-wrap:anywhere'>"
                       f"{html.escape(notice.decode('utf8'))}</pre>")
    credits.append("</details>")
    for path in FONTS:
        token = f"url({path})"
        if css.count(token) != 1:
            raise ValueError(f"Expected one reference to {path}")
        encoded = base64.b64encode((ROOT / path).read_bytes()).decode("ascii")
        css = css.replace(token, f"url(data:font/ttf;base64,{encoded})")
    for token, replacement in [
        ('<link rel="stylesheet" href="game.css" />', f"<style>{css}</style>"),
        ('<script src="game.js"></script>', f"<script>{js}</script>"),
        ("</main>", "\n".join(credits) + "</main>"),
    ]:
        if document.count(token) != 1:
            raise ValueError("Apple Run template changed")
        document = document.replace(token, replacement)
    return document.encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = page()
    with args.output.open("xb") as file:
        file.write(result)
    print(hashlib.sha256(result).hexdigest(), args.output)
