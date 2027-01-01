"""Browser checks for the private reading sheets. No rating is a human vote."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def controls(page, report, out):
    assert page.locator("#deck .choice").count() == len(report["groups"][0])
    assert page.locator(".identity").count() == 0
    page.locator(".choice").first.click()
    page.locator("#notes").fill("Synthetic control")
    page.locator("#reveal").click()
    assert page.locator(".identity").count() == len(report["groups"][0])
    page.locator("#next").click()
    assert page.locator(".identity").count() == 0
    page.locator("#group").uncheck()
    page.locator("#tie").click()
    page.locator("#prev").click()
    assert page.locator("#notes").input_value() == "Synthetic control"
    with page.expect_download() as saved:
        page.locator("#save").click()
    saved.value.save_as(out)
    responses = json.loads(out.read_bytes())
    assert responses["fonts"] == [s["sha256"] for s in report["fonts"]]
    a, b = responses["responses"][:2]
    assert a["choice"] == a["rows"][0] and not a["afterReveal"] and a["revealed"]
    assert a["notes"] == "Synthetic control" and not a["notesAfterReveal"]
    assert b["choice"] == "tie" and not b["revealed"]
    page.locator("#changed").check()
    assert page.locator("#number").get_attribute("max") == str(len(report["different"]))
    page.locator("#changed").uncheck()
    page.set_viewport_size({"width": 360, "height": 770})
    page.locator("#sizes button").last.click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 980, "height": 1000})


def audit(browser, folder, family, lang):
    page = browser.new_page(viewport={"width": 980, "height": 1000})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda req: (
            errors.append(req.url) if req.url.startswith(("http:", "https:")) else None
        ),
    )
    report = json.loads((folder / f"{lang}-audit.json").read_bytes())
    page.goto((folder / f"{lang}.html").resolve().as_uri())
    page.wait_for_selector("#ready", timeout=8000)
    page.screenshot(path=folder / f"{lang}-review.png")
    controls(page, report, folder / f"{lang}-scripted.json")
    page.locator("#mode").click()
    page.locator("#sheet .choice").first.click()
    page.locator("#reveal").click()
    assert page.locator("#sheet .identity").count() == 400
    page.locator("#reveal").click()
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    max_error = 0
    for size in report["sizes"]:
        page.locator("#sizes button", has_text=str(size)).click()
        measured = page.locator("#sheet .specimen").evaluate_all("""lines=>lines.map(el=>[
            Number(el.style.fontFamily.slice(7)), el.getBoundingClientRect().width, el.lang
        ])""")
        nodes = cdp.send(
            "DOM.querySelectorAll", {"nodeId": root, "selector": "#sheet .specimen"}
        )["nodeIds"]
        assert len(nodes) == len(measured) == 400
        for i, (node, (source, actual, language)) in enumerate(
            zip(nodes, measured, strict=True)
        ):
            selected = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})[
                "fonts"
            ]
            assert (
                language == lang
                and len(selected) == 1
                and selected[0]["isCustomFont"]
                and selected[0]["familyName"] == family
            ), (language, i, selected)
            reference = report["fonts"][source]
            expected = reference["advances"][i // 4] * size / reference["units_per_em"]
            max_error = max(max_error, abs(actual - expected))
            assert abs(actual - expected) < 0.1, (i, source, size, expected, actual)
    assert not errors, errors
    print(
        family,
        lang,
        "800 selected fonts and advances, max width error",
        round(max_error, 4),
    )
    page.close()


def check(root):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        print("Chromium", browser.version)
        for family in ["Crema", "Lintel"]:
            for lang in ("en", "ru"):
                audit(browser, root / family, family, lang)
        browser.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
