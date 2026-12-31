"""Exercise a built, self-contained Spin Star game in offline Chromium."""

import argparse
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(file, screenshots):
    errors, requests = [], []
    html = file.read_text(encoding="utf-8")
    assert "{{SPINSTAR" not in html and "{{PRIVATE" not in html
    if screenshots:
        screenshots.mkdir(exist_ok=True, parents=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(
            offline=True, locale="en-US", has_touch=True, viewport={"width": 1280, "height": 900}
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: requests.append(req.url))
        page.clock.install(time="2025-01-01T00:00:00Z")
        page.clock.pause_at("2025-01-01T00:00:10Z")
        page.set_content(html)
        page.evaluate("document.fonts.ready")
        assert page.evaluate("""() => Array.from(document.fonts).some(
            f => f.family.toLowerCase() === 'spin' && f.status === 'loaded'
        )""")
        # Shaped title widths at 100px include the Latin and Cyrillic kern pairs.
        assert page.evaluate("""() => {
            const ctx = document.createElement("canvas").getContext("2d");
            ctx.font = "100px Spin";
            ctx.fontKerning = "normal";
            return ["VOLT!", "ВОЛЬТ!", "000000", "345000", "24"].map(
                label => Math.round(ctx.measureText(label).width)
            );
        }""") == [270, 340, 420, 420, 140]
        assert not page.locator("audio,video,iframe").count()
        assert page.locator("footer").text_content().strip()
        assert page.locator("h1 span").all_text_contents() == ["VOLT!", "ВОЛЬТ!"]

        def shot(name):
            if screenshots:
                page.screenshot(path=screenshots / f"{name}.png")

        def expect(score, combo, arrow):
            actual = page.evaluate("""() => [
                document.querySelector('#score').textContent,
                document.querySelector('#combo').textContent,
                document.querySelector('#queue span').dataset.dir
            ]""")
            assert actual == [f"{score:06d}", f"{combo:02d}", arrow], actual

        def key(direction):
            page.keyboard.press(
                "Arrow" + {"L": "Left", "U": "Up", "D": "Down", "R": "Right"}[direction]
            )

        def check_layout(w, h):
            page.set_viewport_size({"width": w, "height": h})
            issue = page.evaluate("""() => {
                const rect = s => document.querySelector(s).getBoundingClientRect();
                const frame = rect("main");
                if (document.body.scrollWidth > innerWidth) return 'horizontal overflow';
                for (const name of ['#badge', '.title', '.subtitle', '#score', '#combo', '.keys']) {
                    const r = rect(name);
                    if (r.left < frame.left || r.right > frame.right || r.bottom > innerHeight + 1)
                        return name + ' clipped';
                }
                for (const pad of document.querySelectorAll('.keys [data-dir]')) {
                    const r = pad.getBoundingClientRect();
                    if (r.width < 42 || r.height < 42) return 'touch target too small';
                }
                if (rect('#progress').right > frame.right) return 'progress clipped';
                if (rect('.title').right > rect('#badge').left &&
                    rect('.subtitle').bottom > rect('#badge').top) return 'title and badge overlap';
            }""")
            assert not issue, (w, h, issue)

        def expect_portrait(visible):
            assert page.locator("#portrait").is_visible() == visible
            assert page.locator("#routine").is_visible() != visible
            assert page.locator("#art").get_attribute("aria-hidden") == "true"

        check_layout(1280, 900)
        expect(0, 0, "L")
        expect_portrait(False)
        shot("desktop")
        key("U")
        expect(0, 0, "L")
        assert page.locator(".keys .hint").get_attribute("data-dir") == "L"
        assert page.locator("#tip").text_content() == "Try the Left arrow."
        key("L")
        expect(10000, 1, "D")
        assert page.locator("#torso").get_attribute("transform")
        page.clock.fast_forward(450)
        page.keyboard.press("p")
        assert page.locator("#action").is_visible()
        page.clock.fast_forward(5000)
        key("D")
        expect(10000, 1, "D")
        page.keyboard.press("Escape")
        key("D")
        expect(25000, 2, "U")
        page.clock.fast_forward(1200)
        key("U")
        expect(35000, 3, "R")
        key("D")
        expect(35000, 0, "R")
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        assert page.locator("#action").text_content() == "RESUME"
        page.locator("#restart").tap()
        expect(0, 0, "L")
        page.locator("#language").tap()
        assert page.locator("html").get_attribute("lang") == "ru"
        for w, h in [
            (320, 480),
            (320, 568),
            (360, 640),
            (375, 667),
            (768, 1024),
            (820, 1000),
            (568, 320),
            (844, 390),
            (1024, 768),
            (390, 844),
        ]:
            check_layout(w, h)
        shot("phone-ru")
        page.locator(".keys [data-dir=L]").tap()
        expect(10000, 1, "D")
        shot("phone-left")
        page.locator("#pause").tap()
        page.locator("#action").tap()
        page.keyboard.press("r")
        expect(0, 0, "L")
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function(
            "document.querySelector('#motion').getAttribute('aria-pressed') === 'true'", polling=50
        )
        page.locator(".keys [data-dir=L]").tap()
        expect(10000, 1, "D")
        assert not page.locator("#torso").get_attribute("transform")
        assert page.evaluate("document.getAnimations().length") == 0
        page.locator("#motion").tap()
        assert page.locator("#motion").get_attribute("aria-pressed") == "false"
        page.locator("#language").tap()
        page.keyboard.press("r")
        page.evaluate("document.activeElement.blur()")
        shot("phone")
        check_layout(1280, 900)
        routine = "LDURUDUDRLRLLDURRDULLUDR"
        for i, direction in enumerate(routine):
            expect(0 if not i else 10000 + 15000 * (i - 1), i, direction)
            key(direction)
            if i == 3:
                page.evaluate("""() => {for (const a of document.getAnimations()) {
                    a.pause(); a.currentTime=170;
                }}""")
                shot("dance")
            page.clock.fast_forward(400)
        expect(355000, 24, "")
        assert page.locator("#action").text_content() == "PLAY AGAIN"
        assert page.locator("#queue use").count() == 5
        key("U")
        expect(355000, 24, "")
        expect_portrait(True)
        assert page.locator("#action:focus").count() == 1
        assert (
            page.get_by_role("status").text_content() == "Stage clear! Score 355000. Best combo 24."
        )
        shot("clear")
        page.keyboard.press("Enter")
        expect(0, 0, "L")
        expect_portrait(False)
        assert page.get_by_role("button", name="Left", exact=True).evaluate(
            "el => el.matches(':focus-visible')"
        )
        page.keyboard.press("Tab")
        page.keyboard.press("p")
        page.keyboard.press("Enter")
        assert page.get_by_role("button", name="Down", exact=True).evaluate(
            "el => el.matches(':focus-visible')"
        )

        # Run a second time with stationary artwork and an interrupted streak.
        # The window includes 1100ms. A late step still builds the combo.
        page.locator("#motion").tap()
        assert page.locator("#motion").get_attribute("aria-pressed") == "true"
        page.locator("#language").tap()
        check_layout(320, 480)
        shot("short-phone-ru")
        check_layout(390, 844)
        for i, direction in enumerate(routine):
            if i == 17:
                key("L")
                expect(245000, 0, "D")
                assert page.locator(".keys .hint").get_attribute("aria-label") == "Вниз"
                assert page.locator("#tip").text_content() == "Нажми «Вниз»."
                page.clock.fast_forward(350)
                shot("retry-ru")
            page.clock.fast_forward({1: 1100, 2: 1101}.get(i, 400))
            page.locator(f".keys [data-dir={direction}]").tap()
            assert page.evaluate("document.getAnimations().length") == 0
            if i == 1:
                expect(25000, 2, "U")
            if i == 2:
                expect(35000, 3, "R")
        expect(345000, 7, "")
        expect_portrait(True)
        assert page.locator("#badge").text_content() == "БРАВО!"
        assert page.locator("#tip").text_content() == "Лучшее комбо · 17/24"
        assert (
            page.get_by_role("status").text_content()
            == "Этап пройден! Счёт 345000. Лучшее комбо 17."
        )
        shot("clear-ru")
        page.get_by_role("button", name="ЕЩЁ РАЗ").tap()
        expect(0, 0, "L")
        expect_portrait(False)
        assert page.locator("#motion").get_attribute("aria-pressed") == "true"
        shot("replay-ru")
        browser.close()
    assert not errors and not requests, (errors, requests)
    print(
        "Passed offline. English and Russian, eleven viewport sizes, touch and keys, "
        "pause, restart, scoring, hints, motion preferences, victory art, focus and replay."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "html", type=Path, nargs="?", default=Path(__file__).with_name("index.html")
    )
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    verify(args.html, args.screenshots)
