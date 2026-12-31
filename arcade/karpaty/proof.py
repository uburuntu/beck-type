"""Create a private standalone, offline proof from the trial font."""

import argparse
import base64
from html import escape
from pathlib import Path
import unicodedata

UPPER = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
LETTERS = UPPER[:17] + "<br>" + UPPER[17:]
NAMES = "Квітка Ґудзик Єва Їжачок Мар’ян Іскра Ґава"
TEST = "Їжачок їде у гай. Київ, йод, Йосип."
NFD = unicodedata.normalize("NFD", TEST)


def proof(font, notice, out):
    f = base64.b64encode(font.read_bytes()).decode("ascii")
    rights = escape(notice.read_text().strip())
    (out / "lettering.html").write_text(
        f"""<!doctype html><html lang="uk"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; font-src data:">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Листи в гори · Українська абетка</title><style>
@font-face{{font-family:Puffin;src:url(data:font/ttf;base64,{f})}}
*{{box-sizing:border-box}}
body{{margin:0 auto;max-width:1320px;background:#ffefcc;color:#183f40;font:400 24px/1.18 Puffin}}
header,footer,section{{padding:24px 4%}}
header{{display:flex;align-items:center;justify-content:space-between}}
span{{font:700 13px/1.2 system-ui,sans-serif;letter-spacing:1.2px;text-transform:uppercase;color:#ae3e26}}
h1{{font:inherit;font-size:clamp(42px,6vw,72px);margin:0}}
header h1 i{{color:#ca412b;font-style:normal}}
header span{{text-align:right}}
.alphabet{{display:grid;grid-template-columns:1fr 1fr;background:#183f40;color:#fff2ce;font-size:clamp(22px,4.15vw,56px);line-height:1.22}}
.alphabet b{{font-weight:400;color:#ffb659}}
.alphabet div:last-child{{text-align:right}}
.word{{display:flex;align-items:baseline;gap:20px;flex-wrap:wrap}}
.word span{{width:60px;font-size:12px}}
.names{{line-height:1.55}}
.duo{{display:grid;grid-template-columns:1fr 1fr;gap:30px;border-top:1px dashed #d8b98e}}
.duo div{{font-size:clamp(20px,2.66vw,32px);line-height:1.4}}
.duo div span{{display:block;margin-bottom:8px}}.duo b{{font-size:18px;display:inline-block;width:46px}}
footer{{border-top:1px dashed #d8b98e;font:13px/1.35 system-ui,sans-serif;display:flex;justify-content:space-between}}
@media(max-width:870px){{.alphabet,.duo{{grid-template-columns:1fr}}.alphabet div:last-child{{text-align:left}} .alphabet{{font-size:8vw}}.duo div{{font-size:4.8vw}}.word span{{width:auto}}.word{{gap:8px}}}}
</style>
<header><h1>Листи <i>в гори</i></h1><span>Puffin Pocket<br>Українська абетка</span></header>
<section class="alphabet">{"".join("<div>" + "".join("<b>" + c + "</b>" if c in "ЄєІіЇїҐґ" else c for c in s) + "</div>" for s in [LETTERS, LETTERS.lower()])}</section>
<section class="names">
{"".join(f'<div class="word" style="font-size:{size}px"><span>{size} PX</span>{NAMES}</div>' for size in [16, 22, 32, 48])}
</section>
<section class="duo"><div><span>Готові літери · NFC</span>{TEST}<br><br><span>Окремі знаки · NFD</span>{NFD}</div>
<div><span>Апостроф</span>Мар’ян &nbsp; Марʼян &nbsp; Мар'ян<br><br><span>Рахунок</span>00/07 &nbsp; 07/07 &nbsp; 0123456789</div></section>
<footer><div>{rights}</div><strong>UA • 01</strong></footer></html>""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ["font", "notice", "output"]:
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    proof(args.font, args.notice, args.output)
