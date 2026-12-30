"""Walk the public brief in two isolated sessions. Never send a test report."""
from datetime import date, timedelta
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser_check import PRIVATE, SITE, download
from field_browser import local
from workbench_browser import inspect


LOG = "O0-17   1.08 m\nEAST 24"
NAME = "Pier Night"


def layout(page):
    assert page.evaluate("""() => document.documentElement.scrollWidth === innerWidth &&
        [...document.querySelectorAll('dialog[open]')].every(el => el.scrollWidth <= el.clientWidth)""")
    assert page.evaluate("!localStorage.length && !sessionStorage.length")


def calendar(page, button, base):
    day = date.fromisoformat(page.evaluate(
        """() => new Date().toLocaleDateString('sv-SE')"""))
    data = download(page, button).decode().replace("\r\n ", "")
    assert "DTSTART;VALUE=DATE:" + (day + timedelta(days=7)).strftime("%Y%m%d") in data
    assert "URL:" + base + "challenge/#follow-up\r\n" in data
    for private in (PRIVATE, NAME, "design=", "workbench", "ATTENDEE"):
        assert private not in data


def feedback(page, base):
    page.goto(base + "challenge/#follow-up")
    assert page.is_hidden("#review")
    calendar(page, "#calendar", base)
    page.select_option("#reason", "setup")
    page.select_option("#handoff-result", "blocked")
    assert page.is_hidden("#review")
    for key, label in [("blocked", "couldn’t try"), ("unknown", "not sure"),
                       ("no", "neither of us used it again"), ("yes", "another task")]:
        page.check('input[value="' + key + '"]')
        if key == "yes":
            page.select_option("#reason", "fit")
            page.select_option("#handoff-result", "opened")
        reply = page.input_value("#response")
        assert label in reply and PRIVATE not in reply and NAME not in reply
        assert ("Font worked on reopen" in reply) == (key == "yes")
        target = urlsplit(page.get_attribute("#github", "href"))
        assert (target.scheme, target.netloc, target.path) == (
            "https", "github.com", "/uburuntu/beck-type/issues/new")
        assert parse_qs(target.query)["body"] == [reply]
        layout(page)
    page.click("#copy-reply")
    assert page.evaluate("navigator.clipboard.readText()") == reply


def replay(browser, kit, site, width):
    """An attachment alone must suffice for comparison and an exact agent replay."""
    with ZipFile(BytesIO(kit)) as z:
        assert 'font-family="Pier Night"' in z.read("East-Pier.svg").decode()
        guide = z.read("README.txt").decode()
        assert LOG in guide and "https://type.rmbk.me/challenge/#follow-up" in guide
        isolated = browser.new_page(offline=True, viewport={"width": width, "height": 825})
        isolated.set_content(z.read("proof.html").decode())
        isolated.wait_for_selector("main")
        assert isolated.input_value("#sample") == LOG
        assert isolated.input_value("#size") == "16"
        assert isolated.locator(".text").all_text_contents() == [LOG, LOG]
        isolated.fill("#sample", PRIVATE)
        isolated.press("#size", "End")
        isolated.click("#reset")
        assert isolated.input_value("#sample") == LOG and isolated.input_value("#size") == "16"
        assert isolated.evaluate("document.documentElement.scrollWidth === innerWidth")
        isolated.close()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "PierNight.beck"
            project.write_bytes(z.read(project.name))
            runner = json.loads((site / "fonts.json").read_bytes())["agent"]["url"]
            subprocess.check_output(["node", site / runner, "build", "--brief", "tide",
                                     "--from", project, "--out", root / "rebuilt"])
            assert kit == (root / "rebuilt/PierNight.zip").read_bytes()


def round_trip(browser, site, base, width):
    errors, requests = [], []

    def open_tab():
        tab = browser.new_page(viewport={"width": width, "height": 825}, service_workers="block",
                               permissions=["clipboard-read", "clipboard-write"])
        tab.set_default_timeout(10000)
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.on("request", lambda req: requests.append(req.url))
        return tab

    designer = open_tab()
    designer.goto(base)
    designer.press("#challenge", "Enter")
    assert designer.url == base + "challenge/"
    layout(designer)
    designer.press("#start", "Enter")
    designer.wait_for_selector("#share:enabled")
    assert designer.url == base + "workbench/?challenge=tide"
    assert designer.inner_text("#unicode") == "U+0030"
    assert designer.input_value("#draft") == LOG
    assert designer.input_value("#size") == "16" and designer.is_visible("#reference")
    assert ":" in designer.inner_text("#countdown")
    layout(designer)

    # No accidental handoff of the default or a changed control. Let the
    # timer expire to prove it never strands work or gates a download.
    n = len(requests)
    designer.click("#share")
    assert designer.is_hidden("#handoff-ready")
    designer.click("#fix")
    designer.locator("#variants button").nth(1).press("Enter")
    designer.press("#canvas", "Shift+ArrowRight")
    designer.click("#share")
    assert designer.inner_text("#fix") == "Name your font"
    designer.click("#fix")
    designer.fill("#name", NAME)
    designer.press("#name", "Enter")
    designer.press("#canvas", "E")
    designer.press("#canvas", "ArrowRight")
    designer.click("#share")
    assert "EAST 24" in designer.inner_text("#feedback-line")
    designer.click("#fix")
    designer.click("#reset")
    designer.fill("#draft", PRIVATE)
    designer.evaluate("() => {const now = Date.now(); Date.now = () => now + 901000;}")
    designer.get_by_text("Time’s up", exact=True).wait_for()
    designer.click("#share")
    layout(designer)
    assert designer.text_content("#after") == designer.text_content("#before") == LOG
    assert designer.evaluate("""() => {
        const style = id => getComputedStyle(document.getElementById(id));
        return style('before').fontFamily.startsWith('Base') && style('after').fontFamily.startsWith('Grove')
          && ['before', 'after'].every(id => style(id).fontSize === '16px');
    }""")
    designer.click("#copy-link")
    link = designer.input_value("#link")
    assert designer.evaluate("navigator.clipboard.readText()") == link
    assert link.startswith(base + "workbench/?challenge=tide&view=shared#design=")
    assert PRIVATE not in link and len(link) < 2000
    designer.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
    designer.click("#copy-link")
    assert designer.evaluate("""() => {
      const box = document.querySelector('#link');
      return box.selectionStart === 0 && box.selectionEnd === box.value.length;
    }""")
    calendar(designer, "#remind", base)
    kit = download(designer, "#shared-kit")
    assert len(requests) == n
    assert PRIVATE.encode() not in kit
    with ZipFile(BytesIO(kit)) as z:
        project = json.loads(z.read("PierNight.beck"))
        assert project["name"] == NAME and set(project["edits"]) == {"0"}
        assert z.read("OFL.txt") == (site / "workbench/source/OFL.txt").read_bytes()
        assert "proof.html" in z.namelist() and "README.txt" in z.namelist()
        for ext in ("ttf", "woff2"):
            inspect(z.read("PierNight-Regular." + ext), project)
    designer.close()
    replay(browser, kit, site, width)

    peer = open_tab()
    peer.goto(link)
    peer.wait_for_selector("#incoming")
    assert peer.inner_text("#dialog-title") == "Try " + NAME
    assert peer.text_content("#after") == LOG and not peer.inner_text("#countdown")
    assert peer.input_value("#draft") == LOG
    assert "#" not in peer.url and "shared" not in peer.url
    layout(peer)
    peer.click("#copy-sample")
    assert peer.evaluate("navigator.clipboard.readText()") == LOG
    assert kit == download(peer, "#shared-kit")
    peer.click("#revise")
    peer.fill("#name", "Pier South")
    peer.click("#rename")
    peer.press("#canvas", "ArrowRight")
    peer.click("#share")
    changed = download(peer, "#shared-kit")
    assert changed != kit and peer.input_value("#link") != link
    with ZipFile(BytesIO(changed)) as z:
        assert json.loads(z.read("PierSouth.beck"))["edits"] != project["edits"]
    feedback(peer, base)

    # Corruption or a mail client dropping the fragment must not open an
    # unrelated default design. No test should send the link to the server.
    for broken in [link[:-2], link.partition("#")[0]]:
        peer.goto(broken)
        peer.get_by_text("Invalid or incomplete design link.", exact=False).wait_for()
        assert peer.is_hidden("#studio")
    assert all(r.startswith(base) and PRIVATE not in r and "design=" not in r for r in requests), requests
    assert not errors, errors
    peer.close()
    print(f"Tide log at {width}px passed on {base}", flush=True)


def ordinary(browser, site, base):
    page = browser.new_page(service_workers="block")
    page.goto(base + "workbench/?font=survey-pike")
    page.click("#export")
    page.click("#share-export")
    assert page.is_hidden("#return") and page.is_hidden("#field-bar")
    link = page.input_value("#link")
    assert "challenge" not in link and "survey-pike" not in link
    # A large but valid design must still export a working kit without leaving
    # the previous design's link available for copying.
    page.click("#close")
    project = json.loads((site / "survey-pike/SurveyPike.beck").read_bytes())
    project["name"] = "Large Trial"
    for edit in project["edits"].values():
        for point in edit["points"]:
            point[0] = point[0] + 1 if point[0] < 600 else 599
    page.set_input_files("#file", {"name": "large.beck", "mimeType": "application/octet-stream",
                                  "buffer": json.dumps(project).encode()})
    page.get_by_text("Large Trial", exact=True).first.wait_for()
    page.click("#export")
    page.click("#share-export")
    assert page.is_hidden("#outgoing") and not page.input_value("#link")
    assert "too large" in page.inner_text("#feedback-line")
    with ZipFile(BytesIO(download(page, "#shared-kit"))) as kit:
        assert json.loads(kit.read("LargeTrial.beck")) == project
    page.goto(link)
    page.wait_for_selector("#incoming")
    assert download(page, "#shared-kit") == (site / "survey-pike/SurveyPike.zip").read_bytes()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        site = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else SITE
        if "--live" in sys.argv[2:]:
            for width in (320, 1280):
                round_trip(browser, site, "https://type.rmbk.me/", width)
        else:
            with local(site.parent) as origin:
                base = origin + site.name + "/"
                for width in (320, 1280):
                    round_trip(browser, site, base, width)
                ordinary(browser, site, base)
        browser.close()
