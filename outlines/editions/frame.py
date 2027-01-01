"""Compare frozen revisions with Inter at matched lowercase height and fixed width."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from replay import HERE, run, save

INTER = HERE.parents[1] / "vendor/inter/roman.ttf"
COPY = {
    "Crema": {
        "en": [
            "Ember Grove",
            "Cinder Bloom",
            "Night Fig",
            "Honey Lantern",
            "Mulberry Pier",
            "Rain on Slate",
            "Winter Orchard",
            "Plum Coast",
        ],
        "ru": [
            "Лесной орех",
            "Кедровый мёд",
            "Тихая бухта",
            "Янтарный сад",
            "Ягодный дым",
            "Тёплый вечер",
            "Вишня и лёд",
            "Мягкий свет",
        ],
    },
    "Lintel": {
        "en": [
            "Roof terrace at dusk",
            "A court of pale brick",
            "Side entrance",
            "West stair landing",
            "Window above the hall",
            "Garden wall detail",
            "View from the bridge",
            "South elevation",
        ],
        "ru": [
            "Окно над входом",
            "Фрагмент стены",
            "Вид на север",
            "Дом у набережной",
            "Кирпичная арка",
            "Лестница во дворе",
            "Тень от балкона",
            "План первого этажа",
        ],
    },
}


def check(page, root, name, lang, lines):
    size, measure = (48, 300) if name == "Crema" else (32, 280)
    sample = root / f"{name}-{lang}.json"
    save(sample, lines)
    files = [root.parent / name / "reopened" / f"{name}.ttf", INTER]
    html = sample.with_suffix(".html")
    report = run(
        "audition",
        *files,
        "--language",
        lang,
        "--samples",
        sample,
        "--match-height",
        "x",
        "--measure",
        str(measure),
        "--sizes",
        str(size),
        "--proof",
        html,
    )
    save(root / f"{name}-{lang}-report.json", report)
    page.goto(html.as_uri())
    page.locator("#mode").click()
    page.evaluate("document.fonts.ready")
    rows = page.locator("#sheet .specimen").evaluate_all(
        """els=>els.map(e=>[+e.style.fontFamily.slice(7),parseFloat(getComputedStyle(e).fontSize),e.getBoundingClientRect().width,e.parentElement.clientWidth])"""
    )
    heights = set()
    error = 0
    exceeded = []
    assert len(rows) == len(lines) * 2
    for i, (idx, px, width, slot) in enumerate(rows):
        j = i // 2
        desc = report["fonts"][idx]
        assert slot == measure
        heights.add(round(px * desc["height_units"] / desc["units_per_em"], 3))
        expected = desc["advances"][j] * px / desc["units_per_em"]
        error = max(error, abs(width - expected))
        assert abs(width - expected) < 0.12, (idx, j, lines[j], width, expected)
        expected_clips = {row["sample"] for row in desc["overflow"]}
        assert (width > measure) == (j + 1 in expected_clips), (
            idx,
            j,
            lines[j],
            width,
            expected_clips,
        )
        if width > measure:
            exceeded.append([idx + 1, j + 1])
    assert len(heights) == 1
    for idx, desc in enumerate(report["fonts"]):
        fit = desc["fit"]
        assert fit["left_padding"] == 0
        widths = page.locator("#sheet .specimen").evaluate_all(
            """(els,[idx,px])=>{
           const rows=els.filter(e=>e.style.fontFamily==="Reading"+idx);
           return [px,px+1].map(s=>Math.max(...rows.map(e=>{
              const old=e.style.fontSize;
              e.style.fontSize=s+"px";
              const w=e.getBoundingClientRect().width;
              e.style.fontSize=old;
              return w
           })))
        }""",
            [idx, fit["css_px"]],
        )
        assert widths[0] <= measure and widths[1] > measure, (fit, widths)
        print(name, lang, idx, fit)

    page.locator("#reveal").click()
    assert page.locator("#sheet .identity").filter(
        has_text="exceeds by"
    ).count() == len(exceeded)
    print(
        name,
        lang,
        "height",
        heights,
        "overflow",
        exceeded,
        "max error",
        round(error, 3),
    )
    return [sum(r[0] == n for r in exceeded) for n in (1, 2)]


def trial(folder):
    root = folder / "frames"
    root.mkdir()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        results = {
            f"{name}-{lang}": check(page, root, name, lang, lines)
            for name, by_language in COPY.items()
            for lang, lines in by_language.items()
        }
        save(root / "results.json", results)
        browser.close()


if __name__ == "__main__":
    trial(Path(sys.argv[1]).resolve())
