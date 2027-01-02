"""Browser checks for the private reading sheets. No rating is a human vote."""

import json
import subprocess
import sys
from collections import Counter
from itertools import product
from math import factorial
from pathlib import Path

from playwright.sync_api import Error, sync_playwright


def permutations(page):
    # Enumerate every equally likely path through both Fisher-Yates shuffles
    # in the actual delivered page. Sampling frequencies would make CI flaky.
    for groups in (
        [[1, 2, 3], [4]],
        [[1, 2], [3], [4]],
        [[1, 2], [3, 4]],
        [[1], [2], [3], [4]],
        [[1, 2, 3, 4]],
    ):
        lengths = [len(groups)] + ([4] if len(groups) < 4 else [])
        draws = [
            [(k + 0.5) / n for k in range(n)]
            for length in lengths
            for n in range(length, 1, -1)
        ]
        paths = list(product(*draws))
        orders = page.evaluate(
            """([sets, paths]) => paths.map(path => {
            const result = presentation(sets, () => path.shift());
            if (path.length) throw Error("unused shuffle draws");
            return result;
        })""",
            [groups, paths],
        )
        grouped = Counter(tuple(row[0] for row in o["grouped"]) for o in orders)
        single = Counter(tuple(row[0] for row in o["single"]) for o in orders)
        assert (
            len(grouped) == factorial(len(groups)) and len(set(grouped.values())) == 1
        )
        assert len(single) == 24 and len(set(single.values())) == 1
        assert all(sorted(o["grouped"]) == groups for o in orders)


def displayed(page):
    return page.locator("#deck .specimen").evaluate_all(
        "lines => lines.map(line => Number(line.style.fontFamily.slice(7)) + 1)"
    )


def controls(page, report, out):
    assert page.locator("#deck .choice").count() == len(report["groups"][0])
    assert page.locator(".identity").count() == 0
    original = displayed(page)
    page.locator("#sizes button").last.click()
    assert displayed(page) == original
    page.locator("#sizes button").first.click()
    page.locator(".choice").first.click()
    page.locator("#notes").fill("Synthetic control")
    page.locator("#reveal").click()
    assert page.locator(".identity").count() == len(report["groups"][0])
    assert displayed(page) == original
    page.locator("#group").uncheck()
    separate = displayed(page)
    page.locator("#group").check()
    assert displayed(page) == original
    page.locator("#next").click()
    assert page.locator(".identity").count() == 0
    page.locator("#group").uncheck()
    page.locator("#tie").click()
    page.locator("#prev").click()
    assert displayed(page) == separate
    assert page.locator("#notes").input_value() == "Synthetic control"
    with page.expect_download() as saved:
        page.locator("#save").click()
    saved.value.save_as(out)
    responses = json.loads(out.read_bytes())
    assert responses["fonts"] == [s["sha256"] for s in report["fonts"]]
    a, b = responses["responses"][:2]
    assert a["groupOrder"] == a["rows"] == a["noteRows"]
    assert [row[0] for row in a["rows"]] == original
    assert a["order"] == separate
    assert b["rows"] == [[n] for n in b["order"]]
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


def capture(page, path):
    # Headless Chromium can lose the compositor surface on a new tab
    # (Page.captureScreenshot, CI run 53229404555). Wait for a paint
    # before capture. Retry that one protocol failure after a fresh paint.
    for attempt in range(2):
        page.evaluate(
            "new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => ok())))"
        )
        try:
            page.screenshot(path=path)
            return
        except Error as exc:
            if (
                attempt
                or "(Page.captureScreenshot): Unable to capture screenshot"
                not in str(exc)
            ):
                raise
            print(
                f"{path.name}: compositor capture failed, retrying once",
                file=sys.stderr,
            )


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
    if family == "Crema" and lang == "en":
        permutations(page)
    capture(page, folder / f"{lang}-review.png")
    controls(page, report, folder / f"{lang}-scripted.json")
    summary = subprocess.run(
        [
            "glyphry",
            "tally",
            folder / f"{lang}-audit.json",
            folder / f"{lang}-scripted.json",
        ],
        capture_output=True,
        check=True,
    )
    assert b"Synthetic control" not in summary.stdout + summary.stderr
    totals = json.loads(summary.stdout)
    first = totals["by_size"]["22"]
    assert first["preferences"] + first["matching"] == 1
    assert first["ties"] + first["ungrouped"] == 1
    assert first["blind_notes"] == 1 and not first["after_reveal"]
    assert totals["revealed"] == 1 and totals["unanswered"] == 98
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
