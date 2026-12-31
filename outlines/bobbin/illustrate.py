"""Set the title and button from the compiled face, without a system font."""

from pathlib import Path
import json, re, sys, subprocess, math

root = Path(__file__).resolve().parent
font = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir()


def set_text(text, width, center, baseline, arch=0):
    shaped = json.loads(subprocess.check_output(["glyphry", "paths", font, text]))
    assert not (shaped["shaped_missing"] or shaped["unrendered"] or shaped["script_conflicts"])
    (out / (text + ".json")).write_text(json.dumps(shaped, ensure_ascii=False, indent=2) + "\n")
    glyphs = shaped["glyphs"]
    advance = sum(g["advance"] for g in glyphs)
    scale = width / advance
    offset = center - width / 2
    ink, lights, cavities = [], [], []
    for g in glyphs:
        path = shaped["paths"][str(g["id"])]
        assert path and g["x_offset"] == 0 and g["y_offset"] == 0
        # Use shaped x origins, rotating each whole cluster along the title arc.
        x = offset + g["x"] * scale
        cx = x + g["advance"] * scale / 2
        d = (cx - center) / (width / 2)
        y = baseline + arch * d * d
        angle = math.degrees(math.atan(4 * arch * d / width))
        t = f"rotate({angle:.4f} {cx:.3f} {y:.3f}) translate({x:.3f} {y:.3f}) scale({scale:.8f} {-scale:.8f})"
        ink.append(f'<path transform="{t}" d="{path}"/>')
        # Pick only the upper glint and dot. Reuse their contours exactly in cream.
        if arch:
            glints = []
            counters = []
            for contour in path.split("M")[1:]:
                coords = [float(a) for a in re.findall(r"-?\d+\.?\d*", contour)]
                if min(coords[1::2]) > 460 and max(coords[1::2]) > 550:
                    glints.append("M" + contour)
                elif max(coords[1::2]) < 560:
                    counters.append("M" + contour)
            assert len(glints) == 2
            if counters:
                cavities.append(f'<path transform="{t}" d="{"".join(counters)}"/>')
            lights.append(f'<path transform="{t}" d="{"".join(glints)}"/>')
    return "\n".join(ink), "\n".join(lights), "\n".join(cavities)


for code, title, button in [("en", "BOBBIN", "PLAY"), ("ru", "БОБИНА", "ИГРАТЬ")]:
    ink, highlights, cavities = set_text(title, 1050, 800, 262, 54)
    cta, _, _ = set_text(button, 278, 453, 636) if code == "en" else set_text(button, 309, 449, 626)
    page = (root / "screen-source.svg").read_text()
    page = page.replace("<!-- BEAVER -->", (root / "beaver.svg").read_text())
    page = (
        page.replace("@@TITLE@@", title)
        .replace("@@PLAY@@", button)
        .replace("<!-- TITLE -->", ink)
        .replace("<!-- BUTTON -->", cta)
        .replace("<!-- GLINTS -->", highlights)
    )
    if code == "ru":
        page = page.replace(
            'd="M222 563Q222 551 237 556L289 587Q304 597 289 606L237 636Q222 641 222 627Z"',
            'd="M213 568Q213 556 226 561L271 587Q286 596 271 605L226 630Q213 635 213 622Z"',
        )
    page = page.replace("<!-- COUNTERS -->", cavities).replace(
        "<!-- BORDER -->", (root / "bank.svg").read_text()
    )
    (out / f"{code}.svg").write_text(page)
