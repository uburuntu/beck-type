# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "fonttools==4.61.1"]
# ///
"""Check hinted FreeType ink against a tightly cropped line. Keep proofs private."""

import argparse
import json
import math
import subprocess
from pathlib import Path
from unicodedata import normalize

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFont, features


def mask(font, text, language):
    raw, (_, y) = font.getmask2(text, mode="L", anchor="ls", language=language)
    if not all(raw.size):
        return None
    image = Image.frombytes("L", raw.size, bytes(raw))
    if not (box := image.getbbox()):
        return None
    return image.crop(box), y + box[1]


def clipped(image, y, top, bottom):
    # A separate mark can fall entirely outside the cell.
    lost = image.copy()
    first, last = max(0, -top - y), min(image.height, bottom - y)
    if first < last:
        lost.paste(0, (0, first, image.width, last))
    return lost


def outside(image, y, top, bottom):
    """Amount of ink a tight crop would discard, with peak opacity out of 255."""
    upper = max(0, -top - y)
    lower = max(0, y + image.height - bottom)
    if not upper and not lower:
        return None
    excess = clipped(image, y, top, bottom)
    return {
        "above": upper,
        "below": lower,
        "peak": excess.getextrema()[1],
        "pixels": sum(excess.histogram()[1:]),
    }


def face(path, px, coordinates):
    font = ImageFont.truetype(path, px, layout_engine=ImageFont.Layout.RAQM)
    if coordinates:
        font.set_variation_by_axes(list(coordinates.values()))
    return font


def scan(path, words, report, px, language, coordinates=None):
    font = face(path, px, coordinates)
    metrics = report["line_metrics"]
    top = math.ceil(metrics["ascent"] * px / report["upem"])
    bottom = math.ceil(-metrics["descent"] * px / report["upem"])
    skip = set(report["incomplete"])
    issues, blank = [], []
    padding = {"above": 0, "below": 0}
    for i, text in enumerate(words, 1):
        if i in skip:
            continue
        # Count each sample once, retaining the worst spelling for inspection.
        forms = {
            "input": text,
            "nfc": normalize("NFC", text),
            "nfd": normalize("NFD", text),
        }
        seen, estimates = set(), []
        for name, form in forms.items():
            if form in seen:
                continue
            seen.add(form)
            result = mask(font, form, language)
            if result is None:
                blank.append([i, name])
                continue
            if risk := outside(*result, top, bottom):
                estimates.append({"sample": i, "form": name, **risk})
                # A label's worst spelling may only cross one edge.
                # Keep the maximum for each edge over *all* spellings.
                for edge, current in padding.items():
                    padding[edge] = max(current, risk[edge])
        if estimates:
            issues.append(max(estimates, key=severity))
    issues.sort(key=severity, reverse=True)
    return {
        "top": top,
        "bottom": bottom,
        "padding": padding,
        "blank": blank,
        "outside": issues,
    }


def severity(item):
    return max(item["above"], item["below"]), item["peak"], item["pixels"]


def proof(path, words, report, destination):
    """Magnify the worst visible loss per size. Do not rerasterize at a new size."""
    ink, green, red = "#172f37", "#076763", "#bd330a"
    paper = Image.new("RGB", (1120, 142 + 204 * len(report["sizes"])), "#f4f2e9")
    draw = ImageDraw.Draw(paper)

    def caption(x, y, text, size=19, color=ink):
        draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)

    caption(38, 20, "FreeType    /    Line fit", 34)
    if coordinates := report["coordinates"]:
        location = "    ".join(f"{k} {v:g}" for k, v in coordinates.items())
        caption(530, 30, location if len(location) <= 43 else location[:40] + "…", 19)
    caption(
        38,
        72,
        "White marks the tight line box. Enlarged pixels keep their original coverage.",
    )
    caption(
        38,
        101,
        "Red ink would be lost in a crop. A browser can leave more space.",
        color=red,
    )
    for row, (px, result) in enumerate(report["sizes"].items()):
        y = 142 + 204 * row
        draw.line((38, y, 1080, y), fill="#bebab1")
        issues = result["outside"]
        caption(38, y + 22, f"{px} px", 34)
        caption(38, y + 78, f"{len(issues)} outside", 22, red if issues else green)
        omitted = len(report["incomplete"])
        caption(38, y + 111, f"{report['checked'] - omitted} checked")
        pad = result["padding"]
        caption(38, y + 147, f"Pad +{pad['above']} top, +{pad['below']} bottom", 18)
        if not issues:
            caption(265, y + 59, "No measured pixels beyond the line", 25, green)
            caption(
                265,
                y + 106,
                f"{omitted} incomplete samples skipped    /    {len(result['blank'])} empty renderings",
            )
            continue
        first = issues[0]
        text = words[first["sample"] - 1]
        if first["form"] != "input":
            text = normalize(first["form"].upper(), text)
        font = face(path, px, coordinates)
        image, offset = mask(font, text, report["language"])
        upper, lower = result["top"], result["bottom"]
        # Keep the strongest lost pixel inside the detail, even on long lines.
        lost = clipped(image, offset, upper, lower)
        x = lost.tobytes().index(first["peak"]) % image.width
        top, bottom = min(offset, -upper) - 2, max(lower, offset + image.height) + 2
        scale = max(1, min(10, 136 // (bottom - top)))
        width = 816 // scale
        left = max(0, min(x - width // 2, image.width - width))
        patch = Image.new("RGB", (width, bottom - top), "#edd7c5")
        patch.paste("#ffffff", (0, -upper - top, width, lower - top))
        patch.paste(
            ink,
            (-left, offset - top, image.width - left, offset - top + image.height),
            ImageChops.subtract(image, lost),
        )
        patch.paste(
            red,
            (-left, offset - top, image.width - left, offset - top + image.height),
            lost,
        )
        detail = patch.resize(
            (patch.width * scale, patch.height * scale), Image.Resampling.NEAREST
        )
        if detail.height > 136:
            peak_y = lost.tobytes().index(first["peak"]) // image.width + offset - top
            shift = max(0, min(peak_y - 68, detail.height - 136))
            detail = detail.crop((0, shift, detail.width, 136 + shift))
        paper.paste(detail, (265, y + 19))
        caption(
            265,
            y + 161,
            f"#{first['sample']}    /    {first['form'].upper()}    /    {first['above']} px above    /    {first['below']} px below    /    peak {first['peak']} of 255    /    {scale}x detail",
        )
    with destination.open("xb") as stream:
        paper.save(stream, format="PNG")


def check(path, samples, language, sizes, destination=None, *, axes=()):
    if not features.check("raqm"):
        raise ValueError("choose Pillow with Raqm for shaped text")
    raw = samples.read_bytes()
    command = ["glyphry", "inspect", path, "--samples", "-", "--language", language]
    for axis in axes:
        command.extend(["--axis", axis])
    report = json.loads(subprocess.check_output(command, input=raw))
    # Pillow takes coordinates in fvar order. A serialized map is sorted
    # by tag and may silently select a completely different instance.
    coordinates = {}
    if report["axes"]:
        with TTFont(path) as source:
            for axis in source["fvar"].axes:
                tag = str(axis.axisTag)
                coordinates[tag] = report["axes"][tag]["value"]
    words = [r["text"] if isinstance(r, dict) else r for r in json.loads(raw)]
    result = {
        k: report[k]
        for k in (
            "sha256",
            "samples_sha256",
            "checked",
            "incomplete",
            "outside_line",
            "language",
        )
    }
    result.update(freetype=features.version("freetype2"), raqm=features.version("raqm"))
    result["coordinates"] = coordinates
    result["sizes"] = {
        px: scan(path, words, report, px, language, coordinates) for px in sizes
    }
    result["padding"] = {
        edge: max(row["padding"][edge] for row in result["sizes"].values())
        for edge in ("above", "below")
    }
    if destination:
        proof(path, words, result, destination)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("samples", type=Path)
    parser.add_argument("language")
    parser.add_argument("sizes", type=int, nargs="+")
    parser.add_argument("--proof", type=Path)
    parser.add_argument("--axis", action="append", default=[], metavar="TAG=VALUE")
    args = parser.parse_args()
    if len(args.sizes) > 12 or not all(8 <= n <= 128 for n in args.sizes):
        parser.error("choose up to twelve reading sizes from 8 to 128 px")
    print(
        json.dumps(
            check(
                args.font,
                args.samples,
                args.language,
                args.sizes,
                args.proof,
                axes=args.axis,
            ),
            indent=2,
        )
    )
