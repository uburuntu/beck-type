"""Assemble the offline sign, ticket and responsive proof."""

import base64
import json
from hashlib import sha256
from html import escape
from pathlib import Path

from letters import guests
from stage import (
    NOTICE,
    c,
    g,
    glint,
    gold,
    gradient,
    ivory,
    letterart,
    lining,
    moth,
    night,
    p,
    place,
    rect,
    sign,
    svg,
    trace,
    twin,
    url,
)


def ticket(font, name, place_name, no, live=False):
    paper = "#ffe8b1"
    maroon = "#9f3e40"
    green = "#114654"
    # Two linked pieces, with perforations cut through the paper.
    voids = c(717, 4, 22, "black") + c(717, 346, 22, "black")
    for i in range(13):
        y = 15 + i * 27
        voids += c(2, y, 6, "black") + c(898, y, 6, "black")
    for i in range(20):
        y = 33 + i * 15
        voids += c(717, y, 3.2, "black")
    defs = f'<mask id="cut">{rect(0, 0, 900, 350, "white", 20)}{voids}</mask>'
    defs += gradient("card", "#ffefbe", paper, "#ffd790") + gradient("stub", "#ffc16d", "#f29f59")
    art = rect(0, 0, 900, 350, url("card")) + rect(717, 0, 183, 350, url("stub"))
    art += rect(18, 16, 676, 318, "none", 18, stroke=green, stroke_width=3)
    art += rect(25, 23, 662, 304, "none", 14, stroke=maroon, stroke_width=1.5)
    corners = p("M32 61Q37 36 67 31Q54 55 32 61Z", maroon) + glint(54, 54, 0.85, green)
    art += twin(corners, 355.8) + g(twin(corners, 355.8), "translate(0 350) scale(1 -1)")
    art += rect(741, 16, 141, 318, "none", 14, stroke=maroon, stroke_width=3)
    art += rect(748, 23, 127, 304, "none", 10, stroke=maroon, stroke_width=1.3)
    art += letterart(font, "MOTHLIGHT FAIR", 355, 70, 257, maroon, track=75, tag="venue")
    art += twin(
        lining("M104 58H188", 1.8, maroon)
        + glint(203, 58, 0.92, green)
        + glint(92, 58, 0.65, green),
        355,
    )
    art += twin(
        lining("M97 228H304", 1, maroon)
        + lining("M99 232H294", 1, maroon)
        + glint(315, 229, 0.76, maroon),
        355,
    )
    art += glint(355, 229, 1.37, green) + c(337, 229, 2.5, maroon) + c(373, 229, 2.5, maroon)
    art += letterart(font, "ADMIT", 811, 63, 83, maroon, track=58, tag="admit")
    art += letterart(font, "ONE", 811, 93, 66, maroon, track=50, tag="one")
    art += c(811, 171, 58, green, stroke=maroon, stroke_width=3) + c(
        811, 171, 50, night, stroke=gold, stroke_width=2
    )
    art += (
        place(811, 173, moth(), 0.41) + glint(811, 139, 1.18, ivory) + glint(811, 206, 0.66, ivory)
    )
    art += letterart(font, "No.", 811, 267, 37, maroon, track=55, tag="serial")
    art += twin(lining("M762 258H780", 2, maroon), 811)
    if live:
        art += (
            '<g class="live"><text id="ticketName" x="355" y="179" text-anchor="middle" fill="'
            + green
            + '"></text><text id="ticketPlace" x="355" y="292" text-anchor="middle" fill="'
            + maroon
            + '"></text><text id="ticketId" x="811" y="303" text-anchor="middle" font-size="34" fill="'
            + green
            + '"></text></g>'
        )
    else:
        for label, x, y, size, limit, colour, tag in [
            (name, 355, 179, 112, 545, green, "bearer"),
            (place_name, 355, 292, 51, 480, maroon, "origin"),
            (no, 811, 303, 34, 98, green, "number"),
        ]:
            r = trace(font, label)
            w = min(limit, sum(z["advance"] for z in r["glyphs"]) * size / 1000)
            art += letterart(font, label, x, y, w, colour, tag=tag)
    label = (
        "Mothlight Fair guest ticket"
        if live
        else f"Mothlight Fair admits {name} of {place_name}. Ticket {no}."
    )
    return svg(900, 350, g(art, mask=url("cut")), label, defs)


def to_url(data, mime):
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def illustrate(root, specimen):
    font = root / "type" / "Thistlewax.ttf"
    roundfont = root / "review" / "round" / "Thistlewax.ttf"
    if sha256(font.read_bytes()).hexdigest() != specimen["sha256"]:
        raise ValueError("The font changed. Run glyphry build on the accepted type project first.")
    sign_svg = sign(font)
    (root / "sign.svg").write_text(sign_svg, encoding="utf-8")
    art = ticket(font, *guests[0][:2], "0701")
    (root / "ticket.svg").write_text(art, encoding="utf-8")
    live = ticket(font, "", "", "", live=True)
    config = json.loads((root / "type" / "project.json").read_text(encoding="utf-8"))
    items = {
        "@@FACE@@": to_url(font.read_bytes(), "font/ttf"),
        "@@BEFORE@@": to_url(roundfont.read_bytes(), "font/ttf"),
        "@@SIGN@@": sign_svg,
        "@@TICKET@@": live,
        "@@GUESTS@@": json.dumps(guests, ensure_ascii=False),
        "@@ABC@@": json.dumps(config["required"], ensure_ascii=False).replace("<", r"\u003c"),
        "@@FORMS@@": json.dumps(specimen["forms"], ensure_ascii=False),
        "@@NOTICE@@": escape(NOTICE),
        "@@PRINT@@": art,
    }
    for source, output in (("page.html", "index.html"), ("static.html", "proof.html")):
        template = Path(__file__).with_name(source).read_text(encoding="utf-8")
        for tag, val in items.items():
            template = template.replace(tag, val)
        (root / output).write_text(template, encoding="utf-8")
    (root / "RIGHTS.txt").write_bytes((root / "type" / "RIGHTS.txt").read_bytes())
