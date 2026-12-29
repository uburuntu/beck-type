"""Compare Pairwise's manual transfer preview and downloaded profiles with beck migrate."""
from functools import cache
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from browser_check import PAIRWISE, PAIRWISE_URL, PRIVATE, SAMPLE, download, settle


ROOT = Path(__file__).resolve().parents[1]
TARGETS = {"inter", "ss3", "inter10", "reading", "coding"}


@cache
def adapters():
    return json.loads(subprocess.check_output([ROOT / "beck", "adapters"], cwd=ROOT))["adapters"]


def migrate(saved, target):
    with TemporaryDirectory() as folder:
        source = Path(folder) / "profile.json"
        source.write_bytes(saved)
        result = subprocess.run([ROOT / "beck", "migrate", "--profile", source, "--to", target],
                                cwd=ROOT, stdout=subprocess.PIPE)
        assert source.read_bytes() == saved
    report = json.loads(result.stdout)
    assert report["ok"] is (result.returncode == 0)
    return report


def profile(page):
    settle(page)
    assert page.input_value("#sample") == SAMPLE
    saved = download(page, "#save-profile")
    assert PRIVATE.encode() not in saved
    choices = json.loads(saved)["choices"]
    assert all(type(value) is bool for value in choices.values())
    bits = "".join(str(int(value)) for value in choices.values())
    face = page.locator("#sample").evaluate("e => getComputedStyle(e).fontFamily.split(',')[0]")
    assert face == "pw" + page.input_value("#base") + bits, face
    return saved


def transfer(page, target, saved, *, blocked=False):
    origin = page.input_value("#base")
    if not page.locator("#transfer").evaluate("e => e.open"):
        page.click("#transfer summary")
    options = page.locator("#transfer-target option").evaluate_all("opts => opts.map(o => o.value)")
    assert sorted(options) == sorted(TARGETS - {origin}), options
    page.select_option("#transfer-target", target)
    compatible = "false" if blocked else "true"
    preview = page.locator(f'#transfer-preview[data-compatible="{compatible}"]')
    preview.wait_for()
    if not blocked:
        page.locator("#transfer-apply:enabled").wait_for()
    assert preview.inner_text().strip()
    unsupported = preview.locator("[data-unsupported]").evaluate_all("els => els.map(e => e.dataset.unsupported)")
    apply = page.locator("#transfer-apply")
    assert apply.is_disabled() == blocked
    assert page.locator("#transfer-drawings").is_hidden() == blocked
    assert page.input_value("#base") == origin and profile(page) == saved
    adapter = download(page, "#transfer-save")
    assert PRIVATE.encode() not in adapter and json.loads(adapter) == adapters()[origin]

    report = migrate(saved, target)
    if blocked:
        assert not report["ok"] and report["error"]["code"] == "MIGRATION_UNSUPPORTED", report
        assert unsupported == report["error"]["unsupported"] == ["open_spacing"]
        return
    assert report["ok"] and not unsupported, report
    faces = page.locator("#transfer-drawings p").evaluate_all("""rows => rows.map(row => {
        const name = getComputedStyle(row).fontFamily.split(',')[0];
        return [...document.fonts].some(face => face.family === name && face.status === "loaded") && name;
    })""")
    assert faces == ["pw" + origin + report["before"]["id"], "pw" + target + report["after"]["id"]], faces
    apply.press("Enter")
    assert page.input_value("#base") == target
    result = profile(page)
    assert json.loads(result) == report["profile"], report
    return result


def exercise(page):
    page.goto(PAIRWISE_URL + "#manual")
    assert page.input_value("#base") == "inter"
    page.fill("#sample", SAMPLE)
    initial = profile(page)
    assert json.loads(initial) == json.loads((ROOT / "examples" / "reader.json").read_bytes())
    shared = json.loads(initial)["choices"]
    sans = transfer(page, "ss3", initial)
    assert json.loads(sans) == {"version": 1, "base": "ss3", "choices": shared}
    reading = transfer(page, "reading", sans)
    choices = json.loads(reading)["choices"]
    assert len(choices) == 12 and list(choices)[:6] == ["display_size", "open_spacing", *shared]
    assert choices == {key: shared.get(key, False) for key in choices}
    assert json.loads(reading) == {"version": 4, "base": "inter", "choices": choices}

    page.set_viewport_size({"width": 320, "height": 900})
    spacing = '#study-controls input[name="study-open_spacing"]'
    page.click(spacing + '[value="1"]')
    spaced = profile(page)
    assert json.loads(spaced)["choices"] == {**choices, "open_spacing": True}
    for target in ("inter", "ss3"):
        transfer(page, target, spaced, blocked=True)
    page.click(spacing + '[value="0"]')
    assert profile(page) == reading
    extended = transfer(page, "inter10", reading)
    forms = {key: choices[key] for key in list(choices)[2:]}
    assert json.loads(extended) == {"version": 3, "base": "inter", "choices": forms}


def main():
    errors = []

    def serve(route):
        url = route.request.url
        if url == PAIRWISE_URL:
            return route.fulfill(path=PAIRWISE / "index.html")
        if url.startswith(PAIRWISE_URL) and re.fullmatch(r"fonts/[\w-]+\.ttf", url[len(PAIRWISE_URL):]):
            return route.fulfill(path=PAIRWISE / url[len(PAIRWISE_URL):], content_type="font/ttf")
        errors.append("Unexpected network request")
        route.abort()

    with sync_playwright() as playwright:
        chromium = Path("/usr/bin/chromium")
        browser = playwright.chromium.launch(executable_path=str(chromium) if chromium.exists() else None)
        page = browser.new_page(accept_downloads=True, service_workers="block")
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.route("**://**", serve)
        exercise(page)
        browser.close()
    assert not errors, errors
    print("Pairwise transfer passed for three conversions and two blocked previews against beck migrate")


if __name__ == "__main__":
    main()
