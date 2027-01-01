"""Turn an approved Crema master into an editable multilingual study."""

import sys
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

from greek import aliases, greek

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def name(tag):
    return f"{{{NS}}}{tag}"


def child(node, tag, **values):
    return ET.SubElement(
        node, name(tag), {k.replace("_", "-"): str(v) for k, v in values.items()}
    )


def stroke(group, d, width):
    return child(
        group,
        "path",
        d=d,
        stroke="black",
        stroke_width=width,
        stroke_linecap="round",
        stroke_linejoin="round",
        fill="none",
    )


def extend(master):
    root = ET.fromstring(master)
    root.set("viewBox", "0 0 10000 30700")
    defs = root.find(name("defs"))
    assert defs is not None
    drawings = {}
    for node in root.findall(name("g")):
        group = node.get("data-chars")
        group += "".join(aliases[c] for c in group if c in aliases)
        node.set("data-chars", group)
        for c in group:
            drawings[c] = node

    def add(c, width):
        assert c not in drawings
        i = len(root.findall(name("g")))
        group = child(
            root,
            "g",
            data_chars=c,
            data_width=width,
            transform=f"translate({i % 10 * 990} {i // 10 * 1130 + 235})",
        )
        group.tail = "\n"
        drawings[c] = group
        return group

    for c, (w, d) in greek.items():
        group = add(c, w)
        pen = child(group, "g", transform="matrix(1 0 -0.044 1 28 0)")
        stroke(pen, d, 96 if c.islower() else 102)
    shapes = {
        "acute": ("M-32 -70L36 -145", 65),
        "grave": ("M37 -70L-28 -145", 65),
        "hat": ("M-99 -72L0 -155L99 -72", 65),
        "bowl": ("M-104 -135Q0 -5 104 -135", 65),
        "short-tilde": ("M-72 -90C-17 -166 20 -52 72 -121", 50),
        "tilde": ("M-109 -86C-35 -195 17 -12 115 -122", 62),
        "hook": ("M-51 -149Q77 -200 35 -113L-4 -67", 56),
        "narrow": ("M-65 -107V-104 M65 -107V-104", 73),
        "umlaut": ("M-89 -107V-104 M91 -107V-104", 86),
        "dot": ("M0 817V820", 99),
        "horn": ("M-37 62Q55 37 43 -81", 72),
    }
    for tag, (path, thick) in shapes.items():
        part = child(defs, "g", id=tag)
        stroke(part, path, thick)
    # Reuse the same drawing for the old letter and its accented variants.
    # Keep the entire existing width and local transform inside the definition.
    refs = {}

    def accented(c, base):
        original = drawings[base]
        key = original.get("data-chars")[0]
        if key not in refs:
            ref = "body-" + str(ord(key))
            refs[key] = ref
            item = child(defs, "g", id=ref)
            for piece in list(original):
                original.remove(piece)
                item.append(piece)
            child(original, "use", href="#" + ref)
        width = int(original.get("data-width"))
        group = add(c, width)
        child(group, "use", href="#" + refs[key])
        return group, width

    # Precomposed forms are explicit drawings. Include intermediate forms
    # for the canonical spellings a shaper can compose in more than one step.
    tags = {
        "\u0301": "acute",
        "\u0300": "grave",
        "\u0302": "hat",
        "\u0306": "bowl",
        "\u0303": "tilde",
        "\u0309": "hook",
        "\u0308": "umlaut",
        "\u0323": "dot",
        "\u031b": "horn",
    }
    forms = (
        "άέήίόύώϊϋ"
        + "àáâăãảạấầậắằặèéêẻẹếềệòóôõỏọốồộơớờợùúũủụưứừựỳý"
        + "ÁÂẠẬÉÊẸỆÓÔỌỘỐÚƯíìịĩ"
    )
    for c in forms:
        base, *marks = unicodedata.normalize("NFD", c)
        group, width = accented(c, base)
        if base == "i":
            # Erase the original dot before positioning a tone.
            child(group, "rect", x=1, y=0, width=222, height=150, fill="white")
        center = width // 2
        y = 197 if c.islower() else 0
        for mark in marks:
            tag = tags[mark]
            x = center + 12
            offset = y
            if c == "ĩ":
                tag, x = "short-tilde", center
            if c == "ϊ":
                tag, x = "narrow", center
            if tag == "dot":
                x, offset = center - 5, 0
            elif tag == "horn":
                x = width - 89
            elif len(marks) == 2 and tag in ("acute", "grave"):
                x += 132 if tag == "acute" else -132
                offset -= 58 if c.islower() else 41
            child(group, "use", href="#" + tag, x=x, y=offset)
    for c in "ΆΈΉΊΌΎΏ":
        base = unicodedata.normalize("NFD", c)[0]
        group, width = accented(c, base)
        group.set("data-width", str(width + 130))
        group[0].set("x", "130")
        child(group, "use", href="#acute", x=84, y=137)
    crossed, _ = accented("Đ", "D")
    stroke(crossed, "M44 340H244", 80)
    small, w = accented("đ", "d")
    stroke(small, f"M{w - 201} 106H{w - 34}", 65)
    return ET.tostring(root, encoding="unicode")


if __name__ == "__main__":
    print(extend(Path(sys.argv[1]).read_text()))
