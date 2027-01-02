"""Review a real edition and round-trip intentional drawing decisions offline."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


def run(*args, status=0):
    result = subprocess.run(["glyphry", *args], capture_output=True, check=False)
    assert result.returncode == status and not result.stderr, result
    return json.loads(result.stdout)


def download(page):
    with page.expect_download() as pending:
        page.click("#save")
    file = pending.value
    assert file.suggested_filename == "lint.json"
    return json.loads(file.path().read_bytes())


def review(page, project, tmp):
    # Read all of the joins, including ones beyond the printed close-ups.
    proof = tmp / "edition.html"
    lint = run("sketch", project, "--proof", proof, "--strict", status=1)["lint"]
    page.goto(proof.as_uri())
    assert page.locator("#queue button").count() == lint["warnings"] == 12
    for i in range(12):
        if i:
            page.click("#next")
        assert page.locator("#ink svg").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") == 360
        assert page.locator("#stats").inner_text()
    assert page.locator("#peers svg").count() == 15
    assert page.locator("#peers path").count() == 15
    page.click("#highlight")
    assert not page.locator("#ink rect").count()
    page.click("#sheetTab")
    assert (
        page.eval_on_selector(
            "#proof", "img => img.decode().then(() => img.naturalWidth)"
        )
        > 0
    )


def roundtrip(page, tmp):
    # Two deliberately staggered lower bars. Keep a private reason in the font folder.
    face, art, patch = tmp / "face", tmp / "art.svg", tmp / "draft.json"
    policy = face / "lint.json"
    run("init", face, "Index", "--outline", "--empty")

    def sketch(name, height, status=1, extra=""):
        art.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<g data-chars="Ш" data-width="420"><rect x="40" y="20" width="300" height="670"/></g>'
            f'<g data-chars="Щ" data-width="420"><rect x="40" y="20" width="300" height="{height}"/></g>'
            f"{extra}</svg>"
        )
        proof = tmp / f"{name}.html"
        result = run(
            "sketch",
            face,
            art,
            "--proof",
            proof,
            "--strict",
            "--patch",
            patch,
            status=status,
        )
        assert patch.exists() == (status == 0)
        if patch.exists():
            patch.unlink()
        assert "Raised for the tab" not in proof.read_text()
        page.goto(proof.as_uri())
        return result["lint"]

    first = sketch("before", 620)
    assert page.locator("#ink path").count() == 4
    assert page.locator("#stats").inner_text() == "50 units spread"
    page.fill("#reason", "Raised for the tab")
    page.click("#settingsTab")
    page.click("#save")
    assert "unrecorded" in page.inner_text("#result")
    page.click("#reviewTab")
    page.click("#keep")
    page.click("#settingsTab")
    kept = download(page)
    assert kept["strict"] and len(kept["exceptions"]) == 1
    row = kept["exceptions"][0]
    assert row["fingerprint"] == first["diagnostics"][0]["fingerprint"]
    assert row["reason"] == "Raised for the tab"
    assert not policy.exists()
    policy.write_text(json.dumps(kept))
    unrelated = '<g data-chars="A" data-width="420"><rect x="50" y="20" width="300" height="670"/></g>'
    assert sketch("elsewhere", 620, 0, unrelated)["accepted"] == 1
    page.click("#settingsTab")
    assert page.is_disabled("#save")
    page.set_input_files(
        "#policy",
        {"name": "other.json", "mimeType": "application/json", "buffer": b"{}"},
    )
    page.wait_for_selector("#status:not(:empty)")
    assert page.is_disabled("#save")
    page.set_input_files("#policy", policy)
    page.wait_for_selector("#save:enabled")
    assert download(page) == kept
    page.click("#reviewTab")
    assert page.input_value("#reason") == row["reason"]
    page.click("#reopen")
    page.click("#settingsTab")
    assert not download(page)["exceptions"]

    updated = sketch("changed", 610)
    assert updated["unused_exceptions"] == [0] and updated["warnings"] == 1
    page.click("#settingsTab")
    page.set_input_files("#policy", policy)
    page.check("#unused input")
    retired = download(page)
    assert not retired["exceptions"] and retired["strict"]
    policy.write_text(json.dumps(retired))
    assert sketch("redrawn", 670, 0)["warnings"] == 0
    assert page.is_disabled("#reviewTab") and page.is_visible("#sheet")


def main():
    with TemporaryDirectory() as scratch, sync_playwright() as p:
        tmp = Path(scratch)
        browser = p.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 360, "height": 800})
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        review(page, Path(sys.argv[1]) / "Crema/reopened", tmp)
        page.set_viewport_size({"width": 1200, "height": 850})
        roundtrip(page, tmp)
        assert not errors, errors
        browser.close()
        print(
            "Reviewed 12 joins and reopened a private decision after a changed drawing."
        )


if __name__ == "__main__":
    main()
