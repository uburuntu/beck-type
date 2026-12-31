"""Build the standalone Tern Line ticket desk. No font files are embedded."""

from datetime import datetime, timedelta
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import NamedTuple
from xml.etree import ElementTree

from art import LOGO, art, sea

ROOT = Path(__file__).resolve().parent


class Trip(NamedTuple):
    title: str
    time: str
    name: str
    gate: str
    fare: str
    lang: str
    travel: int
    text: str

    @property
    def label(self):
        return f"{self.time} {self.name} ({self.gate}) · {self.fare}"


TRIPS = [
    Trip(
        "Moon Harbor",
        "07:20",
        "ميناء القمر",
        "B12",
        "€4.50",
        "ar",
        35,
        "The first boat slips past a hilltop lighthouse.",
    ),
    Trip(
        "Coral Island",
        "12:45",
        "אי האלמוגים",
        "C7",
        "€6.20",
        "he",
        50,
        "Midday sun glints on the reef.",
    ),
    Trip(
        "Gull Point",
        "19:05",
        "Gull Point",
        "A03",
        "€5.00",
        "en",
        25,
        "The last boat sails beneath a crescent moon.",
    ),
]

LABELS = [
    *((t.title, t.lang, t.label) for t in TRIPS),
    ("Arabic vowel marks", "ar", "مِينَاءُ الْقَمَرِ (B12) 07:20"),
    ("Arabic-Indic digits", "ar", "٠٧:٢٠ ميناء القمر (B12) ٤٫٥٠ €"),
    ("Hebrew vowel marks", "he", "שַׁעַר (A03) · 19:05 · €5.00"),
    ("Nested brackets", "en", "Harbor [ميناء (B12) 09:40] · $6.75"),
    ("Leading Hebrew isolate", "en", "\u2067שער (B12)\u2069 | Moon Harbor 07:20"),
    ("Leading Arabic isolate", "en", "07:20 \u2068بوابة (A-7)\u2069 / Moon"),
]


def prove(glyphry, font, path, text, lang, direction):
    """Keep the 64px SVG row at its actual origin, including any overhang padding."""
    command = [glyphry, "proof", font, text, path, "--direction", direction, "--language", lang]
    result = subprocess.run(command, stdout=subprocess.PIPE, check=True)
    info = json.loads(result.stdout)
    if info["shaped_missing"] or info["unrendered"] or info["script_conflicts"]:
        raise ValueError(f"Check coverage and script handling for {text!r}")
    svg = ElementTree.parse(path).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    number = r"(-?[0-9.]+)"
    use = svg.findall(ns + "use")[-1]
    rect = svg.findall(ns + "rect")[-1]
    match = re.fullmatch(
        rf"translate\({number} {number}\) scale\({number} {number}\)", use.attrib["transform"]
    )
    if not match:
        raise ValueError("Unexpected proof transform")
    x, y, sx, sy = map(float, match.groups())
    if abs(sx * info["upem"] - 64) > 0.001 or sy != -sx:
        raise ValueError("Expected Glyphry's 64 px proof on the final row")
    uid = use.attrib["{http://www.w3.org/1999/xlink}href"].removeprefix("#")
    group = svg.find(f"{ns}defs/{ns}g[@id='{uid}']")
    ElementTree.register_namespace("", "http://www.w3.org/2000/svg")
    return dict(
        uid=uid,
        x=x,
        y=y - float(rect.attrib["y"]),
        width=int(svg.attrib["width"]),
        height=int(rect.attrib["height"]),
        text=text,
        lang=lang,
        direction=direction,
        proof_direction=info["direction"],
        first_strong=info["first_strong"],
        scale=sx,
        advance=sum(g["advance"] for g in info["glyphs"]) * sx,
    ), ElementTree.tostring(group, encoding="unicode")


def ticket(i, t):
    title = escape(t.title)
    secondary = (
        f'<span class="name" dir="auto" lang="{escape(t.lang)}">{escape(t.name)}</span>'
        if i < 2
        else '<span class="name aka">Evening crossing</span>'
    )
    return f'''<article class="ticket color{i}">
    <div class="plate" role="img" aria-label="{escape(t.text)}">{art(i)}</div>
    <div class="main">
    <header class="tiny"><span><b class="wave">〰</b> Tern Line</span><span>№ 04{i + 1}8</span></header>
    <div class="dest"><h2>{title}</h2>{secondary}</div>
    <div class="tiny foot"><span>North Quay</span><span>{int(t.travel)} min</span></div>
    </div>
    <div class="stub"><span class="tiny">Single</span><strong>{escape(t.time)}</strong><span class="gate">Gate {escape(t.gate)}</span>
    <span class="price">{escape(t.fare)}</span></div></article>'''


def board(i, t, data):
    detail = data[f"{i}-auto"]
    arrival = (datetime.strptime(t.time, "%H:%M") + timedelta(minutes=t.travel)).strftime("%H:%M")
    return f'''<button class="sailing color{i}" onclick="show({i})" title="Compare {escape(t.title)} in the browser">
    <span class="head"><span><i></i>{escape(t.title)}</span><time>Arr. {arrival}</time></span>
    <svg viewBox="{detail["x"]} 0 1010 {detail["height"]}" aria-label="{escape(t.label)}" role="img"><use href="#{detail["uid"]}" transform="translate({detail["x"]} {detail["y"]}) scale({detail["scale"]} -{detail["scale"]})" fill="currentColor"/></svg>
    </button>'''


def choose():
    return "".join(
        f'<option value="{i}">{escape(name)}</option>' for i, (name, *_) in enumerate(LABELS)
    )


def build(glyphry, font, output):
    assets = {}
    data = {}
    if Path(output).exists():
        raise FileExistsError(output)
    with TemporaryDirectory() as directory:
        for i, (_, lang, text) in enumerate(LABELS):
            for direction in ("auto", "ltr", "rtl"):
                key = f"{i}-{direction}"
                path = Path(directory) / (key + ".svg")
                info, shape = prove(glyphry, font, path, text, lang, direction)
                data[key] = info
                assets[info["uid"]] = shape

    styles = (ROOT / "style.css").read_text(encoding="utf-8")
    js = (ROOT / "display.js").read_text(encoding="utf-8")
    payload = json.dumps(data).replace("<", r"\u003c")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Tern Line · North Quay</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{styles}</style>
<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{"".join(assets.values())}</defs></svg>
<div class="desk">
<header class="top"><div class="brand">{LOGO}<h1>Tern Line</h1></div>
<div class="tiny service">Island ferries<br>Summer service</div>
<nav><button class="textbutton" onclick="show(0)">Compare labels</button>
<button class="print" onclick="window.print()"><svg viewBox="0 0 20 18" aria-hidden="true"><path d="M5 5V1H15V5M5 13H1V5H19V13H15M5 10H15V17H5Z" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="15" cy="7.5" r=".9" fill="currentColor"/></svg>Print set</button></nav>
</header>
<main>
<section class="tickets" aria-label="Single tickets">{"".join(ticket(i, t) for i, t in enumerate(TRIPS))}</section>
<section class="board">
  <div class="tiny heading">Daily departures <span class="flag"></span></div>
  <h2>North Quay</h2>
  <div class="sea">{sea()}</div>
  <div class="times">{"".join(board(i, t, data) for i, t in enumerate(TRIPS))}</div>
  <footer class="tiny">Gate closes 5 min before sailing</footer>
</section>
</main>
<footer class="silk"><span>North Quay &nbsp; / &nbsp; Pocket timetable</span><span>Labels in DejaVu Sans &nbsp; · &nbsp; Proofs by Glyphry</span></footer>
</div>
<dialog id="proof" aria-labelledby="title">
<section class="proofhead"><h2 id="title">Compare labels</h2><form method="dialog"><button class="close" aria-label="Close">×</button></form></section>
<section class="settings">
<label>Label<select id="trip" onchange="update()">{choose()}</select></label>
<label>Base direction<select id="direction" onchange="draw()"><option value="auto">Auto</option><option value="ltr">Left to right</option><option value="rtl">Right to left</option></select></label></section>
<div id="compare">
<div class="meta">Glyphry outlines <span id="gdir"></span></div>
<div class="sample"><svg id="glyph" xmlns="http://www.w3.org/2000/svg" role="img"><use id="ref" fill="currentColor"/></svg></div>
<div class="meta">Live browser text <span id="bdir"></span></div>
<div class="sample"><div id="brow"><span id="label"></span><i id="baseline"></i></div></div>
</div>
<p id="hint" aria-live="polite"></p>
<details><summary>How to check the label</summary><p>Read the clock from left to right, even on a right-to-left line. Keep both brackets around the gate code. Check the price and watch where each group lands. Try a leading isolate in Auto, then choose an explicit direction.</p><p>The upper row uses outlines from the 64 px Glyphry proof. The lower row is a single text node rendered by your browser. Both are scaled to fit the available width.</p></details>
</dialog>
<script>
const data={payload};
{js}
</script></html>"""

    with Path(output).open("x", encoding="utf-8") as stream:
        stream.write(page)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python3 build.py GLYPHRY DejaVuSans.ttf NEW.html")
    build(*sys.argv[1:])
