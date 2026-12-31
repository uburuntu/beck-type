"""Compare typed accents in real Chromium text, the proof and the pair editor."""

import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata as ud

from playwright.sync_api import sync_playwright


def run(*args, rejected=False):
    result = subprocess.run(["glyphry", *args], capture_output=True)
    if rejected:
        assert result.returncode == 1 and not result.stdout, args
        return json.loads(result.stderr)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def lettering(text):
    # Distinct rectangles expose a fallback or an incorrect normalization.
    panels = []
    for i, letter in enumerate(text):
        panels.append(
            f'<g data-char="{letter}" data-width="{500 + 10 * i}"><rect x="40" y="100" width="{380 + 7 * i}" height="600" rx="40"/></g>'
        )
    return '<svg xmlns="http://www.w3.org/2000/svg">' + "".join(panels) + "</svg>"


def build(work):
    project = work / "type"
    run("init", project, "Vowels", "--outline", "--empty")
    first = work / "first.svg"
    dense = work / "dense.svg"
    letters = "еиёйeéaệǻKK"
    first.write_text(lettering(letters))
    dense.write_text(lettering(letters + "ẹå"))
    fit = work / "fit.json"
    fit.write_text('{"ёй":-35}')
    patch = work / "first.patch"
    patch.write_text(json.dumps(run("propose", project, "--sheet", first, "--kern", fit)))
    run("apply", project, patch)
    next_patch = work / "second.patch"
    next_patch.write_text(json.dumps(run("propose", project, "--sheet", dense, "--from", first)))
    run("sheet", project, next_patch, "--proof", work / "sheet.html")
    raw = work / "raw.json"
    raw.write_text(json.dumps(["е\u0308и\u0306", "e\u0301é", "KK"]))
    run("spacing", project, "--samples", raw, work / "spacing.html")
    before = run("clearance", project, "--samples", raw)
    assert before["lines"][0]["pairs"][0]["pair"] == "ёй"
    assert before["lines"][2]["pairs"][0]["pair"] == "KK"
    joined = work / "joined.json"
    label = {"text": "ệǻ", "joins": ["ệǻ"]}
    joined.write_text(json.dumps([label]))
    reference = run("clearance", project, "--samples", joined)
    joined.write_text(ud.normalize("NFD", json.dumps([label], ensure_ascii=False)))
    run("clearance", project, "--samples", joined, rejected=True)
    run("apply", project, next_patch)
    result = run("clearance", project, "--samples", joined)
    assert result["lines"] == reference["lines"]
    assert result["lines"][0]["pairs"][0]["join"]


def browser_check(work):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: errors.append(request.url))
        page.set_content((work / "sheet.html").read_text())
        page.wait_for_selector("#sample")
        session = page.context.new_cdp_session(page)
        session.send("DOM.enable")
        session.send("CSS.enable")
        root = session.send("DOM.getDocument")["root"]["nodeId"]
        node = session.send("DOM.querySelector", {"nodeId": root, "selector": "#sample"})["nodeId"]

        def enter(text, supported):
            page.fill("#title", text)
            assert page.is_hidden("#warning") == supported, text
            if supported:
                assert page.text_content("#sample") == text
                families = session.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
                assert families and all(f["isCustomFont"] for f in families), families
            else:
                assert page.locator("#sample .missing").count()

        for choice in ("before", "after"):
            page.click("#" + choice)
            for text in ("е\u0308и\u0306", "e\u0301é", "KK", "å\u0301"):
                enter(text, True)
            for text in ("e\u0323\u0302", "e\u0302\u0323", "a\u030a\u0301"):
                enter(text, choice == "after")
            for text in ("е\u0301", "e\u0341", "e\u200d", "и\ufe0f"):
                enter(text, False)
        page.goto("about:blank")
        page.set_content((work / "spacing.html").read_text())
        page.wait_for_selector("#sample")
        assert page.input_value("#sample") == "е\u0308и\u0306"
        assert page.input_value("#exact") == "-35"
        page.fill("#sample", "KK")
        assert page.locator('[data-key="KK"]').count()
        page.fill("#sample", "e\u0323\u0302")
        assert page.is_visible("#err")
        page.fill("#sample", "е\u0308и\u0306")
        assert page.is_hidden("#err") and page.input_value("#exact") == "-35"
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        work = Path(directory)
        build(work)
        browser_check(work)
        print("Verified original spellings, composed pairs, two stacked accents and missing marks.")
