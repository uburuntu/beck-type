import json
import subprocess
from pathlib import Path

from .letters import glyphs


def svg(key, width, d):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="1180" viewBox="0 -280 {width} 1180">\n  <title>Leaflet • {key}</title>\n  <path fill-rule="evenodd" d="{d}"/>\n</svg>\n'


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build(project):
    subprocess.run(["glyphry", "init", project, "Leaflet", "--outline"], check=True)
    (project / "art" / "A.svg").unlink()
    (project / "art" / "zero.svg").unlink()
    (project / "diamond.svg").unlink()
    outlines = json.loads((project / "outline.json").read_text())
    settings = json.loads((project / "project.json").read_text())
    outlines.update(
        page={"top": -280, "height": 1180, "baseline": 700},
        ascent=980,
        descent=-200,
        cap_height=700,
        space=205,
        drawings={},
    )
    for key, (width, d) in glyphs.items():
        name = f"{ord(key[0]):04X}.svg"
        outlines["drawings"][key] = name
        (project / "art" / name).write_text(svg(key, width, d))
    settings["required"] = " " + "".join(glyphs)
    settings["tabular"] = "0123456789" if "0" in glyphs else ""
    kp = {
        "AV": -101,
        "VA": -99,
        "AY": -48,
        "YA": -88,
        "AT": -55,
        "TA": -60,
        "TE": -10,
        "WA": -32,
        "AW": -27,
        "PA": -56,
        "FA": -46,
        "RA": -9,
        "LA": -7,
        "LT": -65,
        "LY": -52,
        "TO": -16,
        "LO": -12,
        "YO": -30,
        "FO": -8,
        "OT": -14,
        "CO": -9,
        "TI": -7,
        "VI": -5,
        "ТА": -60,
        "АТ": -55,
        "РА": -56,
        "ТО": -16,
        "ОТ": -14,
        "СО": -9,
        "ГА": -50,
        "ГО": -22,
        "ЛТ": -18,
        "УА": -47,
        "УО": -22,
        "ТЛ": -43,
        "АЛ": -10,
        "АК": -9,
        "ЕГ": -11,
    }
    outlines["kern"] = {
        pair: val for pair, val in kp.items() if set(pair) <= set(settings["required"])
    }
    dump(project / "outline.json", outlines)
    dump(project / "project.json", settings)
    (project / "README.md").write_bytes(Path(__file__).with_name("PROJECT.md").read_bytes())
