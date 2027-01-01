"""A second editor adds a wink to Drowse without remapping any text."""

import base64
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from draw import caps
from playwright.sync_api import sync_playwright
from replay import call, drawings

WORDS = [
    "GOOD MOON   ZOO",
    "ТУМАННЫЙ СОН",
    "LITTLE MITTENS",
    "ООО   МММ   ННН",
    "HOOOY   КОООТ",
    "TTTTT   18:00   8008",
    "TOY   СОН   ТОМ",
]
LETTERS = "OОTТMМHН"


def alternates(src, root):
    files = []
    for group in ("OО", "HН", "MМ", "TТ"):
        w, stem, (x, y) = caps[group]
        # One ear folds down. The eye opens into a tall counter.
        file = root / f"{group[0]}.svg"
        file.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="1160" viewBox="0 -230 {w} 1160">
<path d="{stem}" fill="none" stroke="black" stroke-width="130" stroke-linecap="round" stroke-linejoin="round"/>
<g transform="translate({x} {y})">
  <path d="M-80 -6 L-89 -65 Q-90 -84 -63 -82 L-12 -42Z M89 -4 L93 -145 Q92 -170 69 -152 L5 -34Z"/>
  <path d="M-61 -2Q-42 17 -23 -2" fill="none" stroke="white" stroke-linecap="round" stroke-width="22"/>
  <ellipse cx="39" cy="-4" rx="18" ry="29" fill="white"/>
</g></svg>""")
        files.append(file)
    ready = root / "ready"
    call("prepare", src, ready, *files, "--unite", "--cutout", "white")
    patch = root / "repeats.json"
    args = [
        v
        for group in ("OО", "HН", "MМ", "TТ")
        for c in group
        for v in [c, ready / f"{group[0]}.svg"]
    ]
    patch.write_text(json.dumps(call("repeat", src, *args)))
    return patch


def test(drowse, root):
    root.mkdir()
    src = root / "copy"
    package = root / "drowse.json"
    call("pack", drowse, "--source", package)
    call("unpack", package, src)
    patch = alternates(src, root)
    samples = root / "samples.json"
    samples.write_text(json.dumps(WORDS))
    font = src / "Drowse.ttf"
    initial = font.read_bytes()
    original = drawings(font)
    review = call(
        "sketch",
        src,
        "--review",
        patch,
        "--samples",
        samples,
        "--sizes",
        "32,89",
        "--proof",
        root / "repeats.png",
    )
    assert review["comparison"] == "calt"
    assert [p["alternated"] for p in review["image"]["placements"]] == [
        [2, 7, 14],
        [5],
        [3, 10],
        [1, 7, 13],
        [2, 10],
        [1, 3],
        [],
    ]
    assert review["image"]["clipped"] == []
    assert initial == font.read_bytes()
    assert call("apply", src, patch)["sha256"] == review["sha256"]
    assert original == drawings(font)
    hidden = call(
        "sketch",
        src,
        "--hide",
        "nap",
        "--samples",
        samples,
        "--sizes",
        "64",
        "--proof",
        root / "no-ears.png",
    )
    assert (
        hidden["disabled_features"] == ["calt"] and hidden["image"]["without_parts"] > 0
    )
    assert "conflict" in call("apply", src, patch, status=1)["error"]
    assert (
        "advance" in call("repeat", src, "T", root / "ready/O.svg", status=1)["error"]
    )
    baseline = hb.Font(hb.Face(initial))
    revised = hb.Font(hb.Face(font.read_bytes()))

    def layout(face, word, on):
        buf = hb.Buffer()
        buf.add_str(word)
        buf.guess_segment_properties()
        hb.shape(face, buf, {"calt": on})
        return [
            (g.codepoint, g.cluster, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
        ]

    for word in [*WORDS, *[c * 5 for c in LETTERS], "TTATTA", "ООТ", "MM MM", "MМMМ"]:
        off = layout(revised, word, False)
        on = layout(revised, word, True)
        assert off == layout(baseline, word, True)
        assert [r[1:] for r in on] == [r[1:] for r in off]
        line = call("inspect", font, word)
        assert [g["id"] for g in line["glyphs"]] == [r[0] for r in on]
        assert [g["advance"] for g in line["glyphs"]] == [r[2] for r in on]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        data = base64.b64encode(font.read_bytes()).decode("ascii")
        page.set_content(f"""<style>@font-face{{font-family:Trial;src:url(data:font/ttf;base64,{data})}}
            div{{font:78px/1.4 Trial;white-space:pre;display:inline-block;text-rendering:geometricPrecision}}</style><div></div>""")
        line = page.locator("div")
        for word in WORDS:
            line.evaluate("(e,t)=>e.textContent=t", word)
            page.evaluate("document.fonts.ready")
            samples = []
            for value in [1, 0]:
                line.evaluate(
                    """(e,v)=>e.style.fontFeatureSettings='"calt" '+v""", value
                )
                assert line.text_content() == word
                samples.append((line.bounding_box()["width"], line.screenshot()))
            assert samples[0][0] == samples[1][0]
            assert (samples[0][1] != samples[1][1]) == (word != WORDS[-1])
        browser.close()
    # Reopen only the packet, retrieve one exact SVG and change a single
    # alternate without moving the two groups that share their base art.
    new = root / "second"
    saved = root / "packet.json"
    call("pack", src, "--source", saved)
    call("unpack", saved, new)
    page = root / "old.svg"
    call("redraw", new, "--repeat", "О", page)
    assert page.read_bytes() == (root / "ready/O.svg").read_bytes()
    assert (new / "Drowse.ttf").read_bytes() == font.read_bytes()
    remove = root / "remove.json"
    remove.write_text(json.dumps(call("repeat", new, "--remove", "О")))
    call("apply", new, remove)
    again = hb.Font(hb.Face((new / "Drowse.ttf").read_bytes()))
    assert layout(again, "ООО", True) == layout(baseline, "ООО", True)
    for word in ["OO", "TT", "ММ", "НН"]:
        positions = layout(again, word, True)
        assert positions[0][0] != positions[1][0]
        assert [r[1:] for r in positions] == [
            r[1:] for r in layout(revised, word, True)
        ]
    assert drawings(new / "Drowse.ttf") == original
    print(
        "Eight contextual alternates, one independent revision, all direct mappings preserved"
    )


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:]))
