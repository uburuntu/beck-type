"""Export private image-only reading sheets. Keep the key with the organizer."""

import argparse
import base64
import hashlib
import json
import random
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

# Paragraphs previously absent from both proof sets.
COPY = [
    (
        "en",
        "Fold in the oats and pistachios. Press the mixture into a square tin and bake for 18 minutes. Leave it to cool before you cut it into bars.",
        "120 g oats · 55 g nuts · 180 °C",
    ),
    (
        "ru",
        "Замочите горох на ночь. Утром промойте его и залейте чистой водой. Варите на слабом огне до мягкости. Добавьте щепотку зиры.",
        "240 г гороха · 1 л воды · 8 порций",
    ),
    (
        "en",
        "Halve the figs and lay them in a shallow dish. Whisk the oil with orange zest. Spoon it over the fruit just before serving.",
        "8 figs · 15 ml oil · 1 orange",
    ),
    (
        "ru",
        "Уложите яблоки на противень. Смешайте мёд и тёртый имбирь. Полейте яблоки и запекайте около получаса. Подавайте тёплыми.",
        "6 яблок · 40 г мёда · 170 °C",
    ),
    (
        "en",
        "Rinse the rice twice and drain well. Stir in the chilli and lime juice. Let the bowl stand for five minutes, then add the mint.",
        "300 g rice · 2 limes · ½ tsp salt",
    ),
    (
        "ru",
        "Растопите масло и всыпьте муку. Помешивайте ещё минуту. Тонкой струйкой влейте молоко и доведите соус до кипения.",
        "30 г масла · 30 г муки · 500 мл молока",
    ),
]
# Each row tests the same distinction with three different strings.
CODES = [
    ("I1ll8", "l1Iil", "1Il1l"),
    ("O065B", "0OB80", "B800O"),
    ("З3З85", "3З8З3", "833З8"),
    ("ЁЕЙИ7", "ЕЁИЙ1", "ИЙЁЕ4"),
    ("щшцп9", "цщпш8", "шпцщ5"),
    ("S58SB", "8S5BS", "B5S85"),
    ("0,18 г", "8,10 г", "1,08 г"),
    ("15 ml", "51 ml", "11 ml"),
    ("04–06", "07–09", "02–03"),
]
STYLES = """
body{width:1056px;margin:0;color:#101010;background:white;text-rendering:geometricPrecision;font-synthesis:none}
main{padding:22px}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:32px;border-bottom:1px solid #ccc;padding:12px 0}
p{margin:0;font:14px/22px sans-serif;color:#626262}
strong{font:14px/22px monospace;color:#6a6363;display:block}
article{font-size:17px;line-height:25px}
section.line{grid-template-columns:60px repeat(3,1fr);padding:10px 0}
section.head{padding:0 0 10px}
"""


class Trial:
    def __init__(self, browser, output, fonts, seed, rotation):
        self.random = random.Random(seed)
        self.rotation = rotation
        self.key = {"seed": seed, "rotate": rotation, "chromium": browser.version}
        self.identities = {}
        self.digests = {}
        self.key["sha256"] = self.digests
        self.output = output
        self.page = browser.new_page(
            viewport={"width": 1056, "height": 200}, offline=True
        )
        self.sizes = {}
        self.coverage = {}
        self.css = STYLES
        for name, path in fonts.items():
            content = path.read_bytes()
            self.digests[name] = hashlib.sha256(content).hexdigest()
            data = base64.b64encode(content).decode()
            self.css += (
                f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{data})}}"
            )
            with TTFont(path) as font:
                self.identities[name] = font["name"].getDebugName(6)
                cmap = font.getBestCmap()
                x = font["glyf"][cmap[ord("x")]]
                self.sizes[name] = (x.yMax - x.yMin) / font["head"].unitsPerEm
                self.coverage[name] = set(map(chr, cmap))
        self.key["x_heights"] = self.sizes
        self.cdp = self.page.context.new_cdp_session(self.page)
        self.cdp.send("DOM.enable")
        self.cdp.send("CSS.enable")

    def render(self, name, rows, keys):
        self.page.set_content(
            "<style>" + self.css + "</style><main>" + rows + "</main>"
        )
        self.page.evaluate("document.fonts.ready")
        assert self.page.evaluate(
            "Array.from(document.querySelectorAll('article')).every(n=>n.scrollWidth<=n.clientWidth)"
        )
        cdp = self.cdp
        root = cdp.send("DOM.getDocument")["root"]["nodeId"]
        nodes = cdp.send(
            "DOM.querySelectorAll", {"nodeId": root, "selector": "article"}
        )["nodeIds"]
        families = self.page.locator("article").evaluate_all(
            "nodes => nodes.map(n => n.style.fontFamily)"
        )
        assert nodes
        for node, family in zip(nodes, families, strict=True):
            actual = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            assert (
                len(actual) == 1
                and actual[0]["isCustomFont"]
                and actual[0]["postScriptName"] == self.identities[family]
            ), (family, actual)
        self.page.screenshot(path=self.output / (name + ".png"), full_page=True)
        self.key[name] = keys

    def item(self, face, size, text, language):
        missing = set(text) - self.coverage[face]
        assert not missing, (face, missing)
        return f'<article lang="{language}" style="font-family:{face};font-size:{size:.3f}px">{escape(text)}</article>'

    def order(self, names):
        order = self.random.sample(names, 3)
        # Preserve the sample and text across reviewers. Move each treatment
        # to a different column, even in the three balanced recipe rows.
        if isinstance(names[0], str):
            return order[self.rotation :] + order[: self.rotation]
        return order

    def recipes(self, names):
        for p in range(2):
            rows = ""
            keys = []
            # Three balanced row orders per language pair of sheets.
            columns = self.order(names)
            offsets = self.order([0, 1, 2])
            for row, shift in enumerate(offsets):
                order = columns[shift:] + columns[:shift]
                keys.append(order)
                lang, copy, measure = COPY[3 * p + row]
                rows += "<section>"
                for label, face in zip("ABC", order, strict=True):
                    px = 17 if p == 0 else 17 * self.sizes[names[0]] / self.sizes[face]
                    rows += (
                        f"<div><strong>{row + 1}{label}</strong>"
                        + self.item(face, px, copy, lang)
                        + "<br>"
                        + self.item(face, px, measure, lang)
                        + "</div>"
                    )
                rows += "</section>"
            self.render(f"recipe{p + 1}", rows, keys)

    def codes(self, names):
        rows = ""
        keys = []
        for row, strings in enumerate(CODES, 1):
            order = self.order(names)
            rows += "<section>"
            for label, face, text in zip("ABC", order, strings, strict=True):
                name = f"{row}{label}"
                keys.append([name, face, text])
                lang = "ru" if 3 <= row <= 5 or row == 7 else "en"
                rows += (
                    f"<div><strong>{name}</strong>"
                    + self.item(face, 17, text, lang)
                    + "</div>"
                )
            rows += "</section>"
        self.render("codes", rows, keys)

    def spacing(self, folder, name, nums, size):
        for lang in ["en", "ru"]:
            words = json.loads((folder / f"{lang}.json").read_bytes())
            report = json.loads((folder / f"{lang}-report.json").read_bytes())
            for i, style in zip(nums, ("Plain", "Hand", "Optical"), strict=True):
                assert report["fonts"][i - 1]["sha256"] == self.digests[name + style]
            assert len(words) == report["samples"]
            eligible = [
                i
                for i, sets in enumerate(report["groups"])
                if sum(bool(set(nums) & set(group)) for group in sets) == 3
            ]
            indices = self.random.sample(eligible, 12)
            rows = (
                '<section class="line head"><p></p><p>A</p><p>B</p><p>C</p></section>'
            )
            keys = []
            for j, i in enumerate(indices, 1):
                choices = self.order(["Plain", "Hand", "Optical"])
                rows += f'<section class="line"><strong>{j}</strong>'
                for style in choices:
                    rows += self.item(name + style, size, words[i], lang)
                keys.append([i + 1, words[i], choices])
                rows += "</section>"
            self.render(f"{name}-{lang}", rows, keys)


def main(output, sorrel, kovrik, control, spacing, packet, seed, rotate):
    output.mkdir()
    images = output / "images"
    images.mkdir()
    fonts = {"Sorrel": sorrel, "Kovrik": kovrik, "Reference": control}
    names = list(fonts)
    for style, d, e in [
        ("Plain", "plain", "plain"),
        ("Hand", "designer", "approved"),
        ("Optical", "optical", "full"),
    ]:
        fonts["Kitchen" + style] = spacing / d / "Sorrel.ttf"
        fonts["Garden" + style] = packet / e / "Cotyl.ttf"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        trial = Trial(browser, images, fonts, seed, rotate)
        trial.codes(names)
        trial.recipes(names)
        trial.spacing(spacing, "Kitchen", [1, 2, 4], 17)
        trial.spacing(packet, "Garden", [1, 6, 4], 22)
        (output / "key.json").write_text(
            json.dumps(trial.key, ensure_ascii=False, indent=2) + "\n"
        )
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("output", "sorrel", "kovrik", "control", "spacing", "packet"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("--rotate", choices=[0, 1, 2], default=0, type=int)
    main(**vars(parser.parse_args()))
