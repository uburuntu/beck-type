"""Rebuild a dense mixed-script draft and extend its accepted accents."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
import unicodedata as ud
import xml.etree.ElementTree as ET


REPO = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"
NAMES = ["Éva Ngô", "Аян Өрүк", "Әлия Қанат", "Ұлан Үсен", "Жаңыл Өмүр", "Фёдор Ёлкин", "E\u0301va Алек"]


def prepare(root):
    subprocess.run([sys.executable, "-B", REPO / "outlines/selvedge/draw.py", "Regular", root], check=True)
    for name in ("Crema", "Lintel"):
        with (root / f"{name}.svg").open("wb") as out:
            subprocess.run([sys.executable, "-B", REPO / "outlines/editions/draw.py", name], stdout=out, check=True)

    ET.register_namespace("", SVG[1:-1])
    sheet = ET.Element(SVG + "svg")
    definitions = ET.SubElement(sheet, SVG + "defs")
    next_code = 0xE200
    for group in ET.parse(root / "Regular.svg").getroot().findall(SVG + "g"):
        sheet.append(group)
    original = {c: group for group in sheet.findall(SVG + "g") for c in group.get("data-chars")}
    for char, donor in zip("ӘҚҰҢӨҮәғқұңөү", "ЭКУНОУэккуноу"):
        if char in original:
            continue
        group = deepcopy(original[donor])
        group.set("data-chars", char)
        ET.SubElement(group, SVG + "rect", {"x": "67", "y": "-128", "width": "27", "height": "34"})
        sheet.append(group)
    real = "".join(group.get("data-chars") for group in sheet.findall(SVG + "g"))

    for i, name in enumerate(("Crema", "Lintel", "Crema", "Lintel")):
        prefix = f"part{i}-"
        parsed = ET.parse(root / f"{name}.svg").getroot()
        for part in parsed.findall(SVG + "defs/*"):
            part.set("id", prefix + part.get("id"))
            definitions.append(part)
        for group in parsed.findall(SVG + "g"):
            if len(sheet) - 1 == 496:
                break
            count = len(group.get("data-chars"))
            glyphs = "".join(chr(u) for u in range(next_code, next_code + count))
            next_code += count
            for item in group.iter():
                if href := item.get("href"):
                    item.set("href", "#" + prefix + href[1:])
                if identifier := item.get("id"):
                    item.set("id", prefix + identifier)
            group.attrib.pop("transform", None)
            group.set("data-chars", glyphs)
            if i >= 2:
                children = list(group)
                group[:] = []
                group.set("data-width", "1000")
                ET.SubElement(group, SVG + "g", {"transform": "translate(10 0) scale(0.95 0.97)"}).extend(children)
            sheet.append(group)
    return sheet, real


def trial(root):
    def run(*args):
        start = monotonic()
        result = subprocess.run(["glyphry", *args], cwd=root, capture_output=True, text=True)
        parsed = json.loads(result.stdout or result.stderr)
        assert not result.returncode, (args, parsed.get("issues", parsed.get("error")))
        print(" ".join(args[:3]), round(monotonic() - start, 3), flush=True)
        return parsed

    def write(name, svg):
        ET.indent(svg, space=" ")
        data = ET.tostring(svg, encoding="utf-8")
        (root / name).write_bytes(data)
        return len(data)

    sheet, real = prepare(root)
    size = write("master.svg", sheet)
    assert len(sheet) - 1 == 496 and size <= 256 * 1024
    mappings = sum(len(p.attrib["data-chars"]) for p in list(sheet)[1:])
    assert mappings == 565
    classes = {"latin": "".join(c for c in real if c.isascii() and c.isalpha()),
               "cyrillic": "".join(c for c in real if c.isalpha() and "CYRILLIC" in ud.name(c, ""))}
    rules = [[{"class": c}, {"class": c}, n] for c, n in [("latin", -5), ("cyrillic", -3)]]
    recipe = {"version": 1, "classes": classes, "rules": rules, "pairs": {"AV": -9, "АВ": -8}, "keep": ["VV"]}
    (root / "class.json").write_text(json.dumps(recipe, ensure_ascii=False))
    (root / "names.json").write_text(json.dumps(NAMES, ensure_ascii=False))
    run("init", "face", "Many Joins", "--outline", "--empty", "--page", "-245", "960", "--ascent", "945")
    flags = ["--cutout", "white", "--tabular", "0123456789", "--kern", "class.json", "--samples", "names.json"]
    a = run("sketch", "face", "master.svg", "--proof", "first.png", "--patch", "first.json", *flags)
    b = run("sketch", "face", "master.svg", "--proof", "repeat.png", "--patch", "repeat.json", *flags)
    assert (root / "first.json").read_bytes() == (root / "repeat.json").read_bytes()
    assert a["candidate_sha256"] == b["candidate_sha256"]
    assert a["samples"]["incomplete"] == [1, 7]
    accepted = run("apply", "face", "first.json")
    run("pack", "face", "complete.html")
    opened = run("unpack", "complete.html", "recipient")
    assert opened["sha256"] == accepted["sha256"] == a["candidate_sha256"]
    for path in ["ManyJoins.ttf", "outline.json", "art/sheet.svg"]:
        assert (root / "face" / path).read_bytes() == (root / "recipient" / path).read_bytes()

    group_for = {c: group for group in sheet.findall(SVG + "g") for c in group.get("data-chars")}
    acute = "M250 -20L338 -116H413L303 -20Z"
    roof = "M143 220L232 125H293L385 220H331L262 166L198 220Z"
    for base, char, path in [("E", "É", acute), ("o", "ô", roof)]:
        group = deepcopy(group_for[base])
        group.set("data-chars", char)
        ET.SubElement(group, SVG + "path", {"d": path})
        sheet.append(group)
    mark = ET.SubElement(sheet, SVG + "g", {"data-chars": "\u0301", "data-width": "500"})
    ET.SubElement(mark, SVG + "path", {"d": acute})
    revised_size = write("extended.svg", sheet)
    review = run("sketch", "recipient", "extended.svg", "--from", "master.svg", "--proof", "accents.png",
                 "--patch", "repair.json", "--samples", "names.json")
    assert review["samples"]["complete"] and review["panels"] == 499
    built = run("apply", "recipient", "repair.json")
    assert built["targets"] == ["É", "ô", "\u0301"] and built["sha256"] == review["candidate_sha256"]
    run("pack", "recipient", "revised.html")
    opened = run("unpack", "revised.html", "next")
    assert built["sha256"] == opened["sha256"]
    kern = json.loads((root / "face/outline.json").read_text())["kern"]
    assert json.loads((root / "next/outline.json").read_text())["kern"] == kern
    print(json.dumps({"groups": 499, "mappings": mappings + 3, "bytes": revised_size,
                      "pairs": len(kern), "complete_names": review["samples"]["supported"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the private replay")
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir()
    trial(root)
