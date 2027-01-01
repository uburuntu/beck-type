"""Test chosen lookalikes against FreeType and verify the displayed pixels."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from replay import HERE, run, similarity


def measure(root):
    pairs = json.loads((HERE / "lookalikes.json").read_bytes())
    data = {}
    for name in ["rounded", "narrow", "recipient"]:
        font = root / name / "Shoal.ttf"
        result = run(
            "distinguish",
            font,
            "--language",
            "ru",
            "--proof",
            root / f"{name}.html",
            samples=pairs,
        )
        assert result["checked"] == len(pairs) and result["skipped"] == 0
        assert "Щар" not in json.dumps(result, ensure_ascii=False)
        data[name] = result
        for row in result["pairs"][0]["readings"]:
            score = row["phases"][0]["overlap"]
            assert abs(score - similarity(font, row["px"])) < 0.03, (name, row)
        # A legitimate shared shape. The Unicode spelling still matters.
        shared = result["pairs"][pairs.index(["р", "p"])]
        assert all(p["identical"] for r in shared["readings"] for p in r["phases"])
    for old, new in zip(
        data["rounded"]["pairs"][0]["readings"],
        data["narrow"]["pairs"][0]["readings"],
        strict=True,
    ):
        assert (
            min(p["overlap"] for p in old["phases"])
            > max(p["overlap"] for p in new["phases"]) + 0.07
        )
    run(
        "distinguish",
        root / "recipient/Shoal.ttf",
        "--proof",
        root / "missing.html",
        samples=[["Щар", "Шар"], ["Я", "Ω"], ["<b>", "x"]],
    )
    return data


def view(root, browser, data):
    page = browser.new_page(offline=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    for width in [320, 1000]:
        page.set_viewport_size({"width": width, "height": 820})
        page.goto((root / "recipient.html").resolve().as_uri())
        for i, row in enumerate(data["recipient"]["pairs"]):
            page.select_option("#pair", str(i))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.locator("#art").is_visible()
            assert page.locator("td button").count() == 12
            assert page.locator("#score").inner_text().endswith("% overlap")
        page.select_option("#pair", "0")
        page.locator("td button").nth(8).click()
        assert page.input_value("#size") == "44"
        assert page.input_value("#phase") == "0"
        row = data["recipient"]["pairs"][0]["readings"][2]["phases"][0]
        assert row["shift"] != 0
        for aligned in [True, False]:
            page.locator("#align").set_checked(aligned)
            expected = row["overlap" if aligned else "at_origin"]
            assert (
                page.locator("#score").inner_text() == f"{100 * expected:.1f}% overlap"
            )
            # Reconstruct the ratio independently from the alpha channels
            # of the raw sampled pair emitted for this control.
            measured = page.evaluate(
                """shift => {
              const payload = JSON.parse(document.querySelector('#data').textContent);
              const picture = payload.pictures.find(x=>x.pair===1&&x.px===44);
              const [a,b] = picture.pixels[0].map(v=>[...atob(v)].map(c=>c.charCodeAt(0)));
              const w=picture.width;
              let shared=0, total=0;
              for(let i=0;i<a.length;i++){
                const dx=i%w-shift;
                const y=dx<0||dx>=w?0:b[i-shift];
                shared+=Math.min(a[i],y);
                total+=a[i]+b[i];
              }
              return shared/(total-shared);
            }""",
                row["shift"] if aligned else 0,
            )
            assert abs(measured - expected) < 1e-9
        page.select_option("#pair", "13")
        assert "Identical pixels" in page.locator("#notes").inner_text()
        assert page.locator("#score").inner_text() == "100% overlap"
    page.goto((root / "missing.html").resolve().as_uri())
    page.select_option("#pair", "1")
    assert page.locator("#issue").is_visible() and page.locator("#art").is_hidden()
    assert "Second spelling" in page.locator("#issue").inner_text()
    page.select_option("#pair", "2")
    assert page.locator("bdi").first.inner_text() == "<b>"
    page.select_option("#pair", "0")
    assert page.locator("#issue").is_hidden()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    results = measure(folder)
    with sync_playwright() as runner:
        chromium = runner.chromium.launch()
        view(folder, chromium, results)
        chromium.close()
    print("Shoal lookalikes passed 19 pairs, three cuts, three sizes and four phases")
