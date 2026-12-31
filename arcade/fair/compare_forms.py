"""Offline regression check for a Glyphry handoff and its matching Thistlewax TTF.

Run with python3 -B compare_forms.py HANDOFF.html PROJECT.
Requires glyphry on PATH, FontTools, Playwright and Chromium.
"""

import argparse
import base64
import itertools
import json
import shutil
import subprocess
import unicodedata
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright


# Missing letters, mark order, double accents and compatibility lookalikes.
ABSENT = [
    "ấ",
    "â\u0301",
    "a\u0302\u0301",
    "Ẹ",
    "E\u0323",
    "Ọ",
    "O\u0323",
    "Ả",
    "Ạ",
    "Ṫ",
    "T\u0307",
    "ỹ",
    "ũ\u0301",
    "ș\u0302",
    "Ă\u0301",
    "Ś",
    "A\u0301\u0302",
    "ι\u0301\u0308",
    "e\u0301\u0302",
    "u\u0302\u0308",
    "e\u0301\u0301",
    "é\u0301",
    "o\u0302\u0302",
    "A\u0307",
    "Q\u0302",
    "q\u0323",
    "Ł\u0301",
    "\u0301",
    "㍿",
    "ﬃ",
    "Ａ",
    "ⓔ",
    "©",
    "ß",
    "ж",
]
LABELS = [
    "Việt",
    "Vie\u0323\u0302t",
    "Vie\u0302\u0323t",
    "Viẹ\u0302t",
    "Viê\u0323t",
    "VIỆT",
    "VIE\u0323\u0302T",
    "VIẸ\u0302T",
    "VIÊ\u0323T",
    "Zoë",
    "Zoe\u0308",
    "Åna",
    "A\u030ana",
    "\u212bna",
    "\u1f71να",
    "Łéo",
    "Łe\u0301o",
    "Łe\u0341o",
    "Q\u0302na",
    "T-Việt",
    "T-Vie\u0323\u0302t",
    "O'Zoe\u0308",
    "O’Zoe\u0308",
    "É-A\u030a",
    "E\u0301-A\u030a",
    "To\u0302\u0309",
    "Tô\u0309",
    "Tổ",
    "Ti\u0301",
    "A\u0300T",
    "\u212ae\u0301",
    "Ο\u0308λ",
    "ΆΤ",
    "Α\u0301Τ",
    "A\u212bA",
    "AAA\u0301A",
    "AẠA",
    "ẠÁ\u0323",
    "Thử",
    "E\u0301É",
    "A\u030aÅA",
]


def nfd(text):
    return unicodedata.normalize("NFD", text)


def canonical_spellings(cmap):
    """Reverse canonical decompositions independently of the proof and shaper."""
    parts = defaultdict(set)
    for cp in range(0x110000):
        char = chr(cp)
        decomp = unicodedata.decomposition(char)
        if decomp and not decomp.startswith("<"):
            parts[nfd(char)].add(char)

    def partitions(text):
        if not text:
            yield ""
            return
        for end in range(1, len(text) + 1):
            for head in parts[text[:end]]:
                for tail in partitions(text[end:]):
                    yield head + tail

    variants = set()
    for cp in cmap:
        full = nfd(chr(cp))
        if len(full) > 3:
            raise SystemExit("Expected a starter with at most two marks.")
        for char in full:
            parts[char].add(char)
        for order in itertools.permutations(full[1:]):
            for spelling in partitions(full[0] + "".join(order)):
                if nfd(spelling) == full:
                    variants.add(spelling)
    return sorted(variants)


def reviewed_samples(project, samples, font):
    # The batch command uses the actual shaping engine and the exact text
    # typed by each guest. Require the browser to test those same font bytes.
    result = subprocess.check_output(
        ["glyphry", "sheet", project, "--samples", "-"],
        input=json.dumps(samples, ensure_ascii=False).encode(),
    )
    info = json.loads(result)
    assert info["sha256"] == sha256(font.read_bytes()).hexdigest()
    assert info["samples"]["checked"] == len(samples)
    return info["samples"]["lines"]


# Exercise the real input handler. Separate raw nodes bypass its missing-glyph
# boxes, letting Chromium tell us which fonts would actually draw each string.
PROBE = """
async samples => {
    const input = document.querySelector('#title');
    const preview = document.querySelector('#sample');
    const warning = document.querySelector('#warning');
    const grid = document.createElement('div');
    grid.id = 'probes';
    grid.className = 'face';
    grid.style.cssText = `
        position:fixed; inset:0; display:grid; grid-template-columns:repeat(16,1fr);
        font-size:16px; white-space:pre;
    `;
    const results = samples.map(text => {
        input.value = text;
        input.dispatchEvent(new Event('input', {bubbles: true}));
        const accepted = !preview.querySelector('.missing');
        const valid = warning.hidden === accepted &&
            (!accepted || preview.textContent === text);
        const raw = document.createElement('div');
        raw.textContent = text;
        grid.append(raw);
        return [accepted, valid];
    });
    document.body.prepend(grid);
    await document.fonts.ready;
    await new Promise(resolve =>
        requestAnimationFrame(() => requestAnimationFrame(resolve)));
    return results;
}
"""


def browser_results(html, ttf, family, samples):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True, viewport={"width": 1760, "height": 1400})
        page.set_content(html.read_text(encoding="utf-8"))
        page.wait_for_selector("#sample.face")
        embedded = page.evaluate("JSON.parse(document.querySelector('#data').textContent).font")
        if base64.b64decode(embedded) != ttf.read_bytes():
            raise SystemExit("The handoff embeds a different font.")
        proof = page.evaluate(PROBE, samples)
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        nodes = session.send("DOM.querySelectorAll", {"nodeId": root, "selector": "#probes > div"})[
            "nodeIds"
        ]
        results = []
        for number, node in enumerate(nodes, 1):
            fonts = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            if not fonts:
                raise SystemExit(f"No rendered font information for case {number}.")
            results.append(all(f["isCustomFont"] and f["familyName"] == family for f in fonts))
        browser.close()
        return proof, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    ttf = args.project / "Thistlewax.ttf"
    with TTFont(ttf) as font:
        canonical = canonical_spellings(font.getBestCmap())
        family = font["name"].getBestFamilyName()
    samples = canonical + ABSENT + LABELS
    assert len(samples) == 552 and len(canonical) == 476
    lines = reviewed_samples(args.project, samples, ttf)
    proof, rendered = browser_results(args.handoff, ttf, family, samples)
    failures = defaultdict(list)
    for number, (sample, (accepted, valid), drawn) in enumerate(
        zip(samples, proof, rendered, strict=True), 1
    ):
        if not valid:
            failures["preview changed text or gave inconsistent warning"].append(number)
        if accepted != drawn:
            issue = "proof false positives" if accepted else "proof false negatives"
            failures[issue].append(number)
        line = lines[number - 1]
        assert line["label"] == number
        if line.get("shaped") != drawn:
            failures["shaping disagrees with Chromium"].append(number)
        if line["supported"] != drawn:
            failures["sheet disagrees with Chromium"].append(number)
        if sample in ABSENT and drawn:
            failures["unexpected control coverage"].append(number)

    assert sum(rendered[: len(canonical)]) == 400 and sum(rendered) == 432
    for cluster, intermediate in [("E\u0323\u0302", "U+1EB8"), ("O\u0323\u0302", "U+1ECC")]:
        (gap,) = lines[samples.index(cluster)]["gaps"]
        assert gap["missing_intermediate"] == intermediate
    print(
        f"{len(samples)} cases, {len(canonical)} canonical, "
        f"{sum(rendered)} fully drawn by the font."
    )
    for reason, indices in failures.items():
        print(f"{reason}: {len(indices)} (first case {indices[0]})")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
