"""Replay a Midnight Sprint score card in offline Chromium."""

import argparse
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(file, screenshots):
    errors, requests = [], []
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(
            offline=True, has_touch=True, viewport={"width": 1152, "height": 820}
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.set_content(file.read_text(encoding="utf-8"))
        page.evaluate("document.fonts.ready")
        assert page.evaluate("""() => [...document.fonts]
            .filter(f => f.status === 'loaded').map(f => f.family).sort()
        """) == [f"spin{i}" for i in range(5)]
        assert page.locator("meta[name=copyright]").get_attribute("content") == (
            "Private design draft. Ownership and permission for distribution have not been established."
        )
        assert page.locator(".spin").all_text_contents() == [
            "VOLT! ВОЛЬТ!",
            "980790",
            "O0О",
            "980790",
            "980790",
        ]

        def shot(name):
            if screenshots:
                page.screenshot(path=screenshots / f"{name}.png", full_page=True)

        def selected(i):
            active = page.locator("button[aria-pressed=true]")
            assert active.count() == 1
            assert (
                active.locator("span").evaluate("el => getComputedStyle(el).fontFamily")
                == f"spin{i}"
            )
            assert page.locator(".spin, h1 span").evaluate_all(
                "(nodes, face) => nodes.every(el => getComputedStyle(el).fontFamily === face)",
                f"spin{i}",
            )

        selected(4)
        shot("card")
        zeros, titles = set(), set()
        for i, label in enumerate(["Original", "Dot", "Bolt", "Slash", "Fine slash"]):
            page.get_by_role("button", name=label, exact=True).click()
            selected(i)
            # Sample actual glyph pixels. Equal advances alone would miss a fallback to O.
            widths, o, cyrillic, zero, title = page.evaluate("""() => {
                const canvas = document.createElement("canvas");
                canvas.width = 700;
                canvas.height = 100;
                const ctx = canvas.getContext("2d");
                ctx.font = "100px " + getComputedStyle(document.querySelector(".score")).fontFamily;
                ctx.fontKerning = "normal";
                function ink(s) {
                    ctx.clearRect(0, 0, canvas.width, canvas.height);
                    ctx.fillText(s, 0, 85);
                    return canvas.toDataURL();
                }
                const widths = ["VOLT!", "ВОЛЬТ!", "980790"].map(t => Math.round(ctx.measureText(t).width));
                return [widths, ink("O"), ink("О"), ink("0"), ink("VOLT! ВОЛЬТ!")];
            }""")
            assert widths == [270, 340, 420]
            assert o == cyrillic and (zero == o) == (i == 0)
            zeros.add(zero)
            titles.add(title)
            if i == 0:
                shot("original")
        assert len(zeros) == 5 and len(titles) == 1
        for key, index in [("ArrowRight", 0), ("ArrowLeft", 4)]:
            page.keyboard.press(key)
            selected(index)
            assert page.locator("button[aria-pressed=true]:focus").count() == 1
        for width in [800, 680, 600, 390, 320]:
            page.set_viewport_size({"width": width, "height": 480 if width == 320 else 720})
            page.get_by_role("button", name="Dot").tap()
            selected(1)
            page.get_by_role("button", name="Fine slash").tap()
            selected(4)
            assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll(".spin,button")].every(el => el.scrollWidth <= el.clientWidth)
            """), width
            if width == 390:
                shot("phone")
            if width == 320:
                shot("small")
        browser.close()
    assert not errors and not requests, (errors, requests)
    print("Passed offline. Five distinct zeros, identical titles, keys, taps and six widths.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    verify(args.html, args.screenshots)
